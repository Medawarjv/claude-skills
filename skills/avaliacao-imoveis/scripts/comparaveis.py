#!/usr/bin/env python3
"""Homogeneiza comparáveis, saneia e estima valor de mercado e de venda rápida.

Uso:
  python comparaveis.py comparaveis.csv --area 85 [--vagas 1] [--andar 4] [--estado original]
                        [--fator-oferta 0.90] [--corte 0.30] [--saida homogeneizados.csv]

CSV (vírgula ou ponto e vírgula; cabeçalho obrigatório):
  fonte,nivel,data,endereco,tipo,area,quartos,vagas,andar,estado,preco,oferta,fator_oferta,fator_extra,obs
  - nivel: A (fechamento real) ou B (anúncio). C não entra na conta.
  - oferta: S para anúncio (recebe fator oferta), N para fechamento.
  - fator_oferta: opcional, substitui o padrão só nessa linha (ex.: 0.85).
  - fator_extra: opcional, multiplicador para vista, tempo, idade, mobília (ex.: 0.95).
  - estado: original | reformado | ruim (qualquer outro valor = original).
  - Arrematações: nivel A, oferta N, e a palavra "arremat" em fonte ou obs → viram piso, não entram na mediana.
Só biblioteca padrão. Números com vírgula decimal e "R$" são aceitos.
"""
import argparse
import csv
import datetime as dt
import io
import re
import statistics
import sys
import unicodedata

for _s in (sys.stdout, sys.stderr):  # console do Windows vem em cp1252 e quebra com ², ×, ·
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ESTADO = {"original": 1.00, "reformado": 1.08, "ruim": 0.90}


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    return s.strip().lower()


def num(s):
    if s is None:
        return None
    t = str(s).strip().replace("R$", "").replace(" ", "")
    if not t:
        return None
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".")
    elif "," in t:
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def ler_csv(caminho):
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        texto = f.read()
    delim = ";" if texto.count(";") > texto.count(",") else ","
    linhas = list(csv.DictReader(io.StringIO(texto), delimiter=delim))
    return [{norm(k): v for k, v in l.items()} for l in linhas]


def fator_area(a_comp, a_aval):
    if not a_comp or not a_aval:
        return 1.0
    f = (a_comp / a_aval) ** 0.25
    return max(0.85, min(1.15, f))


def fator_vagas(v_comp, v_aval):
    if v_comp is None or v_aval is None:
        return 1.0
    return 1.0 + 0.04 * (v_aval - v_comp)


def fator_andar(p_comp, p_aval):
    if p_comp is None or p_aval is None:
        return 1.0
    f = 1.0 + 0.0075 * (p_aval - p_comp)
    f = max(0.92, min(1.08, f))
    if p_aval <= 1 and p_comp > 1:
        f *= 0.95
    if p_comp <= 1 and p_aval > 1:
        f /= 0.95
    return f


def fator_estado(e_comp, e_aval):
    return ESTADO.get(norm(e_aval), 1.0) / ESTADO.get(norm(e_comp), 1.0)


