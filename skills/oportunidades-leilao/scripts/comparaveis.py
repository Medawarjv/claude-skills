#!/usr/bin/env python3
"""Guarda os anúncios coletados nos portais e calcula o valor de mercado de cada lote.

Dois comandos:

1) adicionar: grava no anuncios.csv as linhas compactas devolvidas pelos extratores de
   JavaScript da referência (references/mercado-e-indices.md), uma chamada por página lida.

    python comparaveis.py adicionar research_notes/<recorte>/anuncios.csv --grupo "jd heitor rigon" \
        --portal zap --negocio venda --linhas "145000/44/2/317/Aylton Ri|170000/41/2/330/Aylton Ri"

   Formato de cada linha: preco/area/quartos/condominio/rua (rua é opcional; no aluguel o preço é o aluguel).
   "grupo" é o rótulo que liga anúncios a lotes: o bairro, ou o nome do condomínio quando a amostra for dele.

2) calcular: para cada lote do candidatos.csv, escolhe os anúncios do mesmo grupo, limpa e preenche
   valor_mercado, n_comparaveis, aluguel_estimado, rentabilidade_bruta e base_comparavel.

    python comparaveis.py calcular research_notes/<recorte>/anuncios.csv \
        --candidatos research_notes/<recorte>/candidatos.csv \
        --caixa research_notes/<recorte>/Lista_imoveis_SP.csv

   Regras (as mesmas que funcionaram no teste de 09/11/2026):
   - grupo do lote = coluna "grupo" do candidatos.csv; vazia, usa o bairro. Comparação sem acento e sem caixa.
   - área do anúncio dentro de ±20% da área do lote (--tolerancia).
   - sai anúncio que é lote da Caixa republicado: preço a até R$ 2 de um preço da lista da Caixa que não seja
     múltiplo de 500 (preço redondo coincide com anúncio legítimo).
   - sai anúncio inconsistente (condomínio igual ao preço, área ou preço zerados).
   - sai duplicata dentro do mesmo portal (mesma rua, m², preço e condomínio).
   - se o lote tem a coluna "rua" e há pelo menos 6 anúncios válidos nessa rua (--min-rua), usa a mediana
     da rua; senão, a do grupo. Mesmo condomínio ou rua vale mais que a média do bairro.
   - valor_mercado = mediana do R$/m² pedido x área do lote, SEM desconto (a triagem desconta depois).
   - custo_mensal vazio é preenchido com o condomínio mediano dos anúncios de venda do ZAP.
   Grava também comparaveis.csv, ao lado, com cada anúncio e o motivo de exclusão.
"""
import argparse
import csv
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

CAMPOS_ANUNCIO = ["grupo", "portal", "negocio", "preco", "area", "quartos", "condominio", "rua", "coletado_em"]


def norm(texto):
    s = "".join(c for c in unicodedata.normalize("NFD", str(texto or "")) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).lower().strip()


def num(valor):
    s = re.sub(r"[^\d,.]", "", str(valor or ""))
    if not s:
        return 0.0
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    elif s.count(".") > 1 or re.fullmatch(r"\d{1,3}\.\d{3}", s):
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return 0.0


def mediana(valores):
    v = sorted(valores)
    if not v:
        return 0.0
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def ler(caminho):
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        primeira = f.readline()
        f.seek(0)
        delim = ";" if primeira.count(";") > primeira.count(",") else ","
        leitor = csv.DictReader(f, delimiter=delim)
        return [{(k or "").strip(): (v or "").strip() for k, v in linha.items()} for linha in leitor], leitor.fieldnames or []


