"""Tablero: solo lee data/processed."""
import sys
from datetime import timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

import branca.colormap as cm
import folium
import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit_folium import st_folium

from src import config as c
from src.ingestion.grilla import Grilla

st.set_page_config(page_title="Fantasmas de Metano", page_icon="👻", layout="wide")
st.title("👻 Fantasmas de Metano")
st.warning("Anomalías candidatas, no fugas confirmadas.")

sufijo = f"{c.DATE_START_PARSED:%Y%m%d}_{c.DATE_END_PARSED:%Y%m%d}.parquet"
rutas = [RAIZ / "data" / "processed" / f"{n}_{sufijo}" for n in ("daily", "ranking")]
if not all(r.exists() for r in rutas):
    st.info("Faltan datos. Ejecutá: python -m src.pipeline --source sample")
    st.stop()
daily, ranking = (pd.read_parquet(r) for r in rutas)
if ranking.empty:
    st.info("Ninguna celda tiene datos suficientes.")
    st.stop()

desde, hasta = daily["date"].min(), daily["date"].max()
ultimo = c.DATE_END_PARSED - timedelta(days=1)
if desde > c.DATE_START_PARSED or hasta < ultimo:
    st.error(
        f"Cobertura parcial. Pedido: {c.DATE_START_PARSED} a {ultimo}. "
        f"Disponible: {desde} a {hasta}."
    )
m1, m2, m3 = st.columns(3)
m1.metric("Fechas con datos", daily["date"].nunique())
m2.metric("Fechas con z válido", daily.loc[daily["z"].notna(), "date"].nunique())
m3.metric("Celdas con datos suficientes", len(ranking))

# Mostrar fuente y porcentaje de datos válidos
grilla = Grilla(
    res_deg=c.GRID_RES_DEG,
    lat_min=c.AOI_MIN_LAT,
    lat_max=c.AOI_MAX_LAT,
    lon_min=c.AOI_MIN_LON,
    lon_max=c.AOI_MAX_LON,
)
total_celdas = grilla.n_filas * grilla.n_columnas
n_fechas_efectivas = daily["date"].nunique()
pct_validos = (100.0 * len(daily) / (total_celdas * n_fechas_efectivas)) if n_fechas_efectivas and total_celdas else 0.0
st.info(
    f"**Fuente de datos:** Google Earth Engine ({c.DATA_SOURCE}) · "
    f"**Porcentaje de datos válidos globales** (entre {desde} y {hasta}): {pct_validos:.2f}%"
)

ranking.insert(0, "puesto", range(1, len(ranking) + 1))
mapa = folium.Map(
    location=[(c.AOI_MIN_LAT + c.AOI_MAX_LAT) / 2, (c.AOI_MIN_LON + c.AOI_MAX_LON) / 2],
    zoom_start=8,
    tiles=None,
)
folium.TileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attr="Tiles © Esri",
    name="Satélite",
).add_to(mapa)
folium.TileLayer("OpenStreetMap", name="Calles", show=False).add_to(mapa)
escala = cm.LinearColormap(
    ["#2c7bb6", "#ffffbf", "#d7191c"],
    vmin=0,
    vmax=max(float(ranking["score"].max()), 0.01),
    caption="Puntaje de prioridad",
)
mitad = c.GRID_RES_DEG / 2
for f in ranking.iloc[::-1].itertuples():  # las primeras se dibujan encima
    top = f.puesto <= 10
    folium.Rectangle(
        [[f.lat - mitad, f.lon - mitad], [f.lat + mitad, f.lon + mitad]],
        color="#ffffff",
        weight=3 if top else 0,
        stroke=top,
        fill=True,
        fill_color=escala(f.score),
        fill_opacity=0.85 if top else 0.45,
        tooltip=(
            f"Puesto {f.puesto} · celda {f.cell_id}<br>Puntaje {f.score:.3f}<br>"
            f"Intensidad {f.intensity:.3f} · Persistencia {f.persistence:.3f} · "
            f"Cobertura {f.coverage:.3f}<br>Días anómalos {f.n_anomalous} de {f.n_obs}<br>"
            f"Rareza (IA): {getattr(f, 'model_score', 0):.3f} (una celda puede ser rara por variar mucho, sin tener señales altas repetidas)"
            + (f"<br>Pozo más cercano {f.nearest_well_km:.1f} km · en la celda {f.wells_in_cell}"
               if hasattr(f, "nearest_well_km") else "")
        ),
    ).add_to(mapa)
escala.add_to(mapa)
folium.LayerControl().add_to(mapa)
st_folium(mapa, height=620, use_container_width=True, returned_objects=[])
st.caption("Borde blanco: las 10 primeras. Sin color: sin datos suficientes.")

st.subheader("Ranking")
columnas = {
    "puesto": "Puesto", "cell_id": "Celda", "lat": "Latitud", "lon": "Longitud",
    "n_obs": "Observaciones", "n_anomalous": "Días anómalos", "intensity": "Intensidad",
    "persistence": "Persistencia", "coverage": "Cobertura", "score": "Puntaje",
    "model_score": "Rareza (IA)",
}
if "nearest_well_km" in ranking.columns:
    columnas["nearest_well_km"] = "Pozo más cercano (km)"
    columnas["wells_in_cell"] = "Pozos en la celda"
    st.caption("Pozos: Secretaría de Energía, CC BY 4.0. La cercanía no confirma una emisión.")
tabla = ranking[list(columnas)].rename(columns=columnas)
st.dataframe(tabla.round(3), hide_index=True, width="stretch")
st.caption("Rareza (IA): puntaje continuo; mayor valor = más inusual (puede variar mucho, sin tener señales altas repetidas).")
st.download_button("Descargar ranking (CSV)", tabla.to_csv(index=False), "ranking.csv")

st.subheader("Serie temporal")
celda = st.selectbox("Celda (ordenadas por puesto)", ranking["cell_id"])
serie = daily[daily["cell_id"] == celda].sort_values("date")
fig = px.scatter(serie, x="date", y="z", labels={"date": "Fecha"}, template="plotly_dark")
fig.add_hline(y=c.Z_THRESHOLD, line_dash="dash", annotation_text="Umbral")
fig.update_xaxes(range=[desde - timedelta(days=1), hasta + timedelta(days=1)])
st.plotly_chart(fig, width="stretch")


