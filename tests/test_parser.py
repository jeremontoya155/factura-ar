from decimal import Decimal
from pathlib import Path

import pytest

from factura_ar import cuit, parsear_pdf, parsear_texto
from factura_ar.parser import numero_ar

PDFS = Path(__file__).parent.parent / "ejemplos" / "pdfs"


# ---------------------------------------------------------------- CUIT

@pytest.mark.parametrize("c,ok", [
    ("30-70000001-6", True),
    ("30700000016", True),
    ("30700000017", False),
    ("123", False),
    ("99700000016", False),
])
def test_cuit_valido(c, ok):
    assert cuit.es_valido(c) is ok


def test_cuit_formato():
    assert cuit.formatear("30700000016") == "30-70000001-6"
    assert cuit.tipo_persona("30700000016") == "juridica"


# ---------------------------------------------------------------- números

@pytest.mark.parametrize("s,esperado", [
    ("12100,00", Decimal("12100.00")),
    ("12.100,50", Decimal("12100.50")),
    ("$ 0,00", Decimal("0.00")),
    ("441400.00", Decimal("441400.00")),
])
def test_numero_ar(s, esperado):
    assert numero_ar(s) == esperado


# ---------------------------------------------------------------- PDFs de ejemplo

@pytest.fixture(scope="session", autouse=True)
def generar_pdfs():
    if not (PDFS / "factura_A_ejemplo.pdf").exists():
        pytest.importorskip("reportlab")
        import runpy
        runpy.run_path(str(PDFS.parent / "generar_ejemplos.py"), run_name="__main__")


def test_factura_a():
    f = parsear_pdf(PDFS / "factura_A_ejemplo.pdf")
    assert (f.tipo, f.letra, f.codigo_comprobante) == ("Factura", "A", "001")
    assert f.numero_completo == "00003-00001234"
    assert f.emisor_cuit == "30700000016"
    assert f.emisor_razon_social == "DEMO SERVICIOS DIGITALES SRL"
    assert f.receptor_razon_social == "CLIENTE EJEMPLO SA"
    assert f.neto_gravado == Decimal("370000.00")
    assert f.iva == {"21": Decimal("65100.00"), "10.5": Decimal("6300.00")}
    assert f.total == Decimal("441400.00")
    assert f.cae == "76491234567890"
    assert len(f.items) == 3
    assert f.items[0].subtotal == Decimal("250000.00")
    assert f.items[0].subtotal_con_iva == Decimal("302500.00")
    assert f.items[2].alicuota_iva == Decimal("10.5")
    assert f.advertencias == []


def test_factura_b_consumidor_final():
    f = parsear_pdf(PDFS / "factura_B_ejemplo.pdf")
    assert f.letra == "B"
    assert f.receptor_dni == "30111222"
    assert f.receptor_cuit is None
    assert f.total == Decimal("36300.00")
    assert f.advertencias == []


def test_factura_c_monotributo():
    f = parsear_pdf(PDFS / "factura_C_ejemplo.pdf")
    assert f.letra == "C"
    assert f.emisor_condicion_iva == "Responsable Monotributo"
    assert f.subtotal == Decimal("110000.00")
    assert f.total == Decimal("110000.00")
    assert f.iva == {}
    assert len(f.items) == 2


def test_detecta_totales_inconsistentes():
    f = parsear_texto(
        "COD. 01\nCUIT: 30700000016\nImporte Neto Gravado: $ 100,00\nIVA 21%: $ 21,00\n"
        "Importe Total: $ 200,00\nCAE N°: 12345678901234\n"
    )
    assert any("no coincide" in a for a in f.advertencias)


def test_to_dict_es_json():
    import json
    f = parsear_pdf(PDFS / "factura_A_ejemplo.pdf")
    json.dumps(f.to_dict())
