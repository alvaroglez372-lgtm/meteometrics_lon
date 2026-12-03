from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots


DATA_DIR = Path(__file__).with_name("data")
CITY_ORDER = ("Madrid", "Londres")
CITY_COLORS = {"Madrid": "#D62728", "Londres": "#1F77B4"}
MONTH_NAMES = (
    "Ene",
    "Feb",
    "Mar",
    "Abr",
    "May",
    "Jun",
    "Jul",
    "Ago",
    "Sep",
    "Oct",
    "Nov",
    "Dic",
)

st.set_page_config(page_title="Clima: Madrid y Londres", layout="wide")
st.title("Comparativa meteorológica: Madrid y Londres")

required_files = (
    DATA_DIR / "df_total.parquet",
    DATA_DIR / "resumen_ciudad.parquet",
)
missing_files = [path.name for path in required_files if not path.exists()]
if missing_files:
    st.error(
        "No se encuentran los datos Parquet requeridos: "
        f"{', '.join(missing_files)}. Ejecuta primero app.py."
    )
    st.stop()

df_total = pd.read_parquet(required_files[0], engine="pyarrow")
resumen_ciudad = pd.read_parquet(required_files[1], engine="pyarrow")

periodo_inicio = pd.to_datetime(
    df_total[["year", "month"]].assign(day=1)
).min()
periodo_fin = pd.to_datetime(
    df_total[["year", "month"]].assign(day=1)
).max()
st.caption(
    f"Datos mensuales desde {periodo_inicio:%m/%Y} hasta {periodo_fin:%m/%Y}."
)

st.subheader("Resumen instantáneo")
resumen_por_ciudad = resumen_ciudad.set_index("city")
columnas_resumen = st.columns(len(CITY_ORDER))
for city, column in zip(CITY_ORDER, columnas_resumen):
    color = CITY_COLORS[city]
    metrics = resumen_por_ciudad.loc[city]
    with column:
        st.markdown(
            f"<h3 style='color: {color};'>{city}</h3>",
            unsafe_allow_html=True,
        )
        st.metric(
            "Temperatura media histórica",
            f"{metrics['temperature_mean_historical']:.1f} °C",
        )
        st.metric(
            "Precipitación histórica total",
            f"{metrics['total_rain_mm']:,.1f} mm",
        )

st.subheader("Evolución de temperaturas")
datos_evolucion = df_total.copy()
datos_evolucion["period"] = pd.to_datetime(
    datos_evolucion[["year", "month"]].assign(day=1)
)
datos_evolucion = datos_evolucion.sort_values("period")

fig_evolucion = go.Figure()
for city in CITY_ORDER:
    datos_ciudad = datos_evolucion[datos_evolucion["city"] == city]
    color = CITY_COLORS[city]
    color_banda = (
        "rgba(214, 39, 40, 0.16)"
        if city == "Madrid"
        else "rgba(31, 119, 180, 0.16)"
    )

    fig_evolucion.add_trace(
        go.Scatter(
            x=datos_ciudad["period"],
            y=datos_ciudad["metrics.temperature.min"],
            mode="lines",
            line={"width": 0},
            showlegend=False,
            hoverinfo="skip",
        )
    )
    fig_evolucion.add_trace(
        go.Scatter(
            x=datos_ciudad["period"],
            y=datos_ciudad["metrics.temperature.max"],
            mode="lines",
            name=f"{city}: rango mín.-máx.",
            line={"color": color, "width": 1},
            fill="tonexty",
            fillcolor=color_banda,
            connectgaps=False,
            hovertemplate="%{x|%b %Y}<br>Máxima: %{y:.1f} °C<extra>"
            + city
            + "</extra>",
        )
    )
    fig_evolucion.add_trace(
        go.Scatter(
            x=datos_ciudad["period"],
            y=datos_ciudad["metrics.temperature.avg"],
            mode="lines",
            name=f"{city}: media",
            line={"color": color, "width": 2},
            hovertemplate="%{x|%b %Y}<br>Media: %{y:.1f} °C<extra>"
            + city
            + "</extra>",
        )
    )

