# factura-ar

Leé facturas electrónicas argentinas (ARCA/AFIP) en PDF y sacá los datos en **JSON o CSV**. Para contadores, pymes y devs que están cansados de copiar facturas a mano.

```bash
factura-ar factura.pdf
```

```json
{
  "tipo": "Factura",
  "letra": "A",
  "numero_completo": "00003-00001234",
  "fecha_emision": "2026-12-05",
  "emisor_cuit": "30700000016",
  "emisor_razon_social": "DEMO SERVICIOS DIGITALES SRL",
  "receptor_razon_social": "CLIENTE EJEMPLO SA",
  "neto_gravado": 370000.0,
  "iva": { "21": 65100.0, "10.5": 6300.0 },
  "total": 441400.0,
  "cae": "76491234567890",
  "cae_vencimiento": "2026-12-15",
  "items": [ { "descripcion": "Desarrollo de sitio web", "cantidad": 1.0, "subtotal": 250000.0, "alicuota_iva": 21.0 } ],
  "advertencias": []
}
```

## Qué extrae

- Tipo, letra (A, B, C, M) y código de comprobante
- Punto de venta, número y fecha de emisión
- CUIT, razón social y condición frente al IVA de emisor y receptor (o DNI si es consumidor final)
- Neto gravado, IVA por alícuota, otros tributos y total
- CAE y su vencimiento
- Ítems: código, descripción, cantidad, unidad, precio unitario, subtotal y alícuota

Además **valida**: dígito verificador de los CUIT, que neto + IVA coincida con el total y que haya CAE. Los problemas aparecen en `advertencias`.

## Instalación

```bash
pip install git+https://github.com/jeremontoya155/factura-ar
```

## Uso

```bash
# una factura -> JSON por pantalla
factura-ar factura.pdf

# una carpeta entera -> CSV para Excel
factura-ar facturas_diciembre/ --csv resumen.csv

# validar un CUIT
factura-ar --validar-cuit 30-70000001-6
```

Desde Python:

```python
from factura_ar import parsear_pdf

f = parsear_pdf("factura.pdf")
print(f.total, f.iva, f.cae)
print(f.to_dict())
```

## Probalo sin facturas reales

El repo trae un generador de facturas **ficticias** con el mismo formato que "Comprobantes en línea":

```bash
pip install reportlab
python ejemplos/generar_ejemplos.py
factura-ar ejemplos/pdfs/
```

## Limitaciones

- Está pensado para el PDF que genera **Comprobantes en línea / Facturador de ARCA**. Otros sistemas (Tango, Xubio, etc.) pueden necesitar ajustes: abrí un issue.
- Las facturas escaneadas (imagen) no tienen texto y necesitan OCR: todavía no está soportado.
- No reemplaza la consulta oficial de validez del comprobante en ARCA.

## Roadmap

- [ ] Notas de crédito y débito con tests propios
- [ ] Leer el QR de ARCA
- [ ] OCR para escaneos
- [ ] Soporte para PDFs de Tango, Xubio y Colppy

¿Querés colaborar? Mirá [CONTRIBUTING.md](CONTRIBUTING.md).

## Aviso

Proyecto independiente, no afiliado a ARCA/AFIP. Todos los datos de ejemplo son ficticios.

Licencia MIT · Hecho en Córdoba por [OneVision Company](https://onevisioncompany.org/)
