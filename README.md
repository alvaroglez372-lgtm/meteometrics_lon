# Meteorología de Madrid y Londres

[**Abrir el dashboard interactivo en Streamlit**](https://meteometricslon-utxgkrv5cht3zgvgg8wnce.streamlit.app/)

Proyecto de análisis de datos meteorológicos históricos obtenidos desde la API
de Meteometrics. El flujo descarga los datos de Madrid y Londres, los limpia y
normaliza, calcula indicadores y resúmenes, y los guarda en formato Parquet.
Un dashboard interactivo permite explorar y comparar los resultados.

## Funcionalidades

- Consulta los datos históricos de Madrid (`MAD`) y Londres (`LON`).
- Aplana las respuestas JSON y unifica ambas ciudades en un único DataFrame.
- Limpia los datos: corrige decimales con coma, convierte columnas numéricas,
  trata `-999.0` como valor nulo, elimina duplicados y ordena por ciudad y fecha.
- Convierte las temperaturas a grados Celsius y la precipitación a milímetros.
- Enriquece los datos con:
  - `thermal_range`: diferencia entre temperatura máxima y mínima.
  - `cumulative_rain_year`: precipitación acumulada por ciudad y año.
  - `kpi.heat_stress_index`: temperatura máxima ponderada por el déficit de
    precipitación de la ciudad.
  - `kpi.temp_zscore`: anomalía de la temperatura media mensual respecto al
    histórico de su ciudad.
- Guarda los datos consolidados y los resúmenes en archivos Parquet utilizando
  PyArrow.
- Genera un informe con el número de registros iniciales, eliminados y finales.
- Incluye un dashboard Streamlit con resúmenes, una banda de temperaturas y
  radares del perfil mensual. Madrid se muestra en rojo y Londres en azul.

## Requisitos

- Python 3.12
- Acceso a Internet para consultar la API y actualizar los datos.

## Instalación

Desde PowerShell, en la carpeta del proyecto:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Si abres otra terminal, activa de nuevo el entorno con
`.\.venv\Scripts\Activate.ps1`.

## Ejecutar el dashboard interactivo

Desde PowerShell, en la carpeta raíz del proyecto (la que contiene `app.py` y
`dashboard.py`):

1. Genera los datos Parquet. Es necesario hacerlo la primera vez, porque el
   dashboard los lee desde `data/`. También puedes repetirlo para actualizar los
   datos desde la API:

   ```powershell
   python app.py
   ```

   Espera a que el comando termine. Creará o actualizará:

   - `data\df_total.parquet`: datos meteorológicos unificados, limpios y
     enriquecidos.
   - `data\resumen_ciudad.parquet`: temperatura media histórica y precipitación
     total por ciudad.
   - `data\resumen_anual.parquet`: temperaturas máximas y mínimas absolutas por
     ciudad y año.
   - `informe_limpieza.txt`: recuento de registros iniciales, borrados y
     finales.

2. Inicia Streamlit:

   ```powershell
   python -m streamlit run dashboard.py
   ```

3. Abre en el navegador la dirección que Streamlit muestra en la terminal,
   normalmente `http://localhost:8501`.

Para cerrar el dashboard, vuelve a la terminal y pulsa `Ctrl+C`. Si los archivos
Parquet ya existen y no necesitas actualizar los datos, puedes iniciar
Streamlit directamente con el paso 2. Si `data/` no está presente (por ejemplo,
después de clonar el repositorio), ejecuta primero `python app.py`.

## Publicar el dashboard en GitHub

GitHub almacena el código, pero no ejecuta la aplicación. Para compartirla con
un enlace público, despliega el proyecto en
[Streamlit Community Cloud](https://share.streamlit.io/):

1. Sube el código, `requirements.txt` y la carpeta `data/` a un repositorio de
   GitHub.
2. Asegúrate de incluir al menos `data/df_total.parquet` y
   `data/resumen_ciudad.parquet`. El dashboard lee esos archivos al iniciarse;
   Community Cloud no ejecuta `app.py` automáticamente.
3. En Community Cloud, conecta tu cuenta de GitHub, crea una app y selecciona
   el repositorio, la rama y `dashboard.py` como archivo principal.
4. Cuando el despliegue termine, comparte la URL `*.streamlit.app` que te
   proporcione el servicio.
5. Añade esa URL al principio de este README, por ejemplo:
   `[Abrir dashboard interactivo](https://<tu-app>.streamlit.app)`.

Consulta la [guía oficial de despliegue](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app).

## Fuente de datos

- Madrid: <https://meteometrics.rlopez.org/historical-data/MAD>
- Londres: <https://meteometrics.rlopez.org/historical-data/LON>

## Estructura del proyecto

```text
meteometrics_lon/
├── app.py
├── dashboard.py
├── README.md
├── requirements.txt
├── informe_limpieza.txt       # generado por app.py
└── data/                      # generada por app.py
    ├── df_total.parquet
    ├── resumen_ciudad.parquet
    └── resumen_anual.parquet
```
