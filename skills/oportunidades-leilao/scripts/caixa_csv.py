#!/usr/bin/env python3
"""Filtra a lista oficial de imóveis da Caixa (CSV por estado) e gera candidatos para a triagem.

A Caixa publica um CSV por UF:
    https://venda-imoveis.caixa.gov.br/listaweb/Lista_imoveis_SP.csv   (troque SP pela UF)
O site redireciona acesso automatizado, então o arquivo é baixado ABRINDO o link no navegador
(basta navegar até a URL; cai na pasta de downloads). Este script só lê o arquivo já salvo no disco.
A lista não é regenerada no fim de semana: conferir a "Data de geração" que o script mostra.

Uso típico, nesta ordem:
    # 1. panorama: onde está o estoque e a que preço (todos os filtros valem no resumo)
    python caixa_csv.py Lista_imoveis_SP.csv --resumo --cidade "ribeirao preto" --tipo apartamento
    # 2. candidatos: um recorte que caiba no capital, já no formato da triagem
    python caixa_csv.py Lista_imoveis_SP.csv --cidade "ribeirao preto" --tipo apartamento --capital 250000 \
           --bairro "vila seixas,campos eliseos" --saida research_notes/ribeirao-preto/candidatos.csv
    # 3. lotes escolhidos a dedo
    python caixa_csv.py Lista_imoveis_SP.csv --ids 8787705770811,8555534706137 --desconto-min 0 --saida ...

Formato do arquivo (conferido em 06/11/2026): Latin-1, separador ";", uma linha de título com a data de
geração e depois as colunas
    N° do imóvel; UF; Cidade; Bairro; Endereço; Preço; Valor de avaliação; Desconto;
    Financiamento; Descrição; Modalidade de venda; Link de acesso

O que o CSV não diz, e como o script trata:
- Ocupação e FGTS não constam: "ocupado" sai como "?" e a triagem trata como ocupado.
- O bairro informado erra com frequência: conferir pelo endereço. O resumo lista os logradouros com mais
  imóveis, que em geral são um mesmo condomínio.
- No Leilão SFI o preço é o do 1º leilão, igual ou até ACIMA da avaliação (desconto zero ou negativo). O valor
  do 2º leilão só está no edital. Por isso SFI só entra com --incluir-sfi, e precisa do edital antes da conta.
"""
import argparse
import csv
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

CAMPOS_SAIDA = ["id", "fonte", "link", "cidade", "bairro", "endereco", "grupo", "rua", "tipo", "area_m2", "quartos",
                "modalidade", "data_leilao", "lance_minimo", "avaliacao", "valor_mercado", "n_comparaveis", "ocupado",
                "debitos", "reforma", "custo_mensal", "custo_desocupacao", "custas_advogado", "comissao_leiloeiro",
                "aliquota_itbi", "emolumentos", "financiamento", "observacoes"]
FATOR_CAPITAL = 1.25   # capital total ~ lance x 1,25 (custos de aquisição, desocupação, reforma leve e carregamento)


def sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFD", str(texto or "")) if unicodedata.category(c) != "Mn").lower().strip()


def dinheiro(valor):
    s = re.sub(r"[^\d,.]", "", str(valor or ""))
    if not s:
        return 0.0
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif s.count(".") > 1 or re.fullmatch(r"\d{1,3}\.\d{3}", s):
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return 0.0


def area_privativa(descricao):
    """Área privativa em m²; se for zero (casa, terreno), cai para a área total e depois a do terreno."""
    d = sem_acento(descricao)
    for rotulo in ("area privativa", "area total", "area do terreno"):
        m = re.search(r"([\d.,]+)\s*(?:m2|m²)?\s*de\s*" + rotulo, d)
        if m:
            bruto = m.group(1)
            v = dinheiro(bruto) if "," in bruto else float(bruto.rstrip(".") or 0)
            if v > 0:
                return round(v, 2)
    return 0.0


def quartos(descricao):
    m = re.search(r"(\d+)\s*qto", sem_acento(descricao))
    return int(m.group(1)) if m else None


def logradouro(endereco):
    """Nome da rua sem número, apartamento e bloco: serve para agrupar um mesmo condomínio."""
    rua = re.split(r",|\bn[.ºo°]?\s*\d|\bapto\b|\bap\b|\bbloco\b|\bbl\b|\blote\b|\bqd\b", str(endereco or ""), flags=re.I)[0]
    return re.sub(r"\s+", " ", rua).strip().upper()


