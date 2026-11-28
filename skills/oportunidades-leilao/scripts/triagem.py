#!/usr/bin/env python3
"""Triagem em lote de imóveis de leilão: custos, margem (base e pessimista), lance teto e ranking.

Uso (a partir da pasta do projeto de leilão):
    python triagem.py candidatos.csv [--saida ranking.md] [--csv-saida ranking.csv]
                      [--capital 250000] [--parametros tools/parametros-margem.json]
                      [--motor tools/margem.py]
    python triagem.py --regua                # régua de bolso: lance teto por valor de mercado

Motor de cálculo: quando existe tools/margem.py (calculadora de margem própria do projeto, opcional),
a triagem chama as funções dela para cada lote, então os números são os mesmos do parecer de margem
do projeto. Sem ela, ou se a calculadora mudar de formato, cai nas fórmulas internas simplificadas
e avisa no topo do ranking. A triagem corta a lista; o parecer final de um finalista continua
sendo do parecer de margem.

Colunas do CSV (modelo em assets/candidatos-modelo.csv):
    lance_minimo        obrigatório
    valor_mercado       obrigatório: mediana do que se PEDE no bairro x área do lote, SEM desconto
                        (deságio de liquidez e desconto de negociação são aplicados aqui)
    n_comparaveis       quantos anúncios sustentam o valor (define a confiança)
    avaliacao           avaliação do edital (só para mostrar o desconto aparente)
    modalidade, fonte   texto; definem o tipo (judicial, extrajudicial, caixa) e se há comissão
    tipo_leilao         opcional, sobrescreve: judicial | extrajudicial | caixa
    ocupado             sim / nao / ? (desconhecido conta como ocupado)
    debitos             condomínio e tributos atrasados que ficam com o comprador, em R$
    reforma, custas_advogado, custo_desocupacao   em R$; vazio = 0
                        (ocupado sem custo_desocupacao usa R$ 20.000)
    custo_mensal        condomínio + IPTU por mês
    comissao_leiloeiro  fração (0.05); vazio = padrão, ou 0 em venda direta/online/compra direta
    aliquota_itbi       fração; vazio = padrão do JSON (3%, Rio). Informar a da cidade do lote
    emolumentos         R$ de escritura e registro; vazio = tabela do JSON (calibrada para o RJ)
Números aceitam "450000", "450.000,00" ou "R$ 450.000".
"""
import argparse
import csv
import importlib.util
import json
import math
import os
import re
import sys
from pathlib import Path

PADROES_INTERNOS = {
    "limiares": {"margem_minima_base": 0.25, "margem_minima_pessimista": 0.10,
                 "lucro_minimo_absoluto": 30000, "premio_sobre_custo_capital_anual": 0.08},
    "estresse_pessimista": {"fator_valor_mercado": 0.85, "fator_meses_venda": 2.0, "meses_extra_desocupacao": 6,
                            "fator_reforma": 1.30, "fator_custo_desocupacao": 1.50},
    "padroes": {"desagio_liquidez": 0.10, "desconto_negociacao_venda": 0.05, "comissao_leiloeiro": 0.05,
                "aliquota_itbi": 0.03, "registro_escritura": 0.015, "corretagem_venda": 0.06,
                "ir_ganho_capital": 0.15, "custo_capital_anual": 0.12, "meses_ate_venda": 6, "meses_desocupacao": 6},
}
CUSTO_DESOCUPACAO_PADRAO = 20000.0
SEM_LEILOEIRO = ("venda direta", "venda online", "compra direta")


# ----------------------------------------------------------------------------- utilidades

def numero(valor, padrao=0.0):
    """Converte '450.000,00', 'R$ 450000', '450.000', '0.05' em float; vazio vira padrao."""
    if valor is None:
        return padrao
    s = re.sub(r"[^\d,.\-]", "", str(valor).strip())
    if not s or s in "-.,":
        return padrao
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    elif s.count(".") > 1 or re.fullmatch(r"-?\d{1,3}\.\d{3}", s):
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return padrao


def ocupado(valor):
    """sim, ? e desconhecido contam como ocupado; vazio e nao contam como vago."""
    return str(valor or "").strip().lower() in ("sim", "s", "true", "1", "ocupado", "yes", "?", "desconhecido", "nd", "n/d")


