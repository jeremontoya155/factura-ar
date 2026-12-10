"""Validación y formato de CUIT/CUIL argentinos."""

from __future__ import annotations

import re

_PESOS = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)
_PREFIJOS = {"20", "23", "24", "25", "26", "27", "30", "33", "34"}


def limpiar(cuit: str) -> str:
    """'30-71234567-1' -> '30712345671'"""
    return re.sub(r"\D", "", cuit or "")


def digito_verificador(base10: str) -> int | None:
    """Calcula el dígito verificador para los primeros 10 dígitos. None si no tiene."""
    base10 = limpiar(base10)
    if len(base10) != 10:
        raise ValueError("Se necesitan exactamente 10 dígitos")
    resto = sum(int(d) * p for d, p in zip(base10, _PESOS)) % 11
    dv = 11 - resto
    if dv == 11:
        return 0
    if dv == 10:
        return None  # ARCA cambia el prefijo (23/24/33) para estos casos
    return dv


def es_valido(cuit: str) -> bool:
    c = limpiar(cuit)
    if len(c) != 11 or c[:2] not in _PREFIJOS:
        return False
    return digito_verificador(c[:10]) == int(c[10])


def formatear(cuit: str) -> str:
    """'30712345671' -> '30-71234567-1'"""
    c = limpiar(cuit)
    return f"{c[:2]}-{c[2:10]}-{c[10]}" if len(c) == 11 else cuit


def tipo_persona(cuit: str) -> str | None:
    c = limpiar(cuit)
    if c[:2] in {"30", "33", "34"}:
        return "juridica"
    if c[:2] in {"20", "23", "24", "25", "26", "27"}:
        return "humana"
    return None
