# -*- coding: utf-8 -*-
"""Renderiza HTML de páginas fixas (slides, telas de celular) em PDF e PNGs.

Uso: python render_paginas.py entrada.html saida.pdf [--preview-dir PASTA]
O tamanho da página vem do @page do HTML. Cada página é um <section class="pg">;
o rodapé opcional é um filho com class="pe". Informa sobra ou ESTOURO de cada uma.
"""
import argparse, pathlib, tempfile
from playwright.sync_api import sync_playwright
import pypdfium2 as pdfium

# Mede, em mm, a folga até o rodapé (ou a borda) e o excesso lateral de cada página.
MEDIR = """() => [...document.querySelectorAll('.pg')].map(p => {
  const r = p.getBoundingClientRect(), pe = p.querySelector(':scope > .pe');
  const chao = pe ? pe.getBoundingClientRect().top : r.bottom;
  let baixo = r.top, lado = 0;
  p.querySelectorAll('*').forEach(e => {
    if (e.closest('.pe') || e.closest('svg')) return;
    const b = e.getBoundingClientRect();
    if (!b.width && !b.height) return;
    baixo = Math.max(baixo, b.bottom); lado = Math.max(lado, b.right - r.right);
  });
  return [(chao - baixo) / 3.7795, lado / 3.7795];
})"""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html"); ap.add_argument("pdf"); ap.add_argument("--preview-dir")
    a = ap.parse_args()
    html, pdf = pathlib.Path(a.html).resolve(), pathlib.Path(a.pdf).resolve()

    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page()
        pg.goto(html.as_uri(), wait_until="networkidle")
        pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300)
        pg.emulate_media(media="print")
        medidas = pg.evaluate(MEDIR)
        pg.pdf(path=str(pdf), print_background=True, prefer_css_page_size=True)
        b.close()

    for i, (sobra, lado) in enumerate(medidas, 1):
        aviso = f"ESTOURO {-sobra:.0f} mm" if sobra < -0.5 else f"sobra {max(sobra, 0):.0f} mm"
        if lado > 0.5:
            aviso += f", VAZA {lado:.0f} mm à direita"
        print(f"página {i}: {aviso}")

    doc = pdfium.PdfDocument(str(pdf))
    out = pathlib.Path(a.preview_dir or pathlib.Path(tempfile.gettempdir()) / (pdf.stem + "-preview"))
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("p*.png"):
        f.unlink()
    for i in range(len(doc)):
        doc[i].render(scale=1.4).to_pil().save(out / f"p{i+1}.png")
    print(f"PDF: {pdf} ({len(doc)} páginas; {len(medidas)} blocos .pg)")
    if len(doc) != len(medidas):
        print("ATENÇÃO: número de páginas diferente do de blocos .pg (algo quebrou em duas).")
    print(f"PNGs: {out}")

if __name__ == "__main__":
    main()
