"""Puntaje de prioridad por celda. Ordena candidatas; no confirma fugas."""
from __future__ import annotations

import pandas as pd

from src.config import GRID_RES_DEG, INFRA_REF_KM, MIN_ANOMALOUS_DAYS
from src.features.infra import cercania_pozos
from src.models.ia import entrenar_modelo_ia


def calcular_ranking(
    daily: pd.DataFrame,
    zonas: pd.DataFrame,
    z_threshold: float,
    pozos: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Devuelve las celdas con datos suficientes, ordenadas por score."""
    fechas = pd.to_datetime(daily["date"])
    dias_periodo = (fechas.max() - fechas.min()).days + 1
    
    # Calcular conteo de días anómalos por celda
    anomalous_counts = daily.loc[daily["z"] > z_threshold].groupby("cell_id").size()
    
    # Intensidad: mediana de z, 0 si no cumple MIN_ANOMALOUS_DAYS
    mediana = daily.loc[daily["z"] > z_threshold].groupby("cell_id")["z"].median()
    valid_intensity = mediana[anomalous_counts >= MIN_ANOMALOUS_DAYS]
    
    res = zonas.loc[zonas["datos_suficientes"]].copy()
    res["intensity"] = res["cell_id"].map(valid_intensity).fillna(0.0).clip(0, 5) / 5
    res["coverage"] = res["n_obs"] / dias_periodo
    
    base = 0.35 * res["intensity"] + 0.35 * res["persistence"] + 0.20 * res["coverage"]
    if pozos is not None and not pozos.empty and {"lat", "lon"} <= set(res.columns):
        res = res.join(cercania_pozos(res, pozos, GRID_RES_DEG, INFRA_REF_KM))
        res["score"] = base + 0.10 * res["infra_proximity"]
    else:
        # Sin pozos: se omite su peso (0.10) y se divide por 0.90
        res["score"] = base / 0.90
    res["model_score"] = entrenar_modelo_ia(res)
    return res.sort_values(["score", "cell_id"], ascending=[False, True], ignore_index=True)
