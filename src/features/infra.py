"""Cercanía de cada celda a pozos (Secretaría de Energía, CC BY 4.0).

Estar cerca de un pozo no confirma una emisión.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

RADIO_TIERRA_KM = 6371.0


def cercania_pozos(
    celdas: pd.DataFrame, pozos: pd.DataFrame, res_deg: float, ref_km: float
) -> pd.DataFrame:
    """nearest_well_km, wells_in_cell e infra_proximity (0 a 1) por celda."""
    plon = pozos["lon"].to_numpy(float)
    plat = pozos["lat"].to_numpy(float)
    rlon, rlat = np.radians(plon), np.radians(plat)
    mitad = res_deg / 2
    filas = []
    for lon, lat in zip(celdas["lon"], celdas["lat"]):
        lo, la = np.radians(lon), np.radians(lat)
        h = (
            np.sin((rlat - la) / 2) ** 2
            + np.cos(la) * np.cos(rlat) * np.sin((rlon - lo) / 2) ** 2
        )
        km = 2 * RADIO_TIERRA_KM * np.arcsin(np.sqrt(h)).min()
        dentro = (np.abs(plon - lon) <= mitad) & (np.abs(plat - lat) <= mitad)
        filas.append((km, int(dentro.sum()), max(0.0, 1 - km / ref_km)))
    return pd.DataFrame(
        filas,
        columns=["nearest_well_km", "wells_in_cell", "infra_proximity"],
        index=celdas.index,
    )
