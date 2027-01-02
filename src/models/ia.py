"""Detección de anomalías no supervisada (IA)."""
from __future__ import annotations

import pandas as pd
from sklearn.ensemble import IsolationForest

from src.config import ISOLATION_FOREST_SEED


def entrenar_modelo_ia(zonas: pd.DataFrame) -> pd.Series:
    """Rareza continua (mayor = más inusual). No indica una fuga."""
    scores = pd.Series(float("nan"), index=zonas.index)
    validas = zonas["datos_suficientes"]
    if not validas.any():
        return scores
    
    # Si falta std_z, lanzamos error explícito.
    if "std_z" not in zonas.columns:
        raise KeyError("La columna 'std_z' es obligatoria para el modelo IA.")

    X = zonas.loc[validas, ["intensity", "persistence", "std_z"]].fillna(0)
    model = IsolationForest(n_estimators=200, random_state=ISOLATION_FOREST_SEED)
    model.fit(X)
    scores.loc[validas] = -model.score_samples(X)
    return scores