def brl(v):
    if v is None:
        return "—"
    s = f"{abs(v):,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("-R$ " if v < 0 else "R$ ") + s


def pct(v, casas=0):
    return "—" if v is None else f"{v * 100:.{casas}f}%".replace(".", ",")


def celula(texto):
    return str(texto if texto is not None else "").replace("|", "/").replace("\n", " ").strip()


def tipo_leilao(lote):
    explicito = str(lote.get("tipo_leilao") or "").strip().lower()
    if explicito in ("judicial", "extrajudicial", "caixa"):
        return explicito
    texto = (str(lote.get("modalidade") or "") + " " + str(lote.get("fonte") or "")).lower()
    if "caixa" in texto or "sfi" in texto or any(m in texto for m in SEM_LEILOEIRO) or "licita" in texto:
        return "caixa"
    if "judicial" in texto and "extrajudicial" not in texto:
        return "judicial"
    return "extrajudicial"


def comissao_do_lote(lote, padrao):
    modalidade = str(lote.get("modalidade") or "").lower()
    base = 0.0 if any(m in modalidade for m in SEM_LEILOEIRO) else padrao
    return numero(lote.get("comissao_leiloeiro"), base)


def desocupacao_do_lote(lote):
    valor = numero(lote.get("custo_desocupacao"), None)
    if valor is None:
        valor = CUSTO_DESOCUPACAO_PADRAO if ocupado(lote.get("ocupado")) else 0.0
    return valor


# ----------------------------------------------------------------------------- motor do projeto (tools/margem.py)

class MotorProjeto:
    """Usa as funções do tools/margem.py para que triagem e parecer de margem do projeto deem o mesmo número."""
    nome = "tools/margem.py do projeto"

    def __init__(self, caminho_motor, params):
        spec = importlib.util.spec_from_file_location("margem_projeto", caminho_motor)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        self.params = params
        self.rio = params.get("rio", {})
        for nome in ("preencher", "aplicar_estresse", "calcular", "portoes"):
            if not hasattr(self.m, nome):
                raise RuntimeError(f"tools/margem.py não tem a função {nome}")

    def operacao(self, lote):
        p = self.params["padroes"]
        op = {
            "imovel": celula(lote.get("id")),
            "tipo_leilao": tipo_leilao(lote),
            "valor_mercado_comparaveis": numero(lote.get("valor_mercado")),
            "lance_minimo": numero(lote.get("lance_minimo")),
            "comissao_leiloeiro": comissao_do_lote(lote, p.get("comissao_leiloeiro", 0.05)),
            "custas_processuais_advogado": numero(lote.get("custas_advogado")),
            "debitos_condominio": numero(lote.get("debitos")),
            "ocupado": ocupado(lote.get("ocupado")),
            "custo_desocupacao": desocupacao_do_lote(lote),
            "reforma": numero(lote.get("reforma")),
            "condominio_mensal": numero(lote.get("custo_mensal")),
            "iptu_mensal": 0.0,
        }
        if str(lote.get("aliquota_itbi") or "").strip():
            op["aliquota_itbi"] = numero(lote.get("aliquota_itbi"))
        if str(lote.get("emolumentos") or "").strip():
            op["emolumentos_valor"] = numero(lote.get("emolumentos"))
        base, _ = self.m.preencher(op, p)
        return base

    def estressar(self, op):
        return self.m.aplicar_estresse(op, self.params["estresse_pessimista"])

    def calcular(self, op, lance):
        r = self.m.calcular(op, self.rio, lance)
        cartorio = r.get("cartorio", r.get("registro", 0.0)) + r.get("laudemio_compra", 0.0)
        return {"vvr": r["vvr"], "comissao": r["comissao"], "itbi": r["itbi"], "cartorio": cartorio,
                "custas": r["custas"], "debitos": r["debitos"], "desocupacao": r["desocupacao"],
                "reforma": r["reforma"], "carregamento": r["carregamento"], "meses": r["meses_total"],
                "capital": r["capital"], "custos_alem_lance": r["capital"] - lance,
                "corretagem": r["corretagem"] + r.get("laudemio_venda", 0.0), "ir": r["ir"],
                "lucro": r["lucro"], "margem": r["margem"], "roi_anual": r["roi_anual"]}


