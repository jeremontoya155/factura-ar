"""
factura-ar factura.pdf                 -> JSON por pantalla
factura-ar carpeta/ --csv resumen.csv  -> todas las facturas a un CSV
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from . import __version__
from .cuit import es_valido, formatear
from .parser import parsear_pdf

COLUMNAS_CSV = [
    "archivo", "tipo", "letra", "numero_completo", "fecha_emision",
    "emisor_cuit", "emisor_razon_social", "receptor_cuit", "receptor_dni", "receptor_razon_social",
    "neto_gravado", "iva_total", "otros_tributos", "total", "cae", "cae_vencimiento", "advertencias",
]


def _pdfs(rutas: list[str]) -> list[Path]:
    salida: list[Path] = []
    for r in map(Path, rutas):
        salida.extend(sorted(r.rglob("*.pdf")) if r.is_dir() else [r])
    return salida


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="factura-ar", description="Lee facturas electrónicas argentinas en PDF.")
    p.add_argument("rutas", nargs="*", help="PDFs o carpetas con PDFs")
    p.add_argument("--csv", metavar="SALIDA", help="Exporta un resumen de todas las facturas a CSV")
    p.add_argument("--json", metavar="SALIDA", help="Guarda el JSON en un archivo")
    p.add_argument("--validar-cuit", metavar="CUIT", help="Solo valida un CUIT y sale")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    a = p.parse_args(argv)

    if a.validar_cuit:
        ok = es_valido(a.validar_cuit)
        print(f"{formatear(a.validar_cuit)}: {'válido ✓' if ok else 'inválido ✗'}")
        return 0 if ok else 1

    archivos = _pdfs(a.rutas)
    if not archivos:
        p.print_help()
        return 1

    facturas = []
    for pdf in archivos:
        try:
            facturas.append(parsear_pdf(pdf).to_dict())
        except Exception as e:  # un PDF roto no frena el lote
            print(f"✗ {pdf}: {e}", file=sys.stderr)

    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.DictWriter(fh, fieldnames=COLUMNAS_CSV, extrasaction="ignore")
            w.writeheader()
            for f in facturas:
                w.writerow({**f, "advertencias": " | ".join(f["advertencias"])})
        print(f"✓ {len(facturas)} facturas → {a.csv}", file=sys.stderr)

    datos = facturas[0] if len(facturas) == 1 else facturas
    salida_json = json.dumps(datos, ensure_ascii=False, indent=2)
    if a.json:
        Path(a.json).write_text(salida_json, encoding="utf-8")
        print(f"✓ JSON → {a.json}", file=sys.stderr)
    elif not a.csv:
        print(salida_json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