def ler_lista(caminho):
    """Devolve (data_geracao, lista de dicionários com chaves normalizadas)."""
    bruto = Path(caminho).read_bytes()
    try:
        texto = bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = bruto.decode("latin-1")
    linhas = texto.splitlines()
    data, inicio = "", None
    for i, linha in enumerate(linhas[:15]):
        m = re.search(r"(\d{2}/\d{2}/\d{4})", linha)
        if m and not data:
            data = m.group(1)
        chave = sem_acento(linha)
        if "cidade" in chave and "bairro" in chave and "modalidade" in chave:
            inicio = i
            break
    if inicio is None:
        sys.exit("Não achei a linha de cabeçalho (Cidade; Bairro; ...; Modalidade de venda). "
                 "O formato da Caixa pode ter mudado: abrir o arquivo e conferir.")
    leitor = csv.reader(linhas[inicio:], delimiter=";")
    cabecalho = [sem_acento(c) for c in next(leitor)]

    def col(*pedacos):
        for j, nome in enumerate(cabecalho):
            if all(p in nome for p in pedacos):
                return j
        return None

    idx = {"numero": col("imovel"), "uf": col("uf"), "cidade": col("cidade"), "bairro": col("bairro"),
           "endereco": col("endereco"), "preco": col("preco"), "avaliacao": col("avaliacao"),
           "desconto": col("desconto"), "financiamento": col("financiamento"), "descricao": col("descricao"),
           "modalidade": col("modalidade"), "link": col("link")}
    itens = []
    for linha in leitor:
        if len(linha) < 6 or not any(c.strip() for c in linha):
            continue
        pega = lambda k: linha[idx[k]].strip() if idx[k] is not None and idx[k] < len(linha) else ""
        preco, aval = dinheiro(pega("preco")), dinheiro(pega("avaliacao"))
        desc = pega("descricao")
        area = area_privativa(desc)
        itens.append({
            "numero": re.sub(r"\D", "", pega("numero")), "uf": pega("uf"), "cidade": pega("cidade"),
            "bairro": pega("bairro"), "endereco": pega("endereco"), "rua": logradouro(pega("endereco")),
            "preco": preco, "avaliacao": aval,
            "desconto": (1 - preco / aval) * 100 if aval > 0 and preco > 0 else dinheiro(pega("desconto")),
            "financiamento": pega("financiamento"), "descricao": desc, "modalidade": pega("modalidade"),
            "link": pega("link"), "tipo": (desc.split(",")[0].strip().lower() if desc else ""),
            "area": area, "quartos": quartos(desc), "m2": preco / area if area > 0 else 0.0,
        })
    return data, itens


def lista_arg(valor):
    return [sem_acento(v) for v in (valor or "").split(",") if v.strip()]


def filtrar(itens, a, desconto_min):
    cidades, bairros, ruas = lista_arg(a.cidade), lista_arg(a.bairro), lista_arg(a.endereco)
    modalidades, tipos = lista_arg(a.modalidade), lista_arg(a.tipo)
    ids = {re.sub(r"\D", "", i) for i in (a.ids or "").split(",") if i.strip()}
    preco_max = a.preco_max or (a.capital / FATOR_CAPITAL if a.capital else 0)
    saida = []
    for it in itens:
        if ids and it["numero"] not in ids:
            continue
        if cidades and not any(c in sem_acento(it["cidade"]) for c in cidades):
            continue
        if bairros and not any(b in sem_acento(it["bairro"]) for b in bairros):
            continue
        if ruas and not any(r in sem_acento(it["endereco"]) for r in ruas):
            continue
        mod = sem_acento(it["modalidade"])
        if modalidades and not any(m in mod for m in modalidades):
            continue
        if tipos and not any(t in sem_acento(it["tipo"]) for t in tipos):
            continue
        if a.preco_min and it["preco"] < a.preco_min:
            continue
        if preco_max and it["preco"] > preco_max:
            continue
        if a.area_min and it["area"] < a.area_min:
            continue
        if a.area_max and it["area"] > a.area_max:
            continue
        if a.financiavel and sem_acento(it["financiamento"]) != "sim":
            continue
        sfi = "sfi" in mod
        if sfi and not (a.incluir_sfi or ids or "sfi" in " ".join(modalidades)):
            continue
        if not sfi and it["desconto"] < desconto_min:
            continue
        saida.append(it)
    return saida


