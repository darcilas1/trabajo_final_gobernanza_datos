# Auditoría de gobernanza y privacidad — Saber 11° 2020-2

Trabajo final del curso de **Gestión y Gobernanza de Datos**.

Auditamos el dataset de resultados Saber 11° 2020-2 del ICFES (publicado en
datos.gov.co, identificador `rnvb-vnyh`) desde la perspectiva del equipo
de gobierno de datos que va a aprobar o rechazar su publicación.

## Equipo

- Juan Simon ospina
- Sebastían Duran
- Daniel Arcila

## Qué entregamos

- `notebooks/auditoria_saber11.ipynb` — cuaderno reproducible con las 6
  secciones requeridas (ficha, calidad, sensibilidad/PII, k-anonymity,
  ataque exploratorio, plan de remediación).
- `report/informe.pdf` — informe ejecutivo en PDF, ajustado a la rúbrica
  (cuerpo principal de 5 a 8 páginas, más anexos).
- `report/informe.md` — fuente del informe en Markdown (renderizado con
  Pandoc, dependencia externa al entorno Python, + WeasyPrint).
- `data/generar_dataset.py` — generador del dataset demo reproducible.
- `outputs/saber11_publicable.csv` — dataset remediado (ejemplo de salida
  final tras aplicar las acciones P0+P1).
- `outputs/fig_*.png` — figuras del cuaderno.

## Cómo correr esto en otra máquina

```bash
# 1. Clonar
git clone <url>
cd auditoria_saber11

# 2. Crear entorno
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Generar el dataset demo (semilla fija, output bit-identical)
python data/generar_dataset.py 50000 42

# 5. Ejecutar el cuaderno completo
jupyter nbconvert --to notebook --execute notebooks/auditoria_saber11.ipynb \
    --output auditoria_saber11_ejecutado.ipynb
```

O abrir el cuaderno en Jupyter / Colab / VS Code y ejecutar las celdas en
orden.

## Modos de operación del cuaderno

En la primera celda del cuaderno hay una variable:

```python
USAR_DATOS_REALES = False
```

- **`True` (modo recomendado para la auditoría)** — descarga una muestra
  real de 50 000 filas desde la API Socrata de datos.gov.co, la normaliza
  al subconjunto núcleo de 35 columnas auditadas y permite validar que el
  análisis se sostiene sobre datos públicos reales. Requiere conexión a
  internet.
- **`False` (modo de entrega reproducible)** — usa el dataset demo generado
  por `data/generar_dataset.py`. 50 100 filas, 35 columnas, mismo esquema
  núcleo y problemas de calidad inyectados realistas. Garantiza
  reproducibilidad bit a bit para la revisión del docente.

## Por qué mantenemos un dataset demo

El dataset oficial pesa más de 1 GB y tiene 700k+ registros, lo cual no
es razonable distribuir en un repositorio. Por eso el cuaderno soporta
dos modos: valida la auditoría sobre una muestra real descargada por
script dentro del mismo notebook y además conserva un demo reproducible
para congelar resultados. El demo garantiza que el docente:

- Pueda ejecutar el cuaderno sin descargar 1 GB.
- Obtenga exactamente los mismos números que reporta el informe.
- Pueda cambiar a datos reales con un solo flag si quiere validar.

## Estructura del repositorio

```
auditoria_saber11/
├── data/
│   ├── generar_dataset.py        # generador reproducible
│   ├── saber11_demo.csv          # dataset demo (generado, ~12 MB)
│   └── manifiesto.txt            # hash + semilla + fecha
├── notebooks/
│   └── auditoria_saber11.ipynb   # cuaderno principal (las 6 secciones)
├── report/
│   ├── informe.md                # informe en markdown
│   ├── informe.pdf               # informe renderizado
│   └── style.css                 # estilo del PDF
├── outputs/
│   ├── fig_completitud.png
│   ├── fig_kanon.png
│   ├── fig_puntaje_estrato.png
│   └── saber11_publicable.csv    # ejemplo de salida remediada
├── requirements.txt
└── README.md
```

## Cómo regenerar el informe PDF

`pandoc` no viene en `requirements.txt` porque no es una librería de
Python sino un binario externo. Hay que instalarlo por separado.

```bash
cd report
pandoc informe.md -o informe.html --standalone --css=style.css \
    --toc --toc-depth=2 --highlight-style=tango
python -c "from weasyprint import HTML, CSS; \
    HTML('informe.html').write_pdf('informe.pdf', stylesheets=[CSS('style.css')])"
```

## Marcos aplicados

- **DAMA-DMBOK2** — Data Governance, Data Quality, Metadata Management,
  Reference Data Management, Data Security & Privacy, Data Architecture.
- **Ley 1581 de 2012** y **Decreto 1377 de 2013** — habeas data Colombia.
- **k-anonymity** (Sweeney, 2002) como métrica operacional de riesgo.

## Uso de IA

Declarado en el cuaderno (apéndice) y en el informe (anexo). Resumen: IA
para redacción de prosa y esqueleto del cuaderno; clasificación,
priorización y mapeo a marcos los hizo el equipo. Toda cifra del
informe es reproducible bit a bit desde el cuaderno.

## Licencia

MIT para el código del repositorio. El dataset original es público (datos
abiertos del ICFES).
