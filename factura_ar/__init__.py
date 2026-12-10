"""Parser de facturas electrónicas argentinas (ARCA/AFIP) en PDF -> JSON/CSV."""

__version__ = "0.1.0"

from .parser import Factura, Item, parsear_pdf, parsear_texto  # noqa: E402,F401
from . import cuit  # noqa: E402,F401
