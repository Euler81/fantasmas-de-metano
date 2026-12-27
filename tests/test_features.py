"""Pruebas con datos sintéticos, usados solo para verificar los cálculos."""
from datetime import date

import pandas as pd

from src.features.analisis import calcular_anomalias_diarias, calcular_persistencia


def _dia(valores):
    return pd.DataFrame(
        {"date": date(2026, 1, 1), "cell_id": range(len(valores)), "xch4_ppb": valores}
    )


def test_pico_sintetico_y_columnas():
    res = calcular_anomalias_diarias(_dia([1800, 1810] * 20 + [2000]), 100, 30)
    assert res["z"].iloc[-1] > 2
    assert {"date", "cell_id", "xch4_ppb", "valid_fraction"} <= set(res.columns)
    assert res["valid_fraction"].iloc[0] == 0.41


def test_mad_cero_y_pocas_celdas_dan_nan():
    assert calcular_anomalias_diarias(_dia([1800] * 39 + [2000]), 100, 30)["z"].isna().all()
    assert calcular_anomalias_diarias(_dia([1800, 1810, 2000]), 100, 30)["z"].isna().all()


def test_persistencia_con_huecos_y_min_obs():
    daily = pd.DataFrame(
        {"cell_id": [1, 1, 1, 2], "z": [3.0, 0.0, float("nan"), 3.0]}
    )
    zonas = calcular_persistencia(daily, z_threshold=2.0, min_obs=2).set_index("cell_id")
    assert zonas.loc[1, "n_obs"] == 2
    assert zonas.loc[1, "persistence"] == 0.5
    assert not zonas.loc[2, "datos_suficientes"]
    assert pd.isna(zonas.loc[2, "persistence"])
