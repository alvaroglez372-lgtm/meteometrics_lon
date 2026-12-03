from pathlib import Path

import requests
import pandas as pd

url_mad = "https://meteometrics.rlopez.org/historical-data/MAD"
url_lon = "https://meteometrics.rlopez.org/historical-data/LON"

try:
    # Realiza la petición para Madrid
    response = requests.get(url_mad)
    response.raise_for_status()
    raw_data_madrid = response.json()

    # Realiza la petición para Londres
    response = requests.get(url_lon)
    response.raise_for_status()
    raw_data_londres = response.json()

    df_madrid = pd.json_normalize(raw_data_madrid)
    df_madrid.insert(0, "city", "Madrid")

    df_londres = pd.json_normalize(raw_data_londres)
    df_londres.insert(0, "city", "Londres")

    df = pd.concat([df_madrid, df_londres], ignore_index=True)

    registros_iniciales = len(df)
    columnas_unidad = [
        "metrics.temperature.unit",
        "metrics.precipitation.unit",
    ]
    columnas_metricas = df.columns[
        df.columns.str.startswith("metrics.")
    ].difference(columnas_unidad)
    columnas_numericas = df.columns.difference(["city", *columnas_unidad])

    # Corrige el separador decimal antes de convertir los valores a números.
    df[columnas_metricas] = df[columnas_metricas].replace(",", ".", regex=True)
    df[columnas_numericas] = df[columnas_numericas].apply(
        pd.to_numeric, errors="coerce"
    )

    # Trata el valor centinela como dato ausente.
    df[columnas_numericas] = df[columnas_numericas].replace(-999.0, float("nan"))

    claves = ["city", "year", "month"]
    df = df.drop_duplicates(subset=claves)
    registros_borrados = registros_iniciales - len(df)
    df = df.sort_values(claves, ignore_index=True)

    # Convierte únicamente las filas cuyas unidades originales lo requieren.
    temperatura_en_fahrenheit = df["metrics.temperature.unit"].eq("F")
    columnas_temperatura = [
        "metrics.temperature.max",
        "metrics.temperature.avg",
        "metrics.temperature.min",
    ]
    df.loc[temperatura_en_fahrenheit, columnas_temperatura] = (
        df.loc[temperatura_en_fahrenheit, columnas_temperatura] - 32
    ) * 5 / 9
    df.loc[temperatura_en_fahrenheit, "metrics.temperature.unit"] = "C"

    lluvia_en_pulgadas = df["metrics.precipitation.unit"].eq("inches")
    df.loc[lluvia_en_pulgadas, "metrics.precipitation.avg"] = (
        df.loc[lluvia_en_pulgadas, "metrics.precipitation.avg"] * 25.4
    )
    df.loc[lluvia_en_pulgadas, "metrics.precipitation.unit"] = "mm"

    # Guarda un resumen de los registros antes y después de eliminar duplicados.
    informe = Path(__file__).with_name("informe_limpieza.txt")
    informe.write_text(
        "Informe de limpieza de datos meteorológicos\n"
        f"Registros iniciales: {registros_iniciales}\n"
        f"Registros borrados: {registros_borrados}\n"
        f"Registros finales: {len(df)}\n",
        encoding="utf-8",
    )

    df_total = df

    # Calcula la amplitud térmica y la lluvia acumulada por ciudad y año.
    df_total["thermal_range"] = (
        df_total["metrics.temperature.max"] - df_total["metrics.temperature.min"]
    )
    df_total["cumulative_rain_year"] = df_total.groupby(
        ["city", "year"]
    )["metrics.precipitation.avg"].cumsum()

    # La lluvia se normaliza contra el máximo histórico observado en cada ciudad.
    max_lluvia_ciudad = df_total.groupby("city")[
        "metrics.precipitation.avg"
    ].transform("max")
    df_total["kpi.heat_stress_index"] = df_total[
        "metrics.temperature.max"
    ] * (
        1
        - df_total["metrics.precipitation.avg"].div(
            max_lluvia_ciudad.where(max_lluvia_ciudad.ne(0))
        )
    )

    # Compara cada media mensual con el histórico de su propia ciudad.
    media_ciudad = df_total.groupby("city")[
        "metrics.temperature.avg"
    ].transform("mean")
    desviacion_ciudad = df_total.groupby("city")[
        "metrics.temperature.avg"
    ].transform("std")
    df_total["kpi.temp_zscore"] = (
        df_total["metrics.temperature.avg"] - media_ciudad
    ).div(desviacion_ciudad.where(desviacion_ciudad.ne(0)))

    resumen_ciudad = df_total.groupby("city", as_index=False).agg(
        temperature_mean_historical=("metrics.temperature.avg", "mean"),
        total_rain_mm=("metrics.precipitation.avg", "sum"),
    )
    resumen_anual = df_total.groupby(
        ["city", "year"], as_index=False
    ).agg(
        temperature_max_absolute=("metrics.temperature.max", "max"),
        temperature_min_absolute=("metrics.temperature.min", "min"),
    )

    # Crea la carpeta de salida y guarda los tres DataFrames con el motor PyArrow.
    carpeta_data = Path(__file__).with_name("data")
    carpeta_data.mkdir(parents=True, exist_ok=True)
    df_total.to_parquet(
        carpeta_data / "df_total.parquet", engine="pyarrow", index=False
    )
    resumen_ciudad.to_parquet(
        carpeta_data / "resumen_ciudad.parquet", engine="pyarrow", index=False
    )
    resumen_anual.to_parquet(
        carpeta_data / "resumen_anual.parquet", engine="pyarrow", index=False
    )

    print(df_total)
    print("\nResumen por ciudad:")
    print(resumen_ciudad)
    print("\nResumen anual:")
    print(resumen_anual)

except requests.exceptions.RequestException as e:
    print(f'Error en la petición: {e}')

