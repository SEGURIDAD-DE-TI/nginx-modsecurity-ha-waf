"""Convierte articulo/articulo.html en docs/articulo-imrd.pdf con Chrome o Edge sin interfaz.

Uso:  python articulo/construir_pdf.py
Antes, si cambian los datos:  python articulo/generar_figuras.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FUENTE = RAIZ / "articulo" / "articulo.html"
DESTINO = RAIZ / "docs" / "articulo-imrd.pdf"

CANDIDATOS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "google-chrome", "chromium", "chromium-browser", "microsoft-edge",
]


def navegador():
    for c in CANDIDATOS:
        ruta = c if Path(c).exists() else shutil.which(c)
        if ruta:
            return ruta
    sys.exit("No se encontró Chrome, Chromium ni Edge.")


subprocess.run([
    navegador(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
    "--run-all-compositor-stages-before-draw", "--virtual-time-budget=5000",
    f"--print-to-pdf={DESTINO}", FUENTE.as_uri(),
], check=True)
print(f"PDF generado: {DESTINO.relative_to(RAIZ)}")
