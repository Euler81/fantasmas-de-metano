"""Puntaje de prioridad por celda. Ordena candidatas; no confirma fugas."""
from __future__ import annotations

import pandas as pd


def calcular_ranking(daily: pd.DataFrame, zonas: pd.DataFrame, z_threshold: float) -> pd.DataFrame:
    """Devuelve las celdas con datos suficientes, ordenadas por score."""
    fechas = pd.to_datetime(daily["date"])
    dias_periodo = (fechas.max() - fechas.min()).days + 1
    mediana = daily.loc[daily["z"] > z_threshold].groupby("cell_id")["z"].median()
    res = zonas.loc[zonas["datos_suficientes"]].copy()
    # Sin días anómalos la intensidad es 0
    res["intensity"] = res["cell_id"].map(mediana).fillna(0.0).clip(0, 5) / 5
    res["coverage"] = res["n_obs"] / dias_periodo
    # Sin infraestructura: se omite su peso (0.10) y se divide por 0.90
    res["score"] = (
        0.35 * res["intensity"] + 0.35 * res["persistence"] + 0.20 * res["coverage"]
    ) / 0.90
    return res.sort_values(["score", "cell_id"], ascending=[False, True], ignore_index=True)
