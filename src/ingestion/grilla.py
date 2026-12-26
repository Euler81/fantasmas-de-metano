"""Construcción de grilla y operaciones puras (sin Earth Engine).

Toda la lógica aquí es determinista y no requiere credenciales ni llamadas a
Earth Engine, para que las pruebas puedan correr sin él.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Grilla:
    """Grilla regular en grados (EPSG:4326) sobre el área de interés."""

    res_deg: float
    lat_min: float
    lat_max: float
    lon_min: float
    lon_max: float

    @property
    def n_filas(self) -> int:
        return round((self.lat_max - self.lat_min) / self.res_deg)

    @property
    def n_columnas(self) -> int:
        return round((self.lon_max - self.lon_min) / self.res_deg)

    def lat_centro(self, fila: int) -> float:
        """Latitud del centro de la fila (desde el norte hacia el sur)."""
        return self.lat_max - (fila + 0.5) * self.res_deg

    def lon_centro(self, col: int) -> float:
        """Longitud del centro de la columna (desde el oeste hacia el este)."""
        return self.lon_min + (col + 0.5) * self.res_deg

    def celda_id(self, fila: int, col: int) -> int:
        """cell_id estable = fila * n_columnas + columna."""
        return fila * self.n_columnas + col

    def contiene(self, lat: float, lon: float) -> bool:
        return (
            self.lat_min <= lat <= self.lat_max
            and self.lon_min <= lon <= self.lon_max
        )


def promediar_puntos_por_celda(
    puntos: list[tuple[float, float, float]],
    grilla: Grilla,
) -> np.ndarray:
    """Función pura que promedia todos los puntos (lat, lon, valor) que caen en la misma celda de la grilla.

    Devuelve una matriz 2D con los promedios y NaN donde no hay observaciones.
    """
    acumulador: dict[tuple[int, int], list[float]] = {}
    for lat, lon, val in puntos:
        if not grilla.contiene(lat, lon):
            continue
        fila = int((grilla.lat_max - lat) / grilla.res_deg)
        col = int((lon - grilla.lon_min) / grilla.res_deg)
        if 0 <= fila < grilla.n_filas and 0 <= col < grilla.n_columnas:
            acumulador.setdefault((fila, col), []).append(float(val))

    matriz = np.full((grilla.n_filas, grilla.n_columnas), np.nan, dtype=float)
    for (fila, col), valores in acumulador.items():
        if valores:
            matriz[fila, col] = float(np.mean(valores))
    return matriz
def armar_dataframe_grilla(
    datos_por_fecha: dict[date, np.ndarray],
    grilla: Grilla,
    banda_nombre: str = "xch4_ppb",
) -> pd.DataFrame:
    """Convierte {fecha: matriz 2D} a DataFrame largo (una fila por celda-fecha).

    Las celdas con NaN se omiten (no se rellenan con cero). cell_id es
    estable: fila * n_columnas + columna.
    """
    fechas = sorted(datos_por_fecha.keys())
    n_filas = grilla.n_filas
    n_cols = grilla.n_columnas

    filas = np.arange(n_filas).repeat(n_cols)
    cols = np.tile(np.arange(n_cols), n_filas)
    lats = np.array([grilla.lat_centro(int(f)) for f in filas])
    lons = np.array([grilla.lon_centro(int(c)) for c in cols])
    cell_ids = filas * n_cols + cols

    registros: list[dict] = []
    for fecha in fechas:
        vals = np.asarray(datos_por_fecha[fecha], dtype=float).ravel()
        validos = ~np.isnan(vals)
        for i in np.flatnonzero(validos):
            registros.append(
                {
                    "date": fecha.isoformat(),
                    "lat": round(float(lats[i]), 6),
                    "lon": round(float(lons[i]), 6),
                    "cell_id": int(cell_ids[i]),
                    banda_nombre: float(vals[i]),
                }
            )

    return pd.DataFrame(registros)