def gravar(caminho, campos, linhas):
    destino = Path(caminho)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with open(destino, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(linhas)
    return destino.resolve()


# ----------------------------------------------------------------------------- adicionar

def adicionar(a):
    existentes = ler(a.arquivo)[0] if Path(a.arquivo).exists() else []
    novos, ruins = [], 0
    for bruto in re.split(r"[|\n]+", a.linhas):
        partes = [p.strip() for p in bruto.strip().split("/")]
        if len(partes) < 2 or not num(partes[0]) or not num(partes[1]):
            ruins += bool(bruto.strip())
            continue
        partes += [""] * (5 - len(partes))
        novos.append({"grupo": a.grupo, "portal": a.portal.lower(), "negocio": a.negocio.lower(),
                      "preco": int(num(partes[0])), "area": num(partes[1]), "quartos": partes[2],
                      "condominio": int(num(partes[3])) if partes[3] else "", "rua": "/".join(partes[4:]).strip("/"),
                      "coletado_em": a.data})
    caminho = gravar(a.arquivo, CAMPOS_ANUNCIO, existentes + novos)
    print(f"{len(novos)} anúncios adicionados ({ruins} linhas ignoradas por falta de preço ou área). "
          f"Total no arquivo: {len(existentes) + len(novos)}. {caminho}")


# ----------------------------------------------------------------------------- calcular

def precos_caixa(caminho):
    """Preços da lista da Caixa que não são múltiplos de 500 (os redondos coincidem com anúncio legítimo)."""
    if not caminho:
        return []
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import caixa_csv
    _, itens = caixa_csv.ler_lista(caminho)
    return sorted({round(it["preco"], 2) for it in itens if it["preco"] > 0 and round(it["preco"]) % 500 != 0})


def marcar_exclusoes(anuncios, caixa):
    vistos = set()
    for an in anuncios:
        an["_preco"], an["_area"], an["_cond"] = num(an.get("preco")), num(an.get("area")), num(an.get("condominio"))
        an["_grupo"], an["_rua"] = norm(an.get("grupo")), norm(an.get("rua"))
        an["_negocio"] = "aluguel" if norm(an.get("negocio")).startswith("alug") else "venda"
        motivo = ""
        if an["_preco"] <= 0 or an["_area"] <= 0:
            motivo = "sem preço ou área"
        elif an["_cond"] and an["_cond"] == an["_preco"]:
            motivo = "inconsistente (condomínio igual ao preço)"
        elif an["_negocio"] == "venda" and any(abs(an["_preco"] - p) <= 2 for p in caixa):
            motivo = "lote da Caixa republicado"
        else:
            chave = (an["_grupo"], norm(an.get("portal")), an["_negocio"], an["_rua"], an["_area"], an["_preco"], an["_cond"])
            if chave in vistos:
                motivo = "duplicata"
            vistos.add(chave)
        an["excluido"] = motivo
    return anuncios


def mesma_rua(rua_anuncio, rua_lote):
    """A rua do anúncio vem cortada (9 a 12 letras) e sem 'Rua/Avenida': basta um começar com o outro."""
    limpa = lambda s: re.sub(r"^(rua|r\.|avenida|av\.?|alameda|travessa|professor|prof\.?|doutor|dr\.?)\s+", "", norm(s))
    a, b = limpa(limpa(rua_anuncio)), limpa(limpa(rua_lote))
    return bool(a and b) and (a.startswith(b[:len(a)]) if len(a) <= len(b) else b == a[:len(b)])


def calcular(a):
    anuncios, _ = ler(a.arquivo)
    lotes, campos = ler(a.candidatos)
    anuncios = marcar_exclusoes(anuncios, precos_caixa(a.caixa))
    validos = [an for an in anuncios if not an["excluido"]]
    for novo in ("grupo", "rua", "valor_mercado", "n_comparaveis", "aluguel_estimado", "rentabilidade_bruta",
                 "base_comparavel", "custo_mensal", "observacoes"):
        if novo not in campos:
            campos.append(novo)

    print(f"{len(anuncios)} anúncios no arquivo; {len(validos)} válidos "
          f"({sum(1 for x in anuncios if x['excluido'] == 'lote da Caixa republicado')} lotes da Caixa republicados, "
          f"{sum(1 for x in anuncios if x['excluido'] == 'duplicata')} duplicatas).\n")
    print("| Lote | Grupo | Área | Base | n | R$/m² mediano | Valor de mercado | Aluguel mediano | Rentab. bruta |")
    print("|---|---|---|---|---|---|---|---|---|")
    for lote in lotes:
        area = num(lote.get("area_m2"))
        grupo = norm(lote.get("grupo") or lote.get("bairro"))
        if area <= 0 or not grupo:
            print(f"| {lote.get('id')} | {grupo or '—'} | — | sem área ou grupo | 0 | — | — | — | — |")
            continue
        do_grupo = [an for an in validos if an["_grupo"] == grupo]
        if not do_grupo:    # "jardim x (cond. y)" no lote e "jardim x" nos anúncios, ou o contrário
            do_grupo = [an for an in validos if an["_grupo"] and (an["_grupo"] in grupo or grupo in an["_grupo"])]
        faixa = [an for an in do_grupo if area * (1 - a.tolerancia) <= an["_area"] <= area * (1 + a.tolerancia)]
        venda = [an for an in faixa if an["_negocio"] == "venda"]
        base = "grupo"
        if lote.get("rua"):
            na_rua = [an for an in venda if mesma_rua(an.get("rua"), lote["rua"])]
            if len(na_rua) >= a.min_rua:
                venda, base = na_rua, "rua"
        if not venda:
            print(f"| {lote.get('id')} | {grupo} | {area:g} | sem comparável | 0 | — | — | — | — |")
            lote["n_comparaveis"], lote["base_comparavel"] = "0", "sem comparável"
            continue
        m2 = mediana([an["_preco"] / an["_area"] for an in venda])
        valor = round(m2 * area, -2)
        alugueis = [an["_preco"] for an in faixa if an["_negocio"] == "aluguel"]
        aluguel = mediana(alugueis)
        rent = aluguel * 12 / valor if aluguel and valor else 0.0
        conds = [an["_cond"] for an in venda if an["_cond"] > 0 and norm(an.get("portal")) == "zap"]
        lote["valor_mercado"], lote["n_comparaveis"] = str(int(valor)), str(len(venda))
        lote["base_comparavel"] = f"{base} ({len(venda)} anúncios)"
        lote["aluguel_estimado"] = str(int(aluguel)) if aluguel else ""
        lote["rentabilidade_bruta"] = f"{rent:.4f}" if rent else ""
        nota = (f"mercado: mediana R$ {m2:,.0f}/m² pedida em {len(venda)} anúncios ({base}), "
                f"portais {', '.join(sorted({norm(an.get('portal')) for an in venda}))}, coleta {a.data}").replace(",", ".")
        if not lote.get("custo_mensal") and conds:
            lote["custo_mensal"] = str(int(mediana(conds)))
            nota += f"; custo_mensal = condomínio mediano dos anúncios (R$ {int(mediana(conds))}), sem IPTU"
        if aluguel:
            nota += f"; aluguel mediano R$ {aluguel:,.0f} em {len(alugueis)} anúncios".replace(",", ".")
        lote["observacoes"] = " | ".join(x for x in (lote.get("observacoes"), nota) if x)
        print(f"| {lote.get('id')} | {grupo} | {area:g} | {base} | {len(venda)} | R$ {m2:,.0f} | R$ {valor:,.0f} | "
              f"{('R$ ' + format(aluguel, ',.0f')) if aluguel else '—'} | {format(rent, '.1%') if rent else '—'} |".replace(",", "."))

    saida = a.saida or a.candidatos
    print(f"\nCandidatos atualizados em {gravar(saida, campos, lotes)}")
    comp = Path(saida).with_name("comparaveis.csv")
    print(f"Anúncios com motivo de exclusão em {gravar(comp, CAMPOS_ANUNCIO + ['excluido'], anuncios)}")
    print("Menos de 6 anúncios é confiança baixa: ampliar a amostra ou declarar no relatório.")


def main():
    ap = argparse.ArgumentParser(description="Anúncios dos portais: guardar e transformar em valor de mercado por lote.")
    sub = ap.add_subparsers(dest="comando", required=True)
    ad = sub.add_parser("adicionar", help="grava linhas compactas no anuncios.csv")
    ad.add_argument("arquivo")
    ad.add_argument("--grupo", required=True, help="bairro ou condomínio (rótulo que liga anúncio a lote)")
    ad.add_argument("--portal", required=True, help="zap, quintoandar, vivareal, olx...")
    ad.add_argument("--negocio", default="venda", help="venda ou aluguel")
    ad.add_argument("--linhas", required=True, help='"preco/area/quartos/condominio/rua|..."')
    ad.add_argument("--data", default=date.today().isoformat())
    ca = sub.add_parser("calcular", help="preenche valor_mercado dos lotes")
    ca.add_argument("arquivo", help="anuncios.csv")
    ca.add_argument("--candidatos", required=True)
    ca.add_argument("--caixa", help="Lista_imoveis_<UF>.csv, para tirar lotes da Caixa republicados nos portais")
    ca.add_argument("--tolerancia", type=float, default=0.20, help="faixa de área em torno da área do lote (padrão 0.20)")
    ca.add_argument("--min-rua", type=int, default=6, help="mínimo de anúncios na rua para usar a mediana da rua")
    ca.add_argument("--saida", help="CSV de candidatos a gravar (padrão: sobrescreve o de entrada)")
    ca.add_argument("--data", default=date.today().isoformat())
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    adicionar(a) if a.comando == "adicionar" else calcular(a)


if __name__ == "__main__":
    main()