# ----------------------------------------------------------------------------- motor interno (fora do projeto)

class MotorInterno:
    """Fórmulas simplificadas: registro como percentual do lance, sem laudêmio nem regras por cidade."""
    nome = "fórmulas internas simplificadas (tools/margem.py não encontrado ou incompatível)"

    def __init__(self, params):
        self.params = params

    def operacao(self, lote):
        p = self.params["padroes"]
        return {
            "valor_mercado_comparaveis": numero(lote.get("valor_mercado")),
            "ocupado": ocupado(lote.get("ocupado")),
            "comissao_leiloeiro": comissao_do_lote(lote, p["comissao_leiloeiro"]),
            "aliquota_itbi": numero(lote.get("aliquota_itbi"), p["aliquota_itbi"]),
            "registro_escritura": p.get("registro_escritura", 0.015),
            "emolumentos_valor": numero(lote.get("emolumentos"), None),
            "custas": numero(lote.get("custas_advogado")),
            "debitos": numero(lote.get("debitos")),
            "custo_desocupacao": desocupacao_do_lote(lote),
            "reforma": numero(lote.get("reforma")),
            "custo_mensal": numero(lote.get("custo_mensal")),
            "meses_ate_venda": p["meses_ate_venda"], "meses_desocupacao": p["meses_desocupacao"],
            "desagio_liquidez": p["desagio_liquidez"], "desconto_negociacao_venda": p["desconto_negociacao_venda"],
            "corretagem_venda": p["corretagem_venda"], "ir_ganho_capital": p["ir_ganho_capital"],
            "custo_capital_anual": p["custo_capital_anual"],
        }

    def estressar(self, op):
        e = self.params["estresse_pessimista"]
        s = dict(op)
        s["valor_mercado_comparaveis"] = op["valor_mercado_comparaveis"] * e["fator_valor_mercado"]
        s["meses_ate_venda"] = op["meses_ate_venda"] * e["fator_meses_venda"]
        if op["ocupado"]:
            s["meses_desocupacao"] = op["meses_desocupacao"] + e["meses_extra_desocupacao"]
            s["custo_desocupacao"] = op["custo_desocupacao"] * e["fator_custo_desocupacao"]
        s["reforma"] = op["reforma"] * e["fator_reforma"]
        return s

    def calcular(self, op, lance):
        vvr = op["valor_mercado_comparaveis"] * (1 - op["desagio_liquidez"]) * (1 - op["desconto_negociacao_venda"])
        comissao = lance * op["comissao_leiloeiro"]
        itbi = lance * op["aliquota_itbi"]
        cartorio = op["emolumentos_valor"] if op["emolumentos_valor"] is not None else lance * op["registro_escritura"]
        desoc = op["custo_desocupacao"] if op["ocupado"] else 0.0
        entrada = lance + comissao + itbi + cartorio + op["custas"] + op["debitos"] + desoc + op["reforma"]
        custo_aquisicao = lance + comissao + itbi + cartorio + op["reforma"]
        meses = int(round((op["meses_desocupacao"] if op["ocupado"] else 0) + op["meses_ate_venda"]))
        carregamento = op["custo_mensal"] * meses
        capital = entrada + carregamento
        corretagem = vvr * op["corretagem_venda"]
        ir = max(0.0, vvr - corretagem - custo_aquisicao) * op["ir_ganho_capital"]
        lucro = vvr - corretagem - ir - capital
        margem = lucro / capital if capital else 0.0
        anos = max(meses, 1) / 12.0
        return {"vvr": vvr, "comissao": comissao, "itbi": itbi, "cartorio": cartorio, "custas": op["custas"],
                "debitos": op["debitos"], "desocupacao": desoc, "reforma": op["reforma"],
                "carregamento": carregamento, "meses": meses, "capital": capital,
                "custos_alem_lance": capital - lance, "corretagem": corretagem, "ir": ir, "lucro": lucro,
                "margem": margem, "roi_anual": (1 + margem) ** (1 / anos) - 1 if margem > -1 else -1.0}


