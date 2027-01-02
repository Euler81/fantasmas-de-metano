import pandas as pd
import pytest

from src.features.ranking import calcular_ranking


def test_ranking_logic():
    # Setup datos: 10 días, 2 celdas. Celda 1 con anomalías, Celda 2 sin.
    # Fechas: 2026-01-01 a 2026-01-10
    dates = pd.date_range("2026-01-01", periods=10)
    daily = pd.DataFrame({
        "cell_id": [1] * 10,
        "date": dates,
        "z": [5.0] * 10  # Todas anómalas
    })
    
    zonas = pd.DataFrame({
        "cell_id": [1, 2],
        "n_obs": [10, 5],
        "persistence": [1.0, 0.0],
        "std_z": [1.0, 0.1],
        "datos_suficientes": [True, True]
    })
    
    z_threshold = 2.0
    res = calcular_ranking(daily, zonas, z_threshold)
    
    assert len(res) == 2
    # Celda 1 score: (0.35*1 + 0.35*1 + 0.20*(10/10)) / 0.90 = 1.0
    assert res.iloc[0]["score"] == pytest.approx(1.0)
    assert res.iloc[0]["cell_id"] == 1
    
    # Celda 2 score: (0.35*0 + 0.35*0 + 0.20*(5/10)) / 0.90 = 0.111...
    assert res.iloc[1]["score"] == pytest.approx(0.11111111)

def test_ranking_excluye_insuficientes():
    zonas = pd.DataFrame({
        "cell_id": [1, 2],
        "n_obs": [10, 5],
        "persistence": [1.0, 0.0],
        "std_z": [1.0, 0.1],
        "datos_suficientes": [True, False]
    })
    daily = pd.DataFrame({"cell_id": [1]*10, "date": pd.date_range("2026-01-01", periods=10), "z": [0]*10})
    res = calcular_ranking(daily, zonas, 2.0)
    assert len(res) == 1
    assert res.iloc[0]["cell_id"] == 1
def test_ranking_min_days():
    dates = pd.date_range("2026-01-01", periods=10)
    # Celda 1: 3 días anómalos (pasa)
    # Celda 2: 2 días anómalos (no pasa)
    daily = pd.DataFrame({
        "cell_id": [1]*3 + [2]*2,
        "date": list(dates[:3]) + list(dates[:2]),
        "z": [5.0]*5
    })
    zonas = pd.DataFrame({
        "cell_id": [1, 2],
        "n_obs": [10, 10],
        "persistence": [0.3, 0.2],
        "std_z": [0.5, 0.1],
        "datos_suficientes": [True, True]
    })
    res = calcular_ranking(daily, zonas, 2.0)
    
    assert res.loc[res["cell_id"]==1, "intensity"].iloc[0] == 1.0
    assert res.loc[res["cell_id"]==2, "intensity"].iloc[0] == 0.0