fig_evolucion.update_layout(
    xaxis_title="Mes",
    yaxis_title="Temperatura (°C)",
    hovermode="x unified",
    legend_title="Ciudad y serie",
    margin={"t": 20},
)
st.plotly_chart(fig_evolucion, width="stretch")

medias_termicas = df_total.groupby("city")["metrics.temperature.avg"].mean()
rangos_termicos = df_total.groupby("city")["thermal_range"].mean()
ciudad_mas_calida = medias_termicas.idxmax()
ciudad_mas_variable = rangos_termicos.idxmax()
st.markdown(
    "**Interpretación:** "
    f"{ciudad_mas_calida} presenta la mayor temperatura media histórica "
    f"({medias_termicas[ciudad_mas_calida]:.1f} °C frente a "
    f"{medias_termicas.drop(ciudad_mas_calida).iloc[0]:.1f} °C). "
    f"La banda muestra los extremos mensuales; en promedio, "
    f"{ciudad_mas_variable} tiene una mayor oscilación entre máximas y mínimas "
    f"({rangos_termicos[ciudad_mas_variable]:.1f} °C)."
)

st.subheader("Perfil climático mensual")
perfil_mensual = df_total.groupby(["city", "month"], as_index=False).agg(
    temperature_avg=("metrics.temperature.avg", "mean"),
    precipitation_avg=("metrics.precipitation.avg", "mean"),
)

fig_radar = make_subplots(
    rows=1,
    cols=2,
    specs=[[{"type": "polar"}, {"type": "polar"}]],
    subplot_titles=("Temperatura media (°C)", "Precipitación media (mm)"),
)
theta = list(MONTH_NAMES) + [MONTH_NAMES[0]]
for city in CITY_ORDER:
    datos_ciudad = (
        perfil_mensual[perfil_mensual["city"] == city]
        .set_index("month")
        .reindex(range(1, 13))
    )
    color = CITY_COLORS[city]
    color_relleno = (
        "rgba(214, 39, 40, 0.14)"
        if city == "Madrid"
        else "rgba(31, 119, 180, 0.14)"
    )

    fig_radar.add_trace(
        go.Scatterpolar(
            theta=theta,
            r=datos_ciudad["temperature_avg"].tolist()
            + [datos_ciudad["temperature_avg"].iloc[0]],
            name=city,
            line={"color": color, "width": 2},
            fill="toself",
            fillcolor=color_relleno,
        ),
        row=1,
        col=1,
    )
    fig_radar.add_trace(
        go.Scatterpolar(
            theta=theta,
            r=datos_ciudad["precipitation_avg"].tolist()
            + [datos_ciudad["precipitation_avg"].iloc[0]],
            name=city,
            line={"color": color, "width": 2},
            fill="toself",
            fillcolor=color_relleno,
            showlegend=False,
        ),
        row=1,
        col=2,
    )

fig_radar.update_layout(
    height=560,
    polar={"radialaxis": {"title": "°C", "visible": True}},
    polar2={"radialaxis": {"title": "mm", "visible": True}},
    legend_title="Ciudad",
    margin={"t": 70},
)
st.plotly_chart(fig_radar, width="stretch")
st.caption(
    "Los radares separan temperatura y precipitación para conservar sus "
    "respectivas unidades y escalas."
)

for city in CITY_ORDER:
    perfil_ciudad = perfil_mensual[perfil_mensual["city"] == city]
    mes_mas_calido = perfil_ciudad.loc[perfil_ciudad["temperature_avg"].idxmax()]
    mes_mas_lluvioso = perfil_ciudad.loc[
        perfil_ciudad["precipitation_avg"].idxmax()
    ]
    st.markdown(
        f"- **{city}:** el mes más cálido es "
        f"{MONTH_NAMES[int(mes_mas_calido['month']) - 1]} "
        f"({mes_mas_calido['temperature_avg']:.1f} °C de media), y el más "
        f"lluvioso es {MONTH_NAMES[int(mes_mas_lluvioso['month']) - 1]} "
        f"({mes_mas_lluvioso['precipitation_avg']:.1f} mm de media)."
    )
