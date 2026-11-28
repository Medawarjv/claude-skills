#!/usr/bin/env python3
"""Filtra a planilha de ITBI pago da Prefeitura de São Paulo e gera comparáveis Nível A.

Uso:
  python itbi_sp.py GUIAS.xlsx --colunas                      # lista os cabeçalhos encontrados
  python itbi_sp.py GUIAS.xlsx --logradouro "Oscar Freire" --area-min 70 --area-max 110 \
      --desde 2025-11-01 [--bairro "Jardim"] [--cep 05409] [--saida comparaveis.csv]

Exige openpyxl. As colunas são reconhecidas por palavras-chave (acentos ignorados), porque o
nome exato muda de ano para ano; conferir com --colunas se algo vier vazio.
Saída no formato de assets/comparaveis-modelo.csv (fonte ITBI-SP, nivel A, oferta N).
"""
import argparse
import csv
import datetime as dt
import re
import sys
import unicodedata

for _s in (sys.stdout, sys.stderr):  # console do Windows vem em cp1252
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

try:
    import openpyxl
except ImportError:
    sys.exit("Instale openpyxl: pip install openpyxl")

CHAVES = {
    "logradouro": ["nome do logradouro", "logradouro"],
    "numero": ["numero"],
    "complemento": ["complemento"],
    "bairro": ["bairro"],
    "cep": ["cep"],
    "area": ["area construida"],
    "valor": ["valor de transacao", "valor da transacao", "valor declarado"],
    "referencia": ["valor venal de referencia"],
    "data": ["data de transacao", "data da transacao"],
    "natureza": ["natureza"],
    "proporcao": ["proporcao transmitida", "proporcao"],
    "uso": ["descricao do uso", "uso"],
    "padrao": ["descricao do padrao", "padrao"],
    "acc": ["acc", "ano da construcao"],
}


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().lower()


def achar_colunas(cab):
    idx = {}
    ncab = [norm(c) for c in cab]
    for campo, chaves in CHAVES.items():
        for ch in chaves:
            hits = [i for i, c in enumerate(ncab) if ch in c and i not in idx.values()]
            if hits:
                # evita pegar "valor venal de referencia" como "valor de transacao" etc.
                if campo == "valor":
                    hits = [i for i in hits if "referencia" not in ncab[i] and "financiado" not in ncab[i] and "base" not in ncab[i]] or hits
                if campo == "proporcao":
                    hits = [i for i in hits if "valor" not in ncab[i]] or hits
                idx[campo] = hits[0]
                break
    return idx


def num(v):
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    t = str(v).replace("R$", "").replace(".", "").replace(",", ".").replace("%", "").strip()
    try:
        return float(t)
    except ValueError:
        return None


def data(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return dt.datetime.strptime(str(v).strip()[:10], fmt).date()
        except ValueError:
            pass
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("xlsx")
    ap.add_argument("--colunas", action="store_true")
    ap.add_argument("--logradouro")
    ap.add_argument("--bairro")
    ap.add_argument("--cep", help="prefixo do CEP, só dígitos")
    ap.add_argument("--area-min", type=float)
    ap.add_argument("--area-max", type=float)
    ap.add_argument("--desde", help="AAAA-MM-DD")
    ap.add_argument("--natureza", default="compra", help="texto que a natureza deve conter (padrão: compra)")
    ap.add_argument("--saida")
    a = ap.parse_args()

    wb = openpyxl.load_workbook(a.xlsx, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    linhas = ws.iter_rows(values_only=True)
    cab = None
    for row in linhas:
        if row and sum(1 for c in row if c not in (None, "")) >= 5:
            cab = list(row)
            break
    if not cab:
        sys.exit("Cabeçalho não encontrado.")
    idx = achar_colunas(cab)
    if a.colunas:
        print("Cabeçalhos:", [c for c in cab if c])
        print("Mapeamento:", {k: cab[v] for k, v in idx.items()})
        return
    faltam = [k for k in ("logradouro", "area", "valor", "data") if k not in idx]
    if faltam:
        sys.exit(f"Não achei as colunas {faltam}. Rode com --colunas e ajuste CHAVES.")

    desde = dt.date.fromisoformat(a.desde) if a.desde else None
    g = lambda row, k: row[idx[k]] if k in idx and idx[k] < len(row) else None
    saida = []
    for row in linhas:
        if not row or all(c in (None, "") for c in row):
            continue
        log, bai, cep = norm(g(row, "logradouro")), norm(g(row, "bairro")), re.sub(r"\D", "", str(g(row, "cep") or ""))
        if a.logradouro and norm(a.logradouro) not in log:
            continue
        if a.bairro and norm(a.bairro) not in bai:
            continue
        if a.cep and not cep.startswith(re.sub(r"\D", "", a.cep)):
            continue
        nat = norm(g(row, "natureza"))
        if a.natureza and nat and norm(a.natureza) not in nat:
            continue
        area, valor, d = num(g(row, "area")), num(g(row, "valor")), data(g(row, "data"))
        if not area or not valor:
            continue
        if a.area_min and area < a.area_min or a.area_max and area > a.area_max:
            continue
        if desde and d and d < desde:
            continue
        prop = num(g(row, "proporcao"))
        if prop and 0 < prop < 100:
            valor = valor * 100 / prop  # traz para 100% do imóvel
        ref = num(g(row, "referencia"))
        obs = []
        if prop and 0 < prop < 100:
            obs.append(f"{prop:g}% transmitido, valor normalizado")
        if ref and abs(valor - ref) / ref < 0.01:
            obs.append("declarado = referência: possível escritura por baixo")
        if g(row, "padrao"):
            obs.append(f"padrão {g(row, 'padrao')}")
        if g(row, "acc"):
            obs.append(f"ACC {g(row, 'acc')}")
        endereco = " ".join(str(x) for x in (g(row, "logradouro"), g(row, "numero"), g(row, "complemento")) if x)
        saida.append({
            "fonte": "ITBI-SP", "nivel": "A", "data": d.isoformat() if d else "", "endereco": endereco,
            "tipo": g(row, "uso") or "", "area": f"{area:g}", "quartos": "", "vagas": "", "andar": "",
            "estado": "original", "preco": f"{valor:.0f}", "oferta": "N", "fator_oferta": "", "fator_extra": "",
            "obs": "; ".join(obs) + (f"; bairro {g(row, 'bairro')}" if g(row, "bairro") else ""),
        })

    saida.sort(key=lambda r: r["data"], reverse=True)
    campos = ["fonte", "nivel", "data", "endereco", "tipo", "area", "quartos", "vagas", "andar", "estado", "preco", "oferta", "fator_oferta", "fator_extra", "obs"]
    if a.saida:
        with open(a.saida, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=campos)
            w.writeheader()
            w.writerows(saida)
        print(f"{len(saida)} transações → {a.saida}")
    else:
        w = csv.DictWriter(sys.stdout, fieldnames=campos)
        w.writeheader()
        w.writerows(saida)
        print(f"\n{len(saida)} transações", file=sys.stderr)


if __name__ == "__main__":
    main()
