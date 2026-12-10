"""Extrae los datos de una factura electrónica argentina (formato ARCA/AFIP) en PDF."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from . import cuit as cuitlib

# Código de comprobante ARCA -> (tipo, letra)
CODIGOS = {
    "001": ("Factura", "A"), "002": ("Nota de Débito", "A"), "003": ("Nota de Crédito", "A"),
    "006": ("Factura", "B"), "007": ("Nota de Débito", "B"), "008": ("Nota de Crédito", "B"),
    "011": ("Factura", "C"), "012": ("Nota de Débito", "C"), "013": ("Nota de Crédito", "C"),
    "051": ("Factura", "M"),
}

_NUM = r"-?[\d.]*\d(?:,\d{1,2})?"


@dataclass
class Item:
    codigo: str | None
    descripcion: str
    cantidad: Decimal | None
    unidad: str | None
    precio_unitario: Decimal | None
    subtotal: Decimal | None
    alicuota_iva: Decimal | None = None
    subtotal_con_iva: Decimal | None = None


@dataclass
class Factura:
    tipo: str | None = None
    letra: str | None = None
    codigo_comprobante: str | None = None
    punto_de_venta: int | None = None
    numero: int | None = None
    fecha_emision: date | None = None
    emisor_razon_social: str | None = None
    emisor_cuit: str | None = None
    emisor_condicion_iva: str | None = None
    receptor_razon_social: str | None = None
    receptor_cuit: str | None = None
    receptor_dni: str | None = None
    receptor_condicion_iva: str | None = None
    condicion_venta: str | None = None
    neto_gravado: Decimal | None = None
    no_gravado: Decimal | None = None
    exento: Decimal | None = None
    iva: dict[str, Decimal] = field(default_factory=dict)
    otros_tributos: Decimal | None = None
    subtotal: Decimal | None = None
    total: Decimal | None = None
    cae: str | None = None
    cae_vencimiento: date | None = None
    items: list[Item] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)
    archivo: str | None = None

    @property
    def numero_completo(self) -> str | None:
        if self.punto_de_venta is None or self.numero is None:
            return None
        return f"{self.punto_de_venta:05d}-{self.numero:08d}"

    @property
    def iva_total(self) -> Decimal:
        return sum(self.iva.values(), Decimal("0"))

    def to_dict(self) -> dict:
        d = asdict(self)
        d["numero_completo"] = self.numero_completo
        d["iva_total"] = self.iva_total
        return _serializable(d)


def _serializable(o):
    if isinstance(o, dict):
        return {k: _serializable(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_serializable(v) for v in o]
    if isinstance(o, Decimal):
        return float(o)
    if isinstance(o, date):
        return o.isoformat()
    return o


# ------------------------------------------------------------------ helpers

def numero_ar(s: str | None) -> Decimal | None:
    """'12.100,50' o '12100,50' o '12100.50' -> Decimal('12100.50')"""
    if not s:
        return None
    s = s.strip().replace("$", "").replace(" ", "")
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def _fecha(s: str | None) -> date | None:
    if not s:
        return None
    try:
        return datetime.strptime(s.strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def _buscar(patron: str, texto: str, flags=re.IGNORECASE) -> str | None:
    m = re.search(patron, texto, flags)
    return m.group(1).strip() if m else None


def _importe(etiqueta: str, texto: str) -> Decimal | None:
    return numero_ar(_buscar(etiqueta + r"\s*:?\s*\$?\s*(" + _NUM + ")", texto))


# ------------------------------------------------------------------ API

def extraer_texto(pdf: str | Path) -> str:
    import pdfplumber

    with pdfplumber.open(pdf) as doc:
        # ARCA imprime ORIGINAL / DUPLICADO / TRIPLICADO: con la primera página alcanza
        return doc.pages[0].extract_text() or ""


def parsear_pdf(pdf: str | Path) -> Factura:
    texto = extraer_texto(pdf)
    f = parsear_texto(texto)
    f.archivo = str(pdf)
    if not texto.strip():
        f.advertencias.append("El PDF no tiene texto (¿es un escaneo?). Necesita OCR.")
    return f


def parsear_texto(texto: str) -> Factura:
    f = Factura()

    # --- tipo de comprobante
    cod = _buscar(r"C[OÓ]D\.?\s*(?:N[°º]?\s*)?(\d{1,3})", texto)
    if cod:
        f.codigo_comprobante = cod.zfill(3)
        f.tipo, f.letra = CODIGOS.get(f.codigo_comprobante, (None, None))
    if not f.tipo:
        m = re.search(r"\b(FACTURA|NOTA DE CR[EÉ]DITO|NOTA DE D[EÉ]BITO)\b", texto, re.I)
        if m:
            f.tipo = m.group(1).title().replace("Credito", "Crédito").replace("Debito", "Débito")
    if not f.letra:
        f.letra = _buscar(r"^\s*([ABCM])\s*$", texto, re.MULTILINE)

    # --- numeración y fechas
    pv = _buscar(r"Punto de Venta\s*:?\s*(\d+)", texto)
    nro = _buscar(r"Comp\.?\s*Nro\.?\s*:?\s*(\d+)", texto)
    f.punto_de_venta = int(pv) if pv else None
    f.numero = int(nro) if nro else None
    f.fecha_emision = _fecha(_buscar(r"Fecha de Emisi[oó]n\s*:?\s*(\d{2}/\d{2}/\d{4})", texto))

    # --- partes: el primer CUIT es el emisor, el segundo el receptor
    cuits = re.findall(r"CUIT\s*:?\s*(\d{2}-?\d{8}-?\d)", texto, re.I)
    if cuits:
        f.emisor_cuit = cuitlib.limpiar(cuits[0])
    if len(cuits) > 1:
        f.receptor_cuit = cuitlib.limpiar(cuits[1])
    f.receptor_dni = _buscar(r"\bDNI\s*:?\s*(\d{7,8})", texto)

    f.emisor_razon_social = _buscar(
        r"^Raz[oó]n Social\s*:\s*(.+?)(?:\s{2,}|\s+(?:Fecha|Ingresos Brutos|CUIT|Domicilio)\b|$)",
        texto, re.I | re.M,
    )
    f.receptor_razon_social = _buscar(
        r"Apellido y Nombre\s*/\s*Raz[oó]n Social\s*:\s*(.+?)(?:\s{2,}|$)", texto, re.I | re.M
    )
    condiciones = re.findall(r"Condici[oó]n frente al IVA\s*:\s*(.+?)(?:\s+Domicilio|\s{2,}|$)", texto, re.I | re.M)
    if condiciones:
        f.emisor_condicion_iva = condiciones[0].strip()
    if len(condiciones) > 1:
        f.receptor_condicion_iva = condiciones[1].strip()
    f.condicion_venta = _buscar(r"Condici[oó]n de venta\s*:\s*(.+?)(?:\s{2,}|$)", texto, re.I | re.M)

    # --- importes
    f.neto_gravado = _importe(r"Importe Neto Gravado", texto)
    f.no_gravado = _importe(r"Importe Neto No Gravado", texto)
    f.exento = _importe(r"Importe Exento", texto)
    f.otros_tributos = _importe(r"Importe Otros Tributos", texto)
    f.subtotal = _importe(r"(?<!\w)Subtotal", texto)
    f.total = _importe(r"Importe Total", texto)
    for alic, monto in re.findall(r"IVA\s*(\d{1,2}(?:[.,]5)?)\s*%\s*:?\s*\$?\s*(" + _NUM + ")", texto, re.I):
        valor = numero_ar(monto)
        if valor:  # ARCA lista todas las alícuotas, muchas en 0
            f.iva[alic.replace(",", ".")] = valor

    # --- CAE
    f.cae = _buscar(r"CAE\s*N?[°º]?\s*:?\s*(\d{14})", texto)
    f.cae_vencimiento = _fecha(_buscar(r"Vto\.?\s*de\s*CAE\s*:?\s*(\d{2}/\d{2}/\d{4})", texto))

    f.items = _parsear_items(texto)
    _validar(f)
    return f


_UNIDADES = r"(unidades|unidad|kilogramos|kg|litros|lt|metros|mts|horas|hs|otras unidades|pack|docenas)"
_RE_ITEM = re.compile(
    r"^(?:(?P<codigo>[A-Z0-9][\w-]{0,15})\s+)?(?P<desc>.+?)\s+(?P<cant>\d+(?:,\d+)?)\s+"
    + _UNIDADES + r"\s+(?P<resto>.+)$",
    re.IGNORECASE,
)


def _parsear_items(texto: str) -> list[Item]:
    items = []
    lineas = texto.splitlines()
    try:
        inicio = next(i for i, l in enumerate(lineas) if re.search(r"Producto\s*/\s*Servicio", l, re.I))
    except StopIteration:
        return items
    for linea in lineas[inicio + 1:]:
        if re.search(r"Importe|Subtotal\s*:|CAE|Otros Tributos", linea, re.I):
            break
        m = _RE_ITEM.match(linea.strip())
        if not m:
            continue
        resto = m.group("resto")
        # Factura A: "... Subtotal 21% Subtotal_c/IVA"  |  B/C: "... Subtotal"
        partes = re.split(r"\s(\d{1,2}(?:,5)?)\s*%\s*", resto, maxsplit=1)
        antes = partes[0]
        alicuota = partes[1] if len(partes) == 3 else None
        nums = [numero_ar(n) for n in re.findall(_NUM, antes)]
        nums = [n for n in nums if n is not None]
        con_iva = numero_ar(partes[2].split()[0]) if alicuota and partes[2].split() else None
        items.append(Item(
            codigo=m.group("codigo"),
            descripcion=m.group("desc").strip(),
            cantidad=numero_ar(m.group("cant")),
            unidad=m.group(4).lower(),
            precio_unitario=nums[0] if nums else None,
            subtotal=nums[-1] if nums else None,
            alicuota_iva=numero_ar(alicuota) if alicuota else None,
            subtotal_con_iva=con_iva,
        ))
    return items


def _validar(f: Factura) -> None:
    av = f.advertencias
    if f.emisor_cuit and not cuitlib.es_valido(f.emisor_cuit):
        av.append(f"CUIT del emisor con dígito verificador inválido: {f.emisor_cuit}")
    if f.receptor_cuit and not cuitlib.es_valido(f.receptor_cuit):
        av.append(f"CUIT del receptor con dígito verificador inválido: {f.receptor_cuit}")
    if not f.cae:
        av.append("No se encontró CAE: puede no ser un comprobante electrónico válido.")
    if f.total is None:
        av.append("No se encontró el importe total.")
    elif f.letra == "A" and f.neto_gravado is not None:
        calculado = (f.neto_gravado + f.iva_total + (f.no_gravado or 0) + (f.exento or 0)
                     + (f.otros_tributos or 0))
        if abs(calculado - f.total) > Decimal("0.05"):
            av.append(f"Neto + IVA + otros ({calculado}) no coincide con el total ({f.total}).")
    if f.cae_vencimiento and f.fecha_emision and f.cae_vencimiento < f.fecha_emision:
        av.append("El vencimiento del CAE es anterior a la fecha de emisión.")