def mediana(valores):
    v = sorted(x for x in valores if x)
    if not v:
        return 0.0
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def mil(v):
    return f"{v:,.0f}".replace(",", ".")


def resumo(base, total, data, por_bairro):
    print(f"Lista da Caixa gerada em {data or '?'}: {total} imóveis no arquivo, {len(base)} no recorte pedido.\n")
    if not base:
        return
    print("| Modalidade | Qtde | Desconto mediano | Preço mediano | Avaliação mediana |")
    print("|---|---|---|---|---|")
    for mod, n in Counter(it["modalidade"] for it in base).most_common():
        g = [it for it in base if it["modalidade"] == mod]
        d = mediana([x["desconto"] for x in g])
        print(f"| {mod} | {n} | {d:.0f}%{' (1º leilão; ver edital)' if 'sfi' in sem_acento(mod) else ''} | "
              f"R$ {mil(mediana([x['preco'] for x in g]))} | R$ {mil(mediana([x['avaliacao'] for x in g]))} |")

    chave = "bairro" if por_bairro else "cidade"
    grupos = defaultdict(list)
    for it in base:
        grupos[it[chave]].append(it)
    print(f"\n| {chave.capitalize()} | Qtde | Preço mediano | Avaliação mediana | Área mediana | R$/m² do preço | Desc. mediano |")
    print("|---|---|---|---|---|---|---|")
    for nome, g in sorted(grupos.items(), key=lambda kv: -len(kv[1]))[:20]:
        print(f"| {nome} | {len(g)} | R$ {mil(mediana([x['preco'] for x in g]))} | R$ {mil(mediana([x['avaliacao'] for x in g]))} | "
              f"{mediana([x['area'] for x in g]):.0f} m² | R$ {mil(mediana([x['m2'] for x in g]))} | "
              f"{mediana([x['desconto'] for x in g]):.0f}% |")

    if por_bairro:
        ruas = defaultdict(list)
        for it in base:
            ruas[(it["rua"], it["bairro"])].append(it)
        print("\n| Logradouro (provável condomínio) | Bairro informado | Qtde | Menor preço | Área mediana | R$/m² do preço |")
        print("|---|---|---|---|---|---|")
        for (rua, bairro), g in sorted(ruas.items(), key=lambda kv: -len(kv[1]))[:15]:
            if len(g) < 2:
                break
            print(f"| {rua} | {bairro} | {len(g)} | R$ {mil(min(x['preco'] for x in g))} | "
                  f"{mediana([x['area'] for x in g]):.0f} m² | R$ {mil(mediana([x['m2'] for x in g]))} |")
    print("\nAntes de buscar comparáveis, passar a avaliação mediana pela régua (`triagem.py --regua`): se o preço "
          "mediano do recorte está acima do teto do perfil ocupado para o valor de mercado típico, o recorte inteiro "
          "não fecha e só vale olhar os lotes fora do padrão.")


