# -*- coding: utf-8 -*-
"""Renderiza um HTML em PDF A4 com Playwright (Chromium) e gera pré-visualizações em PNG.

Uso:
  python render_pdf.py entrada.html saida.pdf [--footer-left "texto"] [--no-footer] [--pagina 110x196]
                       [--margins 15,15,18,15] [--preview-dir PASTA] [--scale 1.3]

- Rodapé padrão: texto à esquerda e "Página X de Y" à direita (desenhado pelo Chromium).
- --no-footer: para HTML em modo "página fixa", que já tem rodapé próprio.
- Margens em mm na ordem topo,direita,baixo,esquerda.
- Pré-visualizações: um PNG por página em --preview-dir (padrão: pasta temporária ao lado do PDF).
Requisitos: pip install playwright pypdfium2 pillow ; python -m playwright install chromium
"""
import argparse, os, sys, tempfile, pathlib

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("pdf")
    ap.add_argument("--footer-left", default="")
    ap.add_argument("--pagina", default="", help="LARGURAxALTURA em mm (ex.: 110x196 para leitura no celular); padrão A4")
    ap.add_argument("--no-footer", action="store_true")
    ap.add_argument("--margins", default="15,15,18,15")
    ap.add_argument("--preview-dir", default=None)
    ap.add_argument("--scale", type=float, default=1.3)
    ap.add_argument("--no-preview", action="store_true")
    a = ap.parse_args()

    from playwright.sync_api import sync_playwright
    html = pathlib.Path(a.html).resolve()
    pdf = pathlib.Path(a.pdf).resolve()
    top, right, bottom, left = [f"{m.strip()}mm" for m in a.margins.split(",")]

    footer = ""
    if not a.no_footer:
        footer = (
            "<div style=\"width:100%;font-family:'Segoe UI',Arial,sans-serif;font-size:7.5px;"
            "color:#5B6B7A;padding:0 15mm;display:flex;justify-content:space-between;\">"
            f"<span>{a.footer_left}</span>"
            "<span>Página <span class='pageNumber'></span> de <span class='totalPages'></span></span></div>"
        )

    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.goto(html.as_uri(), wait_until="networkidle")
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(300)
        pg.emulate_media(media="print")
        tam = dict(width=f"{a.pagina.lower().split('x')[0]}mm", height=f"{a.pagina.lower().split('x')[1]}mm") if a.pagina else dict(format="A4")
        kw = dict(path=str(pdf), print_background=True, **tam,
                  margin={"top": top, "right": right, "bottom": bottom, "left": left})
        if footer:
            kw.update(display_header_footer=True, header_template="<div></div>", footer_template=footer)
        pg.pdf(**kw)
        b.close()

    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(str(pdf))
    n = len(doc)
    print(f"PDF gerado: {pdf}  ({n} páginas)")
    if a.no_preview:
        return
    outdir = pathlib.Path(a.preview_dir) if a.preview_dir else pathlib.Path(tempfile.gettempdir()) / (pdf.stem + "-preview")
    outdir.mkdir(parents=True, exist_ok=True)
    for f in outdir.glob("p*.png"):
        f.unlink()
    for i in range(n):
        doc[i].render(scale=a.scale).to_pil().save(outdir / f"p{i+1}.png")
    print(f"Pré-visualizações: {outdir}\\p1.png … p{n}.png  (abra com Read para conferir cada página)")

if __name__ == "__main__":
    main()
