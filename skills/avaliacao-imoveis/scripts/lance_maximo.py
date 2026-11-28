#!/usr/bin/env python3
"""Lance máximo em leilão a partir do valor de venda rápida.

Uso:
  python lance_maximo.py --venda-rapida 1050000 [--margem 0.20] [--meses 9]
      [--corretagem 0.06] [--ir 0.15] [--leiloeiro 0.05] [--itbi 0.03] [--registro 0.012]
      [--debitos 0] [--desocupacao 0] [--reforma 0] [--advogado 0] [--custo-mensal 0]
      [--capital-mensal 0.01] [--lance-minimo 780000]

Lógica (ver references/leilao.md):
  C = L(1+p) + F                      capital empregado
  (R − C)(1 − ir) − C·t·m ≥ mg·C      lucro líquido depois de IR e custo do capital, acima da margem
  C_max = R(1 − ir) / (1 − ir + t·m + mg);  L_max = (C_max − F) / (1 + p)
"""
import argparse
import json
import sys

for _s in (sys.stdout, sys.stderr):  # console do Windows vem em cp1252
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def brl(x):
    return "R$ " + f"{x:,.0f}".replace(",", ".")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--venda-rapida", type=float, required=True)
    ap.add_argument("--parametros", help="parametros-margem.json opcional do seu projeto de leilão; preenche os padrões não informados")
    ap.add_argument("--margem", type=float, help="margem desejada sobre o capital empregado (padrão 0.20 ou limiar do JSON)")
    ap.add_argument("--meses", type=float)
    ap.add_argument("--corretagem", type=float)
    ap.add_argument("--ir", type=float)
    ap.add_argument("--leiloeiro", type=float)
    ap.add_argument("--itbi", type=float)
    ap.add_argument("--registro", type=float)
    ap.add_argument("--debitos", type=float, default=0)
    ap.add_argument("--desocupacao", type=float, default=0)
    ap.add_argument("--reforma", type=float, default=0)
    ap.add_argument("--advogado", type=float, default=0)
    ap.add_argument("--custo-mensal", type=float, default=0, help="condomínio + IPTU + luz por mês")
    ap.add_argument("--capital-mensal", type=float, help="custo do capital ao mês (ex.: 0.01 = 1%%)")
    ap.add_argument("--lance-minimo", type=float, default=None)
    a = ap.parse_args()

    padroes, limiares, origem = {}, {}, "padrões internos"
    if a.parametros:
        with open(a.parametros, encoding="utf-8") as f:
            j = json.load(f)
        padroes, limiares, origem = j.get("padroes", {}), j.get("limiares", {}), a.parametros
    def pad(valor, chave, fallback):
        return valor if valor is not None else padroes.get(chave, fallback)
    a.margem = a.margem if a.margem is not None else limiares.get("margem_minima_base", 0.20)
    a.meses = pad(a.meses, "meses_ate_venda", 9)
    a.corretagem = pad(a.corretagem, "corretagem_venda", 0.06)
    a.ir = pad(a.ir, "ir_ganho_capital", 0.15)
    a.leiloeiro = pad(a.leiloeiro, "comissao_leiloeiro", 0.05)
    a.itbi = pad(a.itbi, "aliquota_itbi", 0.03)
    a.registro = pad(a.registro, "registro_escritura", 0.012)
    if a.capital_mensal is None:
        a.capital_mensal = padroes["custo_capital_anual"] / 12 if "custo_capital_anual" in padroes else 0.01
    print(f"Parâmetros: {origem}")

    R = a.venda_rapida * (1 - a.corretagem)
    p = a.leiloeiro + a.itbi + a.registro
    F = a.debitos + a.desocupacao + a.reforma + a.advogado + a.custo_mensal * a.meses
    tm = a.capital_mensal * a.meses
    C_max = R * (1 - a.ir) / (1 - a.ir + tm + a.margem)
    L_max = (C_max - F) / (1 + p)

    print(f"Venda rápida {brl(a.venda_rapida)} − corretagem {a.corretagem*100:.1f}% = receita líquida {brl(R)}")
    print(f"Percentuais sobre o lance: leiloeiro {a.leiloeiro*100:.1f}% + ITBI {a.itbi*100:.1f}% + registro {a.registro*100:.1f}% = {p*100:.1f}%")
    print(f"Custos fixos: débitos {brl(a.debitos)} + desocupação {brl(a.desocupacao)} + reforma {brl(a.reforma)} + advogado {brl(a.advogado)} + carregamento {brl(a.custo_mensal)}×{a.meses:g} = {brl(F)}")
    print(f"Custo do capital: {a.capital_mensal*100:.2f}% a.m. × {a.meses:g} meses = {tm*100:.1f}% · IR {a.ir*100:.0f}% · margem alvo {a.margem*100:.0f}%")
    print(f"\nCapital máximo a empregar: {brl(C_max)}")
    print(f"LANCE MÁXIMO: {brl(L_max)}")

    if L_max <= 0:
        print("Os custos fixos já consomem a margem: não há lance que feche a conta.")
        return

    C = L_max * (1 + p) + F
    lucro = (R - C) * (1 - a.ir) - C * tm
    print(f"Conferência no lance máximo: capital {brl(C)} · lucro líquido {brl(lucro)} = {lucro/C*100:.1f}% do capital")

    if a.lance_minimo is not None:
        folga = L_max - a.lance_minimo
        if folga >= 0:
            print(f"Lance mínimo do edital {brl(a.lance_minimo)}: cabe, com folga de {brl(folga)} ({folga/a.lance_minimo*100:.0f}%).")
        else:
            C_min = a.lance_minimo * (1 + p) + F
            lucro_min = (R - C_min) * (1 - a.ir) - C_min * tm
            print(f"Lance mínimo do edital {brl(a.lance_minimo)} já passa do máximo em {brl(-folga)}. "
                  f"No mínimo, o retorno seria {lucro_min/C_min*100:.1f}% do capital ({brl(lucro_min)}).")


if __name__ == "__main__":
    main()
