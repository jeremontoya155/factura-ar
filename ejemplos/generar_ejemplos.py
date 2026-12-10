"""
Genera facturas de EJEMPLO con datos ficticios, imitando el diseño de
"Comprobantes en línea" de ARCA. Sirven para probar el parser sin exponer
facturas reales.

    pip install reportlab
    python ejemplos/generar_ejemplos.py
"""

from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from factura_ar.cuit import digito_verificador  # noqa: E402

DESTINO = Path(__file__).parent / "pdfs"


def cuit_ficticio(base10: str) -> str:
    dv = digito_verificador(base10)
    if dv is None:
        raise ValueError(base10)
    return f"{base10}{dv}"


def ar(n: Decimal) -> str:
    """Formato ARCA: 12100,00"""
    return f"{n:.2f}".replace(".", ",")


EMISOR_A = {
    "razon": "DEMO SERVICIOS DIGITALES SRL",
    "cuit": cuit_ficticio("3070000001"),
    "iva": "IVA Responsable Inscripto",
    "domicilio": "Av. Siempre Viva 123 - Córdoba",
}
EMISOR_C = {
    "razon": "PEREZ JUAN EJEMPLO",
    "cuit": cuit_ficticio("2012345678"),
    "iva": "Responsable Monotributo",
    "domicilio": "Calle Falsa 456 - Córdoba",
}

FACTURAS = [
    {
        "archivo": "factura_A_ejemplo.pdf", "letra": "A", "cod": "01", "emisor": EMISOR_A,
        "pv": 3, "nro": 1234, "fecha": "05/12/2026", "cae": "76491234567890", "vto_cae": "15/12/2026",
        "receptor": {"razon": "CLIENTE EJEMPLO SA", "doc": ("CUIT", cuit_ficticio("3071111111")),
                     "iva": "IVA Responsable Inscripto", "domicilio": "Bv. Demo 789 - Córdoba"},
        "items": [
            ("WEB-01", "Desarrollo de sitio web", Decimal("1"), "unidades", Decimal("250000"), "21"),
            ("HOST-12", "Hosting anual", Decimal("1"), "unidades", Decimal("60000"), "21"),
            ("CAP-01", "Capacitación", Decimal("4"), "horas", Decimal("15000"), "10,5"),
        ],
    },
    {
        "archivo": "factura_B_ejemplo.pdf", "letra": "B", "cod": "06", "emisor": EMISOR_A,
        "pv": 3, "nro": 5678, "fecha": "07/12/2026", "cae": "76491234567891", "vto_cae": "17/12/2026",
        "receptor": {"razon": "CONSUMIDOR FINAL DEMO", "doc": ("DNI", "30111222"),
                     "iva": "Consumidor Final", "domicilio": "-"},
        "items": [
            ("CAT-01", "Catálogo online mensual", Decimal("1"), "unidades", Decimal("36300"), None),
        ],
    },
    {
        "archivo": "factura_C_ejemplo.pdf", "letra": "C", "cod": "11", "emisor": EMISOR_C,
        "pv": 1, "nro": 42, "fecha": "09/12/2026", "cae": "76491234567892", "vto_cae": "19/12/2026",
        "receptor": {"razon": "COMERCIO EJEMPLO SRL", "doc": ("CUIT", cuit_ficticio("3072222222")),
                     "iva": "IVA Responsable Inscripto", "domicilio": "San Martín 100 - Córdoba"},
        "items": [
            ("DIS-01", "Diseño de logo", Decimal("1"), "unidades", Decimal("80000"), None),
            ("FOT-01", "Fotos de producto", Decimal("20"), "unidades", Decimal("1500"), None),
        ],
    },
]


