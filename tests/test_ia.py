"""Pruebas para el modelo de Isolation Forest."""
from __future__ import annotations

import pandas as pd

from src.models.ia import entrenar_modelo_ia


def test_entrenar_modelo_ia():
    zonas = pd.DataFrame({
        "cell_id": [1, 2, 3],
        "datos_suficientes": [True, True, False],
        "intensity": [0.5, 0.1, 0.0],
        "persistence": [0.8, 0.1, 0.0],
        "std_z": [1.2, 0.3, 0.0],
    })
    scores = entrenar_modelo_ia(zonas)
    assert len(scores) == 3
    # Verificamos que el NaN se mantenga donde no hay datos suficientes
    assert pd.isna(scores.iloc[2])
    # Verificamos que hay valores (scores) donde sí hay datos
    assert not pd.isna(scores.iloc[0])
    assert not pd.isna(scores.iloc[1])

def test_modelo_ia_atypical_highest():
    zonas = pd.DataFrame({
        "cell_id": [1, 2],
        "datos_suficientes": [True, True],
        "intensity": [0.1, 0.9],
        "persistence": [0.1, 0.9],
        "std_z": [0.1, 5.0],
    })
    scores = entrenar_modelo_ia(zonas)
    # El valor atípico (fila 1, con std_z=5.0) debería tener un puntaje mayor
    # Con solo 2 muestras, IsolationForest puede ser inestable. Ampliamos.
    zonas = pd.DataFrame({
        "cell_id": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
        "datos_suficientes": [True]*10,
        "intensity": [0.1]*9 + [0.9],
        "persistence": [0.1]*9 + [0.9],
        "std_z": [0.1]*9 + [5.0],
    })
    scores = entrenar_modelo_ia(zonas)
    assert scores.iloc[9] > scores.iloc[0]
    # No son binarios
    assert scores.iloc[0] != 0.0 and scores.iloc[0] != 1.0
