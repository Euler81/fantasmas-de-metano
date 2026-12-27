from __future__ import annotations

from datetime import date
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np

from src.ingestion.earth_engine import _matriz_por_fecha, _rango_mes, descargar_rango
from src.ingestion.grilla import (
    Grilla,
    armar_dataframe_grilla,
    promediar_puntos_por_celda,
)


def test_rango_mes_excluye_fin():
    p, s = _rango_mes(2025, 11)
    assert p == date(2025, 11, 1)
    assert s == date(2025, 12, 1)


def test_grilla_y_nan_sin_observacion():
    g = Grilla(res_deg=1.0, lat_min=-40.0, lat_max=-38.0, lon_min=-70.0, lon_max=-68.0)
    matriz = np.array([[np.nan, 1800.0], [np.nan, np.nan]], dtype=float)
    datos = {date(2025, 11, 1): matriz}
    df = armar_dataframe_grilla(datos, g, banda_nombre="xch4_ppb")
    assert len(df) == 1
    assert float(df.iloc[0]["xch4_ppb"]) == 1800.0


def test_promediar_puntos_por_celda_pura():
    g = Grilla(res_deg=1.0, lat_min=-40.0, lat_max=-38.0, lon_min=-70.0, lon_max=-68.0)
    puntos = [
        (-38.5, -69.5, 1800.0),
        (-38.5, -69.5, 1820.0),
    ]
    matriz = promediar_puntos_por_celda(puntos, g)
    assert matriz[0, 0] == 1810.0


def test_combinacion_orbitas_ee_simulado_media():
    class MockImage:
        def __init__(self, val=1850.0):
            self.val = val

        def select(self, band): return self

        def sample(self, region, scale, geometries):
            val = self.val
            class DummySample:
                def getInfo(self):
                    return {
                        "features": [
                            {
                                "geometry": {"coordinates": [-69.5, -38.5]},
                                "properties": {"CH4_column_volume_mixing_ratio_dry_air_bias_corrected": val},
                            }
                        ]
                    }
            return DummySample()

    # Necesitamos un objeto que se comporte como ImageCollection para ee.ImageCollection(imgs)
    # pero que al llamar a mean() devuelva un MockImage.
    class MockCollection:
        def __init__(self, items):
            self.items = items
            # Simular comportamiento de ee.ImageCollection
            self.size = MagicMock(return_value=MagicMock(return_value=len(items)))
            self.toList = MagicMock(return_value=self)
            self.getInfo = MagicMock(return_value=items)

        def mean(self):
            vals = [i["properties"]["val"] for i in self.items]
            return MockImage(float(np.mean(vals)))

    img1 = {"id": "img1", "properties": {"system:time_start": 1790900000000, "val": 1800.0}}
    img2 = {"id": "img2", "properties": {"system:time_start": 1790900000000, "val": 1900.0}}
    
    col_mock = MockCollection([img1, img2])

    with patch("src.ingestion.earth_engine.ee.Image", lambda id: MockImage(1800.0 if "img1" in id else 1900.0)), \
         patch("src.ingestion.earth_engine.ee.ImageCollection", return_value=col_mock):
        grilla = Grilla(res_deg=1.0, lat_min=-40.0, lat_max=-38.0, lon_min=-70.0, lon_max=-68.0)
        
        res = _matriz_por_fecha(col_mock, grilla, None)
        matriz_dia = next(iter(res.values()))
        
        assert matriz_dia[0, 0] == 1850.0

def test_descargar_rango_temporal(tmp_path):
    class MockImage:
        def __init__(self, *args, **kwargs): pass
        def select(self, band): return self
        def sample(self, *args, **kwargs):
            class DummySample:
                def getInfo(self):
                    return {"features": [{"geometry": {"coordinates": [-69.5, -38.5]}, "properties": {"CH4_column_volume_mixing_ratio_dry_air_bias_corrected": 1825.0}}]}
            return DummySample()

    class MockCol:
        def __init__(self, *args, **kwargs): pass
        def filterDate(self, *args, **kwargs): return self
        def filterBounds(self, *args, **kwargs): return self
        def toList(self, size): return self
        def size(self):
            class D:
                def getInfo(self): return 1
            return D()
        def getInfo(self): return [{"id": "img1", "properties": {"system:time_start": 1790900000000}}]
        def mean(self): return MockImage()
    
    with patch("src.ingestion.earth_engine.ee.Image", MockImage), \
         patch("src.ingestion.earth_engine.ee.Geometry.Rectangle", return_value=None), \
         patch("src.ingestion.earth_engine._inicializar_ee", return_value=None), \
         patch("src.ingestion.earth_engine.ee.ImageCollection", MockCol):
        rep = descargar_rango(date(2026, 9, 1), date(2026, 9, 2), out_dir=tmp_path)
        assert rep["n_fechas"] == 1
        assert Path(rep["archivo"]).exists()