def main():
    ap = argparse.ArgumentParser(description="Filtra o CSV oficial de imóveis da Caixa e gera candidatos para a triagem.")
    ap.add_argument("arquivo", help="Lista_imoveis_<UF>.csv baixado pelo navegador")
    ap.add_argument("--cidade", help="uma ou mais, separadas por vírgula (trecho do nome, sem acento)")
    ap.add_argument("--bairro", help="um ou mais trechos de nome de bairro")
    ap.add_argument("--endereco", help="um ou mais trechos do endereço (rua ou condomínio)")
    ap.add_argument("--ids", help="números de imóvel separados por vírgula (ignora o filtro de SFI)")
    ap.add_argument("--modalidade", help='trechos: "venda direta", "venda online", "licitacao", "sfi"')
    ap.add_argument("--tipo", help="apartamento, casa, terreno, sala, loja...")
    ap.add_argument("--desconto-min", type=float, default=None,
                    help="desconto mínimo sobre a avaliação, em %% (padrão 30 na filtragem, 0 no resumo)")
    ap.add_argument("--incluir-sfi", action="store_true", help="incluir Leilão SFI (preço do 1º leilão, sem desconto)")
    ap.add_argument("--preco-min", type=float, default=0)
    ap.add_argument("--preco-max", type=float, default=0)
    ap.add_argument("--capital", type=float, default=0,
                    help=f"capital disponível; vira preço máximo = capital / {FATOR_CAPITAL} se --preco-max não for dado")
    ap.add_argument("--area-min", type=float, default=0)
    ap.add_argument("--area-max", type=float, default=0)
    ap.add_argument("--financiavel", action="store_true", help="só os que aceitam financiamento")
    ap.add_argument("--ordem", choices=["m2", "desconto", "preco"], default="m2",
                    help="ordenação da saída: menor R$/m² de preço (padrão), maior desconto ou menor preço")
    ap.add_argument("--por-endereco", type=int, default=0, metavar="N",
                    help="manter só os N mais baratos de cada logradouro (1 = um representante por condomínio)")
    ap.add_argument("--limite", type=int, default=40, help="máximo de linhas na saída (padrão 40)")
    ap.add_argument("--resumo", action="store_true", help="panorama por modalidade, cidade/bairro e logradouro")
    ap.add_argument("--saida", help="CSV de candidatos a criar (formato da triagem); sem isso, imprime uma tabela")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    data, itens = ler_lista(a.arquivo)
    if a.resumo:
        a.incluir_sfi = True
        resumo(filtrar(itens, a, a.desconto_min or 0), len(itens), data, por_bairro=bool(a.cidade))
        return

    achados = filtrar(itens, a, 30.0 if a.desconto_min is None else a.desconto_min)
    ordem = {"m2": lambda it: (it["m2"] or 9e9), "desconto": lambda it: -it["desconto"], "preco": lambda it: it["preco"]}[a.ordem]
    achados.sort(key=ordem)
    if a.por_endereco:
        usados, enxuto = Counter(), []
        for it in achados:
            if usados[it["rua"]] < a.por_endereco:
                enxuto.append(it)
                usados[it["rua"]] += 1
        achados = enxuto
    total = len(achados)
    achados = achados[:a.limite]
    print(f"Lista gerada em {data or '?'}: {len(itens)} imóveis; {total} passaram no filtro"
          + (f"; mostrando {len(achados)} (ordem: {a.ordem})" if total > len(achados) else "") + ".")

    if a.saida:
        destino = Path(a.saida)
        destino.parent.mkdir(parents=True, exist_ok=True)
        with open(destino, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=CAMPOS_SAIDA)
            w.writeheader()
            for it in achados:
                obs = [it["descricao"], f"lista Caixa de {data}"]
                if "sfi" in sem_acento(it["modalidade"]):
                    obs.append("preço é o do 1º leilão; pegar o valor e a data do 2º leilão no edital antes da conta")
                w.writerow({
                    "id": it["numero"], "fonte": "Caixa (CSV oficial)", "link": it["link"], "cidade": it["cidade"],
                    "bairro": it["bairro"], "endereco": it["endereco"], "grupo": it["bairro"], "rua": it["rua"],
                    "tipo": it["tipo"], "area_m2": it["area"] or "", "quartos": it["quartos"] if it["quartos"] is not None else "",
                    "modalidade": it["modalidade"], "data_leilao": "", "lance_minimo": round(it["preco"], 2),
                    "avaliacao": round(it["avaliacao"], 2), "ocupado": "?", "financiamento": it["financiamento"],
                    "observacoes": " | ".join(o for o in obs if o),
                })
        print(f"Candidatos salvos em {destino.resolve()}")
        print("Falta: conferir a ficha de cada lote (condomínio, regra de despesas, data), preencher debitos, reforma e "
              "custo_mensal, e rodar comparaveis.py para o valor de mercado antes da triagem.")
    else:
        print("\n| Nº | Cidade / bairro | Endereço | Tipo | m² | Qtos | Modalidade | Preço | R$/m² | Avaliação | Desc. | Financ. |")
        print("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for it in achados:
            print(f"| {it['numero']} | {it['cidade']} / {it['bairro']} | {it['endereco'][:45]} | {it['tipo']} | "
                  f"{it['area'] or '—'} | {it['quartos'] if it['quartos'] is not None else '—'} | {it['modalidade']} | "
                  f"R$ {mil(it['preco'])} | R$ {mil(it['m2'])} | R$ {mil(it['avaliacao'])} | {it['desconto']:.0f}% | "
                  f"{it['financiamento']} |")


if __name__ == "__main__":
    main()
