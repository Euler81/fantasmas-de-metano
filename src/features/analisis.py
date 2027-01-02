"""Anomalías diarias y persistencia por celda (ver ARCHITECTURE.md, Cálculos).

Una anomalía candidata no es una fuga confirmada.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def calcular_anomalias_diarias(
    df: pd.DataFrame, total_celdas: int, min_cells_day: int
) -> pd.DataFrame:
    """Agrega anomaly_ppb, z y valid_fraction, sin perder columnas."""
    res = df.copy()
    res["xch4_ppb"] = res["xch4_ppb"].astype(float)
    por_dia = res.groupby("date")["xch4_ppb"]
    res["anomaly_ppb"] = res["xch4_ppb"] - por_dia.transform("median")
    mad = res["anomaly_ppb"].abs().groupby(res["date"]).transform("median")
    n = por_dia.transform("count")
    valido = (n >= min_cells_day) & (mad > 0)
    res["z"] = np.where(valido, res["anomaly_ppb"] / (1.4826 * mad.where(mad > 0)), np.nan)
    res["valid_fraction"] = n / total_celdas
    return res


def calcular_persistencia(daily: pd.DataFrame, z_threshold: float, min_obs: int) -> pd.DataFrame:
    """Resume por celda. persistence es NaN si n_obs < min_obs."""
    d = daily.assign(anomalo=daily["z"] > z_threshold)
    agg = {"n_obs": ("z", "count"), "n_anomalous": ("anomalo", "sum")}
    agg.update({c: (c, "first") for c in ("lat", "lon") if c in d.columns})
    agg.update({"std_z": ("z", "std")})
    zonas = d.groupby("cell_id").agg(**agg).reset_index()
    zonas["datos_suficientes"] = zonas["n_obs"] >= min_obs
    zonas["persistence"] = (zonas["n_anomalous"] / zonas["n_obs"]).where(
        zonas["datos_suficientes"]
    )
    return zonas
