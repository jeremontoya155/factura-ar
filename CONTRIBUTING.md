# Cómo colaborar

¡Gracias por sumarte! Lo más útil ahora mismo:

1. **Formatos que no se leen bien**: si una factura de tu sistema (Tango, Xubio, Colppy, Alegra, etc.) no se parsea, abrí un issue con el texto que devuelve `python -c "from factura_ar.parser import extraer_texto; print(extraer_texto('tu.pdf'))"`. **Reemplazá antes los datos reales** (CUIT, nombres, montos).
2. **Notas de crédito/débito, Factura E y M**: agregar ejemplos y tests.
3. **OCR** para facturas escaneadas.
4. **Lectura del QR de ARCA** como fuente alternativa de datos.

## Entorno

```bash
git clone https://github.com/jeremontoya155/factura-ar
cd factura-ar
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python ejemplos/generar_ejemplos.py
pytest
```

## Reglas

- PRs chicos y con test.
- **Nunca subas facturas reales.** Usá `ejemplos/generar_ejemplos.py` para crear casos ficticios.