def carregar(caminho_parametros, caminho_motor):
    """Devolve (motor, params). Tenta o motor do projeto; se falhar, usa o interno."""
    params = json.loads(json.dumps(PADROES_INTERNOS))
    origem = "padrões internos (JSON de parâmetros não encontrado)"
    if caminho_parametros and os.path.exists(caminho_parametros):
        with open(caminho_parametros, encoding="utf-8") as f:
            externo = json.load(f)
        for bloco, conteudo in externo.items():
            if isinstance(conteudo, dict) and isinstance(params.get(bloco), dict):
                params[bloco].update(conteudo)
            else:
                params[bloco] = conteudo
        origem = str(caminho_parametros)
    params["_origem"] = origem
    if caminho_motor and os.path.exists(caminho_motor) and os.path.exists(str(caminho_parametros)):
        try:
            return MotorProjeto(caminho_motor, params), params
        except Exception as erro:                       # formato mudou: seguir com o interno e avisar
            params["_aviso_motor"] = f"não consegui usar {caminho_motor}: {erro}"
    return MotorInterno(params), params


# ----------------------------------------------------------------------------- portões, teto e avaliação

def falhas(base, pess, params, op):
    lim = params["limiares"]
    roi_min = op.get("custo_capital_anual", params["padroes"].get("custo_capital_anual", 0.12)) + lim["premio_sobre_custo_capital_anual"]
    f = []
    if base["margem"] < lim["margem_minima_base"]:
        f.append(f"margem base {pct(base['margem'], 1)} < {pct(lim['margem_minima_base'])}")
    if pess["margem"] < lim["margem_minima_pessimista"]:
        f.append(f"margem pessimista {pct(pess['margem'], 1)} < {pct(lim['margem_minima_pessimista'])}")
    if base["lucro"] < lim["lucro_minimo_absoluto"]:
        f.append(f"lucro base {brl(base['lucro'])} < {brl(lim['lucro_minimo_absoluto'])}")
    if base["roi_anual"] < roi_min:
        f.append(f"ROI anual {pct(base['roi_anual'], 1)} < {pct(roi_min)}")
    return f


def lance_teto(motor, op_base, op_pess, params):
    """Maior lance que passa nos quatro portões, arredondado para baixo ao milhar. None se não fecha."""
    def passa(lance):
        return not falhas(motor.calcular(op_base, lance), motor.calcular(op_pess, lance), params, op_base)
    baixo, alto = 1000.0, op_base["valor_mercado_comparaveis"]
    if alto <= baixo or not passa(baixo):
        return None
    for _ in range(50):
        meio = (baixo + alto) / 2
        if passa(meio):
            baixo = meio
        else:
            alto = meio
    return math.floor(baixo / 1000) * 1000


def avaliar(lote, motor, params, capital_disponivel=None):
    lance = numero(lote.get("lance_minimo"))
    avaliacao = numero(lote.get("avaliacao"))
    valor_mercado = numero(lote.get("valor_mercado"))
    n_comp = int(numero(lote.get("n_comparaveis"), 0))
    r = {"lote": lote, "lance": lance, "valor_mercado": valor_mercado, "n_comparaveis": n_comp,
         "confianca": "alta" if n_comp >= 10 else "média" if n_comp >= 6 else "baixa",
         "desconto_avaliacao": (1 - lance / avaliacao) if avaliacao > 0 and lance > 0 else None,
         "desconto_mercado": (1 - lance / valor_mercado) if valor_mercado > 0 and lance > 0 else None,
         "base": None, "pess": None, "teto": None, "teto_vago": None, "aprovado": False, "avisos": []}
    faltas = [t for t, falta in (("sem lance mínimo", lance <= 0), ("sem valor de mercado", valor_mercado <= 0)) if falta]
    if faltas:
        r["motivos"] = faltas
        return r
    op_base = motor.operacao(lote)
    op_pess = motor.estressar(op_base)
    base, pess = motor.calcular(op_base, lance), motor.calcular(op_pess, lance)
    r.update({"base": base, "pess": pess, "motivos": falhas(base, pess, params, op_base),
              "teto": lance_teto(motor, op_base, op_pess, params)})
    r["aprovado"] = not r["motivos"]
    # sensibilidade: mesmo lote se estiver vago e sem débito herdado
    limpo = dict(lote, ocupado="nao", debitos="0", custo_desocupacao="0")
    op_limpo = motor.operacao(limpo)
    r["teto_vago"] = lance_teto(motor, op_limpo, motor.estressar(op_limpo), params)
    if capital_disponivel and base["capital"] > capital_disponivel:
        r["avisos"].append(f"capital de {brl(base['capital'])} passa do disponível ({brl(capital_disponivel)})")
    if base["lucro"] < 0 < base["ir"]:
        r["avisos"].append("há IR mesmo com prejuízo: desocupação, débitos e carregamento não entram no custo de aquisição")
    return r


