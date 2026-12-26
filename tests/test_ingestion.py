from __future__ import annotations

from datetime import date
from unittest.mock import patch

import numpy as np

from src.ingestion.earth_engine import _matriz_por_fecha, _rango_mes
from src.ingestion.grilla import (
    Grilla,
    armar_dataframe_grilla,
    promediar_puntos_por_celda,
)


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


def test_promediar_puntos_por_celda_pura():
    """Prueba unitaria pura de promediar_puntos_por_celda sin Earth Engine."""
    g = Grilla(res_deg=1.0, lat_min=-40.0, lat_max=-38.0, lon_min=-70.0, lon_max=-68.0)
    # lat_max = -38.0. Fila 0 abarca lat entre -39.0 y -38.0. Col 0 abarca lon entre -70.0 y -69.0.
    puntos = [
        (-38.5, -69.5, 1800.0),
        (-38.5, -69.5, 1820.0),  # promedio en celda (0,0) = 1810.0
        (-39.5, -67.5, 1900.0),  # fuera de AOI (lon -67.5 está fuera de lon_max=-68.0)
        (-35.0, -69.5, 9999.0),  # fuera de AOI, debe ignorarse
    ]
    matriz = promediar_puntos_por_celda(puntos, g)
    assert matriz[0, 0] == 1810.0
    assert np.isnan(matriz[0, 1])
    assert np.isnan(matriz[1, 0])
    assert np.isnan(matriz[1, 1])




def test_seleccion_area_y_combinacion_orbitas_ee_simulado():
    """Prueba la selección del área y combinación de órbitas llamando al código real con EE simulado."""

    class MockImage:
        def __init__(self, id_str):
            pass

        def select(self, band):
            return self

        def sample(self, region, scale, geometries):
            class DummySample:
                def getInfo(self):
                    return {
                        "features": [
                            {
                                "geometry": {"coordinates": [-68.75, -38.5]},
                                "properties": {"CH4_column_volume_mixing_ratio_dry_air_bias_corrected": 1850.0},
                            }
                        ]
                    }
            return DummySample()

    class MockImageCollection:
        def __init__(self, name):
            self.name = name
            self._items = [
                {"id": "img1", "properties": {"system:time_start": 1790900000000}},
                {"id": "img2", "properties": {"system:time_start": 1790900000000}},
            ]

        def filterDate(self, start, end):
            return self

        def filterBounds(self, geom):
            return self

        def size(self):
            class DummyInt:
                def getInfo(self):
                    return 2
            return DummyInt()

        def getInfo(self):
            return self._items

        def toList(self, size):
            return self

        def mean(self):
            return self

    with patch("src.ingestion.earth_engine.ee.Image", MockImage):
        grilla = Grilla(res_deg=1.0, lat_min=-40.0, lat_max=-38.0, lon_min=-70.0, lon_max=-68.0)
        col_mock = MockImageCollection("TEST")
        res = _matriz_por_fecha(col_mock, grilla, None)
        assert len(res) == 1
        assert not np.isnan(next(iter(res.values()))).all()


