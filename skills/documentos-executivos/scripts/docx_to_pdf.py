# -*- coding: utf-8 -*-
"""Converte .docx em PDF usando o Microsoft Word instalado (COM via PowerShell) e gera PNGs de pré-visualização.

Uso: python docx_to_pdf.py arquivo.docx [saida.pdf] [--preview-dir PASTA] [--scale 1.3]
Se saida.pdf for omitido, o PDF vai para a pasta temporária (a conversão serve só para conferência).
"""
import argparse, pathlib, subprocess, tempfile

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("pdf", nargs="?")
    ap.add_argument("--preview-dir", default=None)
    ap.add_argument("--scale", type=float, default=1.3)
    a = ap.parse_args()
    src = pathlib.Path(a.docx).resolve()
    pdf = pathlib.Path(a.pdf).resolve() if a.pdf else pathlib.Path(tempfile.gettempdir()) / (src.stem + ".pdf")
    ps = f'''
$w = New-Object -ComObject Word.Application; $w.Visible = $false
$d = $w.Documents.Open("{src}", $false, $true)
$d.ExportAsFixedFormat("{pdf}", 17)
$d.Close($false); $w.Quit()
'''
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
    if r.returncode != 0 or not pdf.exists():
        print("Falha na conversão via Word:", r.stderr[:800]); raise SystemExit(1)
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(str(pdf)); n = len(doc)
    print(f"PDF de conferência: {pdf}  ({n} páginas)")
    outdir = pathlib.Path(a.preview_dir) if a.preview_dir else pathlib.Path(tempfile.gettempdir()) / (src.stem + "-preview")
    outdir.mkdir(parents=True, exist_ok=True)
    for f in outdir.glob("p*.png"):
        f.unlink()
    for i in range(n):
        doc[i].render(scale=a.scale).to_pil().save(outdir / f"p{i+1}.png")
    print(f"Pré-visualizações: {outdir}\\p1.png … p{n}.png")

if __name__ == "__main__":
    main()