def dibujar(fac: dict) -> Path:
    DESTINO.mkdir(exist_ok=True)
    ruta = DESTINO / fac["archivo"]
    c = canvas.Canvas(str(ruta), pagesize=A4)
    W, H = A4
    em, rc = fac["emisor"], fac["receptor"]

    # marca de agua
    c.saveState()
    c.setFont("Helvetica-Bold", 60)
    c.setFillGray(0.9)
    c.translate(W / 2, H / 2)
    c.rotate(35)
    c.drawCentredString(0, 0, "EJEMPLO")
    c.restoreState()

    y = H - 40
    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(W / 2, y, "ORIGINAL")
    y -= 30
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, em["razon"])
    c.drawString(360, y, "FACTURA")
    y -= 4
    c.rect(W / 2 - 20, y - 30, 40, 40)
    c.setFont("Helvetica-Bold", 26)
    c.drawCentredString(W / 2, y - 20, fac["letra"])
    c.setFont("Helvetica", 7)
    c.drawCentredString(W / 2, y - 40, f"COD. {fac['cod']}")

    c.setFont("Helvetica", 9)
    filas_izq = [
        f"Razón Social: {em['razon']}",
        f"Domicilio Comercial: {em['domicilio']}",
        f"Condición frente al IVA: {em['iva']}",
    ]
    filas_der = [
        f"Punto de Venta: {fac['pv']:05d}   Comp. Nro: {fac['nro']:08d}",
        f"Fecha de Emisión: {fac['fecha']}",
        f"CUIT: {em['cuit']}",
        "Ingresos Brutos: Exento",
        "Fecha de Inicio de Actividades: 01/03/2015",
    ]
    yy = y - 60
    for t in filas_izq:
        c.drawString(40, yy, t)
        yy -= 14
    yy = y - 20
    for t in filas_der:
        c.drawString(340, yy, t)
        yy -= 14

    y = y - 150
    c.line(40, y + 10, W - 40, y + 10)
    tipo_doc, nro_doc = rc["doc"]
    c.drawString(40, y - 4, f"{tipo_doc}: {nro_doc}")
    c.drawString(200, y - 4, f"Apellido y Nombre / Razón Social: {rc['razon']}")
    c.drawString(40, y - 18, f"Condición frente al IVA: {rc['iva']}")
    c.drawString(300, y - 18, f"Domicilio: {rc['domicilio']}")
    c.drawString(40, y - 32, "Condición de venta: Contado")
    c.line(40, y - 40, W - 40, y - 40)

    # ítems
    y -= 60
    c.setFont("Helvetica-Bold", 8)
    if fac["letra"] == "A":
        c.drawString(40, y, "Código Producto / Servicio Cantidad U. Medida Precio Unit. % Bonif Subtotal Alícuota IVA Subtotal c/IVA")
    else:
        c.drawString(40, y, "Código Producto / Servicio Cantidad U. Medida Precio Unit. % Bonif Imp. Bonif. Subtotal")
    c.setFont("Helvetica", 8)

    neto: Decimal = Decimal("0")
    iva: dict[str, Decimal] = {}
    for cod, desc, cant, um, pu, alic in fac["items"]:
        y -= 14
        sub = cant * pu
        if fac["letra"] == "A":
            tasa = Decimal(alic.replace(",", ".")) / 100
            iva_item = (sub * tasa).quantize(Decimal("0.01"))
            iva[alic] = iva.get(alic, Decimal("0")) + iva_item
            neto += sub
            linea = f"{cod} {desc} {ar(cant)} {um} {ar(pu)} 0,00 {ar(sub)} {alic}% {ar(sub + iva_item)}"
        else:
            neto += sub
            linea = f"{cod} {desc} {ar(cant)} {um} {ar(pu)} 0,00 0,00 {ar(sub)}"
        c.drawString(40, y, linea)

    # totales
    y = 220
    c.setFont("Helvetica", 9)
    if fac["letra"] == "A":
        filas = [("Importe Neto Gravado", neto)]
        for a in ("27", "21", "10,5", "5", "2,5", "0"):
            filas.append((f"IVA {a}%", iva.get(a, Decimal("0"))))
        filas.append(("Importe Otros Tributos", Decimal("0")))
        total = neto + sum(iva.values())
    else:
        filas = [("Subtotal", neto), ("Importe Otros Tributos", Decimal("0"))]
        total = neto
    filas.append(("Importe Total", total))
    for etiqueta, monto in filas:
        c.drawRightString(440, y, f"{etiqueta}: $")
        c.drawRightString(W - 40, y, ar(monto))
        y -= 13

    c.setFont("Helvetica-Bold", 9)
    c.drawString(340, 60, f"CAE N°: {fac['cae']}")
    c.drawString(340, 46, f"Fecha de Vto. de CAE: {fac['vto_cae']}")
    c.setFont("Helvetica-Oblique", 7)
    c.drawString(40, 30, "Comprobante de ejemplo con datos ficticios. No válido como factura.")
    c.save()
    return ruta


if __name__ == "__main__":
    for f in FACTURAS:
        print("✓", dibujar(f))
