"""Pruebas con pozos sintéticos."""
from datetime import date

import pandas as pd
import pytest

from src.features.infra import cercania_pozos
from src.features.ranking import calcular_ranking


def test_distancia_conteo_y_proximidad():
    celdas = pd.DataFrame({"lon": [-68.0, -69.0], "lat": [-38.0, -38.0]})
    pozos = pd.DataFrame({"lon": [-68.0, -68.0], "lat": [-38.0, -38.045]})
    r = cercania_pozos(celdas, pozos, res_deg=0.1, ref_km=10)
    assert r.loc[0, "nearest_well_km"] == pytest.approx(0)
    assert r.loc[0, "wells_in_cell"] == 2
    assert r.loc[0, "infra_proximity"] == pytest.approx(1)
    assert r.loc[1, "nearest_well_km"] > 80
    assert r.loc[1, "infra_proximity"] == 0


def test_score_con_y_sin_pozos():
    daily = pd.DataFrame(
        {"cell_id": 1, "date": [date(2026, 1, d) for d in (1, 2)], "z": [0.0, 0.0]}
    )
    zonas = pd.DataFrame(
        [{"cell_id": 1, "n_obs": 2, "lon": -68.0, "lat": -38.0, "std_z": 0.0,
          "datos_suficientes": True, "persistence": 0.0}]
    )
    pozos = pd.DataFrame({"lon": [-68.0], "lat": [-38.0]})
    sin = calcular_ranking(daily, zonas, 2.0)
    con = calcular_ranking(daily, zonas, 2.0, pozos=pozos)
    assert sin.loc[0, "score"] == pytest.approx(0.2 / 0.9)
    assert con.loc[0, "score"] == pytest.approx(0.2 + 0.1)
    assert "nearest_well_km" not in sin.columns
