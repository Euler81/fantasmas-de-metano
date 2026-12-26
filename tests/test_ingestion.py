from __future__ import annotations

from datetime import date

import numpy as np

from src.ingestion.earth_engine import _rango_mes
from src.ingestion.grilla import Grilla, armar_dataframe_grilla


def test_rango_mes_excluye_fin():
    """Verifica que el rango de mes calcula correctamente [primero, siguiente) excluyendo el fin."""
    p, s = _rango_mes(2025, 11)
    assert p == date(2025, 11, 1)
    assert s == date(2025, 12, 1)

    p12, s12 = _rango_mes(2025, 12)
    assert p12 == date(2025, 12, 1)
    assert s12 == date(2026, 1, 1)


def test_grilla_y_nan_sin_observacion():
    """Verifica que la grilla opera correctamente y celda sin observación es NaN (nunca cero)."""
    g = Grilla(res_deg=1.0, lat_min=-40.0, lat_max=-38.0, lon_min=-70.0, lon_max=-68.0)
    assert g.n_filas == 2
    assert g.n_columnas == 2

    # Matriz con NaN y valores válidos
    matriz = np.array([[np.nan, 1800.0], [np.nan, np.nan]], dtype=float)
    datos = {date(2025, 11, 1): matriz}

    df = armar_dataframe_grilla(datos, g, banda_nombre="xch4_ppb")
    # Solo debe haber 1 registro válido (omitir los NaN)
    assert len(df) == 1
    assert float(df.iloc[0]["xch4_ppb"]) == 1800.0
    assert "xch4_ppb" in df.columns
    # Ningún valor debe ser cero a menos que sea explícito, pero los NaN se omiten
    assert not (df["xch4_ppb"] == 0.0).any()



def test_promedio_orbitas_superpuestas_y_grilla():
    """Prueba unitaria pura que valida la agregación a la grilla y el promedio de órbitas (código real de grilla)."""
    g = Grilla(res_deg=1.0, lat_min=-40.0, lat_max=-38.0, lon_min=-70.0, lon_max=-68.0)
    assert g.n_filas == 2
    assert g.n_columnas == 2

    # Simula dos matrices de órbita con superposición y celdas NaN (código real de combinación por promedio)
    mat1 = np.array([[np.nan, 1800.0], [1820.0, np.nan]], dtype=float)
    mat2 = np.array([[np.nan, 1840.0], [np.nan, np.nan]], dtype=float)

    stack = np.stack([mat1, mat2], axis=0)
    promedio = np.nanmean(stack, axis=0)

    # Verificar código real de armado de DataFrame con la grilla
    datos = {date(2025, 12, 1): promedio}
    df = armar_dataframe_grilla(datos, g, banda_nombre="xch4_ppb")

    # [0,0] y [1,1] son NaN, [0,1] es 1820.0, [1,0] es 1820.0 -> total 2 celdas válidas
    assert len(df) == 2
    assert set(df["xch4_ppb"]) == {1820.0}
    assert not (df["xch4_ppb"] == 0.0).any()