def brl(x):
    return "R$ " + f"{x:,.0f}".replace(",", ".")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--area", type=float, required=True, help="área privativa do avaliando (m²)")
    ap.add_argument("--vagas", type=float, default=None)
    ap.add_argument("--andar", type=float, default=None)
    ap.add_argument("--estado", default="original", help="original | reformado | ruim")
    ap.add_argument("--fator-oferta", type=float, default=0.90)
    ap.add_argument("--corte", type=float, default=0.30, help="distância máxima da média no saneamento")
    ap.add_argument("--saida", help="grava CSV com os valores homogeneizados")
    ap.add_argument("--excluir", action="append", default=[],
                    help="trecho do endereço do próprio avaliando (anúncio dele não é comparável); pode repetir")
    ap.add_argument("--meses-max", type=float, default=12, help="fechamento mais antigo que isso pede correção de tempo")
    args = ap.parse_args()

    linhas = ler_csv(args.csv)
    comps, pisos, ignorados = [], [], []
    for i, l in enumerate(linhas, 1):
        nivel = norm(l.get("nivel"))[:1]
        preco, area = num(l.get("preco")), num(l.get("area"))
        if nivel == "c" or not preco or not area:
            ignorados.append((i, l.get("fonte"), "nível C ou sem preço/área"))
            continue
        texto = norm(l.get("fonte")) + " " + norm(l.get("obs"))
        if any(norm(e) and norm(e) in norm(l.get("endereco")) for e in args.excluir):
            ignorados.append((i, l.get("fonte"), "é o próprio avaliando"))
            continue
        oferta = norm(l.get("oferta")).startswith("s")
        fo = num(l.get("fator_oferta")) or (args.fator_oferta if oferta else 1.0)
        fa = fator_area(area, args.area)
        fv = fator_vagas(num(l.get("vagas")), args.vagas)
        fp = fator_andar(num(l.get("andar")), args.andar)
        fe = fator_estado(l.get("estado"), args.estado)
        fx = num(l.get("fator_extra")) or 1.0
        bruto = preco / area
        total = fo * fa * fv * fp * fe * fx
        item = dict(n=i, fonte=l.get("fonte"), nivel=nivel.upper(), data=l.get("data"), endereco=l.get("endereco"),
                    area=area, preco=preco, bruto=bruto, fo=fo, fa=fa, fv=fv, fp=fp, fe=fe, fx=fx,
                    total=total, ajustado=bruto * total, status="", obs=l.get("obs") or "")
        try:
            d = dt.date.fromisoformat(str(l.get("data") or "")[:10])
            idade = (dt.date.today() - d).days / 30.4
        except ValueError:
            idade = None
        if idade and idade > args.meses_max and fx == 1.0:
            item["status"] = f"data de {idade:.0f} meses sem correção de tempo (preencher fator_extra); "
        if "arremat" in texto:
            item["status"] += "piso (arrematação)"
            pisos.append(item)
        else:
            comps.append(item)

    if len(comps) < 2:
        print("Menos de 2 comparáveis utilizáveis; não dá para estimar. Linhas lidas:", len(linhas))
        sys.exit(1)

    # saneamento: até duas passagens, corte em torno da média
    ativos = comps[:]
    for passo in range(2):
        media = statistics.mean(c["ajustado"] for c in ativos)
        fora = [c for c in ativos if abs(c["ajustado"] - media) / media > args.corte]
        if not fora or len(ativos) - len(fora) < 2:
            break
        for c in fora:
            c["status"] = f"saiu (>{int(args.corte*100)}% da média, passo {passo+1}); " + c["status"]
        ativos = [c for c in ativos if c not in fora]
    for c in ativos:
        if not c["status"].startswith("saiu"):
            c["status"] = c["status"] + "entrou"
        if abs(c["total"] - 1) > 0.30 and not c["status"].startswith("saiu"):
            c["status"] += "; pouco parecido (fatores " + f"{c['total']:.2f})"

    vals = sorted(c["ajustado"] for c in ativos)
    n = len(vals)
    mediana, media = statistics.median(vals), statistics.mean(vals)
    dp = statistics.pstdev(vals) if n > 1 else 0.0
    cv = dp / media if media else 0
    if n >= 8:
        q = statistics.quantiles(vals, n=4)
        piso_m2, teto_m2 = q[0], q[2]
    else:
        piso_m2, teto_m2 = mediana * 0.90, mediana * 1.10
    piso_m2 = max(piso_m2, mediana * 0.85)
    teto_m2 = min(teto_m2, mediana * 1.15)

    mercado = mediana * args.area
    piso, teto = piso_m2 * args.area, teto_m2 * args.area
    rapida = min(piso, mercado * 0.88)
    piso_leilao = max((p["ajustado"] * args.area for p in pisos), default=None)
    if piso_leilao and rapida < piso_leilao:
        rapida = piso_leilao

    reais = sum(1 for c in ativos if c["nivel"] == "A")
    grau = "boa" if n >= 12 and reais >= 1 else "razoável" if n >= 5 and reais >= 2 else "fraca"
    anuncios = [c["bruto"] for c in comps if c["fo"] < 1.0]

    print(f"\nAvaliando: {args.area:g} m² · vagas {args.vagas} · andar {args.andar} · estado {args.estado}\n")
    print("| # | Fonte | Nv | Data | m² | Preço | R$/m² bruto | oferta×área×vagas×andar×estado×extra | R$/m² ajust. | Saneamento |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for c in sorted(comps + pisos, key=lambda c: c["n"]):
        fat = f"{c['fo']:.2f}×{c['fa']:.2f}×{c['fv']:.2f}×{c['fp']:.2f}×{c['fe']:.2f}×{c['fx']:.2f}={c['total']:.2f}"
        print(f"| {c['n']} | {c['fonte']} | {c['nivel']} | {c['data']} | {c['area']:g} | {brl(c['preco'])} | {brl(c['bruto'])} | {fat} | {brl(c['ajustado'])} | {c['status']} |")
    for i, f, m in ignorados:
        print(f"| {i} | {f} | – | | | | | | | ignorado: {m} |")

    print(f"\nn = {n} após saneamento ({reais} de fechamento real) · mediana {brl(mediana)}/m² · média {brl(media)}/m² · CV {cv*100:.0f}%")
    print(f"Faixa R$/m²: {brl(piso_m2)} a {brl(teto_m2)}")
    if anuncios:
        print(f"Anúncios pedem em média {brl(statistics.mean(anuncios))}/m²; fechamento estimado {brl(mediana)}/m² ({(mediana/statistics.mean(anuncios)-1)*100:+.0f}%)")
    print(f"\nVALOR DE MERCADO: {brl(mercado)}  (faixa {brl(piso)} a {brl(teto)})")
    print(f"VENDA RÁPIDA (60–90 dias): {brl(rapida)}" + (f"  · piso de arrematação no bairro: {brl(piso_leilao)}" if piso_leilao else ""))
    print(f"CONFIANÇA: {grau}" + (" · CV alto, amostra heterogênea: alargar a faixa" if cv > 0.30 else ""))

    if args.saida:
        campos = ["n", "fonte", "nivel", "data", "endereco", "area", "preco", "bruto", "fo", "fa", "fv", "fp", "fe", "fx", "total", "ajustado", "status", "obs"]
        with open(args.saida, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=campos, delimiter=";")
            w.writeheader()
            for c in sorted(comps + pisos, key=lambda c: c["n"]):
                w.writerow({k: (f"{c[k]:.4f}" if isinstance(c[k], float) else c[k]) for k in campos})
        print(f"\nCSV homogeneizado: {args.saida}")


if __name__ == "__main__":
    main()