def chave_ordem(r):
    """Aprovados primeiro (maior lucro pessimista); depois reprovados pelo quanto o teto chega perto do lance mínimo."""
    if r["aprovado"]:
        return (0, -r["pess"]["lucro"])
    if r["base"] is None:
        return (2, 0)
    return (1, -((r["teto"] or 0) / r["lance"]))


# ----------------------------------------------------------------------------- saída

def montar_markdown(resultados, motor, params, capital_disponivel):
    lim, p = params["limiares"], params["padroes"]
    aprovados = [r for r in resultados if r["aprovado"]]
    out = [f"# Triagem de lotes ({len(resultados)} analisados, {len(aprovados)} aprovados)", ""]
    out.append(f"Motor: {motor.nome}. Parâmetros: {params['_origem']}. Portões: margem base ≥ {pct(lim['margem_minima_base'])}, "
               f"margem pessimista ≥ {pct(lim['margem_minima_pessimista'])}, lucro ≥ {brl(lim['lucro_minimo_absoluto'])}, "
               f"ROI anual ≥ {pct(p.get('custo_capital_anual', 0.12) + lim['premio_sobre_custo_capital_anual'])}. "
               f"Venda realista = valor de mercado × {1 - p['desagio_liquidez']:.2f} × {1 - p['desconto_negociacao_venda']:.2f}."
               + (f" Capital disponível: {brl(capital_disponivel)}." if capital_disponivel else ""))
    if params.get("_aviso_motor"):
        out.append(f"\n**Aviso:** {params['_aviso_motor']}. Números podem diferir do parecer de margem do projeto.")
    if isinstance(motor, MotorProjeto):
        out.append("\nCartório e alíquotas vêm do JSON do projeto, calibrado para a cidade do Rio. Para lote de outra cidade, "
                   "informar `aliquota_itbi` e `emolumentos` no CSV ou tratar a diferença como margem de erro.")
    out += ["", "| # | Cidade / bairro | Tipo, m² | Modalidade, data | Lance mín. | Desc. s/ aval. | Valor mercado (n) | Desc. s/ mercado | Custos além do lance | Lucro base | Margem base | Lucro pess. | Margem pess. | Lance teto | Teto se vago e sem débito | Ocup. | Veredito |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(resultados, 1):
        l, b, z = r["lote"], r["base"], r["pess"]
        local = " / ".join(x for x in (celula(l.get("cidade")), celula(l.get("bairro"))) if x) or "—"
        if l.get("link"):
            local = f"[{local}]({celula(l.get('link'))})"
        tipo = f"{celula(l.get('tipo'))} {celula(l.get('area_m2'))} m²".strip()
        modal = f"{celula(l.get('modalidade'))} {celula(l.get('data_leilao'))}".strip()
        if r["aprovado"]:
            veredito = "**APROVADO**" + (f" (confiança {r['confianca']})" if r["confianca"] != "alta" else "")
        else:
            veredito = "reprovado: " + "; ".join(r["motivos"])
            if b and r["teto"]:
                veredito += f"; passa até {brl(r['teto'])} ({pct(r['teto'] / r['lance'])} do mínimo)"
        if r["avisos"]:
            veredito += ". " + "; ".join(r["avisos"])
        out.append("| " + " | ".join([
            celula(l.get("id") or i), local, tipo, modal, brl(r["lance"]) if r["lance"] else "—",
            pct(r["desconto_avaliacao"]),
            (brl(r["valor_mercado"]) + f" ({r['n_comparaveis']})") if r["valor_mercado"] else "—",
            pct(r["desconto_mercado"]),
            brl(b["custos_alem_lance"]) if b else "—",
            brl(b["lucro"]) if b else "—", pct(b["margem"]) if b else "—",
            brl(z["lucro"]) if z else "—", pct(z["margem"]) if z else "—",
            brl(r["teto"]) if r["teto"] else "não fecha",
            brl(r["teto_vago"]) if r["teto_vago"] else "não fecha",
            celula(l.get("ocupado")) or "não", veredito,
        ]) + " |")

    out += ["", "## Custos abertos (cenário base)", "",
            "| # | Venda realista | Comissão | ITBI | Cartório | Custas | Débitos | Desocupação | Reforma | Carregamento | Corretagem | IR | Capital | Meses | ROI a.a. |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(resultados, 1):
        b = r["base"]
        if not b:
            continue
        out.append("| " + " | ".join([
            celula(r["lote"].get("id") or i), brl(b["vvr"]), brl(b["comissao"]), brl(b["itbi"]), brl(b["cartorio"]),
            brl(b["custas"]), brl(b["debitos"]), brl(b["desocupacao"]), brl(b["reforma"]), brl(b["carregamento"]),
            brl(b["corretagem"]), brl(b["ir"]), brl(b["capital"]), str(b["meses"]), pct(b["roi_anual"]),
        ]) + " |")
    out += ["", "Leitura: 'Desc. s/ mercado' é o desconto do lance mínimo sobre o valor pedido no bairro (o que importa); "
            "'Desc. s/ aval.' é sobre a avaliação do edital (número do credor). 'Lance teto' é o maior lance que passa nos "
            "quatro portões, arredondado para baixo ao milhar; 'Teto se vago e sem débito' mostra quanto do corte vem de "
            "ocupação e dívida. Reprovados estão ordenados pelo quanto o teto chega perto do lance mínimo. Confiança vem do "
            "número de comparáveis (n): baixa < 6, média 6 a 9, alta ≥ 10. Ocupação '?' foi tratada como ocupado. "
            "Triagem não substitui o parecer de margem nem a análise jurídica do edital."]
    return "\n".join(out) + "\n"


def regua(motor, params):
    """Tabela de bolso: lance teto por valor de mercado em três perfis, para cortar antes de buscar comparáveis."""
    perfis = [
        ("vago, sem reforma nem débito", lambda vm: {"ocupado": "nao"}),
        ("vago, reforma 5% e condomínio 0,2%/mês", lambda vm: {"ocupado": "nao", "reforma": vm * 0.05, "custo_mensal": vm * 0.002}),
        ("ocupado, reforma 5%, débito 5%, condomínio 0,2%/mês",
         lambda vm: {"ocupado": "sim", "reforma": vm * 0.05, "debitos": vm * 0.05, "custo_mensal": vm * 0.002}),
    ]
    out = [f"# Régua de bolso: lance teto por valor de mercado ({motor.nome})", "",
           "Valor de mercado = o que se pede no bairro. Extrajudicial com comissão de 5%. Abaixo do teto, vale buscar comparáveis; "
           "acima, o lote não fecha com os portões atuais.", "",
           "| Valor de mercado | " + " | ".join(nome for nome, _ in perfis) + " |", "|---|" + "---|" * len(perfis)]
    for vm in (100000, 150000, 200000, 250000, 300000, 400000, 500000, 700000, 1000000, 1500000):
        celulas = []
        for _, extra in perfis:
            lote = {"valor_mercado": vm, "lance_minimo": vm * 0.5, "modalidade": "extrajudicial"}
            lote.update({k: (str(v) if not isinstance(v, str) else v) for k, v in extra(vm).items()})
            op = motor.operacao(lote)
            teto = lance_teto(motor, op, motor.estressar(op), params)
            celulas.append(f"{brl(teto)} ({pct(teto / vm)})" if teto else "não fecha")
        out.append(f"| {brl(vm)} | " + " | ".join(celulas) + " |")
    return "\n".join(out) + "\n"


def ler_csv(caminho):
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        amostra = f.readline()
        f.seek(0)
        delim = ";" if amostra.count(";") > amostra.count(",") else ","
        return [{(k or "").strip(): (v or "").strip() for k, v in linha.items()}
                for linha in csv.DictReader(f, delimiter=delim)]


def main():
    ap = argparse.ArgumentParser(description="Triagem em lote de imóveis de leilão (margem, lance teto, ranking).")
    ap.add_argument("csv", nargs="?", help="CSV de candidatos (modelo em assets/candidatos-modelo.csv)")
    ap.add_argument("--parametros", default="tools/parametros-margem.json", help="JSON de limiares e custos padrão")
    ap.add_argument("--motor", default="tools/margem.py", help="calculadora do projeto a usar como motor")
    ap.add_argument("--capital", type=float, help="capital disponível: marca lotes cujo desembolso total passa dele")
    ap.add_argument("--saida", help="arquivo .md do ranking (sem isso, imprime na tela)")
    ap.add_argument("--csv-saida", help="arquivo .csv com os resultados")
    ap.add_argument("--regua", action="store_true", help="imprime a régua de bolso e sai")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    motor, params = carregar(args.parametros, args.motor)
    if args.regua:
        print(regua(motor, params))
        return
    if not args.csv:
        ap.error("informe o CSV de candidatos ou --regua")
    lotes = ler_csv(args.csv)
    if not lotes:
        sys.exit("CSV sem linhas de dados.")

    resultados = sorted((avaliar(l, motor, params, args.capital) for l in lotes), key=chave_ordem)
    md = montar_markdown(resultados, motor, params, args.capital)
    if args.saida:
        destino = Path(args.saida)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(md, encoding="utf-8")
        print(f"Ranking salvo em {destino.resolve()}")
        print(f"{sum(r['aprovado'] for r in resultados)} aprovados de {len(resultados)}. Motor: {motor.nome}.")
    else:
        print(md)

    if args.csv_saida:
        campos = ["id", "cidade", "bairro", "tipo", "area_m2", "modalidade", "data_leilao", "lance_minimo", "avaliacao",
                  "valor_mercado", "n_comparaveis", "confianca", "ocupado", "desconto_avaliacao", "desconto_mercado",
                  "venda_realista", "custos_alem_lance", "capital", "lucro_base", "margem_base", "roi_anual_base",
                  "lucro_pessimista", "margem_pessimista", "lance_teto", "teto_vago_sem_debito", "aprovado",
                  "motivos", "avisos", "link"]
        destino = Path(args.csv_saida)
        destino.parent.mkdir(parents=True, exist_ok=True)
        arred = lambda v, n=4: "" if v is None else round(v, n)
        with open(destino, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=campos)
            w.writeheader()
            for r in resultados:
                l, b, z = r["lote"], r["base"], r["pess"]
                w.writerow({
                    "id": l.get("id"), "cidade": l.get("cidade"), "bairro": l.get("bairro"), "tipo": l.get("tipo"),
                    "area_m2": l.get("area_m2"), "modalidade": l.get("modalidade"), "data_leilao": l.get("data_leilao"),
                    "lance_minimo": round(r["lance"]), "avaliacao": round(numero(l.get("avaliacao"))) or "",
                    "valor_mercado": round(r["valor_mercado"]) or "", "n_comparaveis": r["n_comparaveis"],
                    "confianca": r["confianca"], "ocupado": l.get("ocupado"),
                    "desconto_avaliacao": arred(r["desconto_avaliacao"]), "desconto_mercado": arred(r["desconto_mercado"]),
                    "venda_realista": round(b["vvr"]) if b else "", "custos_alem_lance": round(b["custos_alem_lance"]) if b else "",
                    "capital": round(b["capital"]) if b else "", "lucro_base": round(b["lucro"]) if b else "",
                    "margem_base": arred(b["margem"]) if b else "", "roi_anual_base": arred(b["roi_anual"]) if b else "",
                    "lucro_pessimista": round(z["lucro"]) if z else "", "margem_pessimista": arred(z["margem"]) if z else "",
                    "lance_teto": r["teto"] if r["teto"] is not None else "",
                    "teto_vago_sem_debito": r["teto_vago"] if r["teto_vago"] is not None else "",
                    "aprovado": "sim" if r["aprovado"] else "nao", "motivos": "; ".join(r["motivos"]),
                    "avisos": "; ".join(r["avisos"]), "link": l.get("link"),
                })
        print(f"CSV salvo em {destino.resolve()}")


if __name__ == "__main__":
    main()
