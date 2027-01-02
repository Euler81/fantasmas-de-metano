"""Configuración del proyecto: lee variables de entorno desde .env.

Cada resultado guarda fuente, fecha, banda, filtros y versión de parámetros.
Los valores por defecto coinciden con los de .env.example y solo se aplican
cuando la variable de entorno no está definida. Un valor presente pero
inválido lanza un error claro que indica la variable y el valor recibido.
"""
from __future__ import annotations

import os
from datetime import datetime

from dotenv import load_dotenv

load_dotenv()


class ConfigError(ValueError):
    """Error de configuración: variable de entorno inválida o inconsistencia."""


def _get_str(key: str, default: str | None = None) -> str | None:
    """Devuelve el valor de la variable o default si no está definida."""
    return os.getenv(key, default)


MIN_ANOMALOUS_DAYS = 3
# Supuesto sin validar: distancia a la que la cercanía a un pozo deja de sumar
INFRA_REF_KM = 10.0


def _get_float(key: str, default: float) -> float:
    """Devuelve float o default si falta la variable; error si está mal formada."""
    raw = os.getenv(key)
    if raw is None:
        return default
    try:
        return float(raw)
    except (TypeError, ValueError):
        raise ConfigError(
            f"Variable de entorno inválida {key}={raw!r}: se esperaba un número."
        ) from None


def _get_int(key: str, default: int) -> int:
    """Devuelve int o default si falta la variable; error si está mal formada."""
    raw = os.getenv(key)
    if raw is None:
        return default
    try:
        return int(raw)
    except (TypeError, ValueError):
        raise ConfigError(
            f"Variable de entorno inválida {key}={raw!r}: se esperaba un entero."
        ) from None


# Fuente de datos: "sample" (modo muestra sin credenciales) o "remote"
DATA_SOURCE = _get_str("DATA_SOURCE", "sample")
if DATA_SOURCE not in ("sample", "remote"):
    raise ConfigError(
        f"Variable de entorno inválida DATA_SOURCE={DATA_SOURCE!r}: "
        "se esperaba 'sample' o 'remote'."
    )

# Proyecto de Google Earth Engine (opcional, solo modo remoto)
EE_PROJECT = _get_str("EE_PROJECT", "")

# Área de interés (supuesta: cuenca Neuquina) [A CONFIRMAR]
AOI_MIN_LON = _get_float("AOI_MIN_LON", -70.5)
AOI_MAX_LON = _get_float("AOI_MAX_LON", -67.0)
AOI_MIN_LAT = _get_float("AOI_MIN_LAT", -40.0)
AOI_MAX_LAT = _get_float("AOI_MAX_LAT", -37.0)

if AOI_MIN_LON >= AOI_MAX_LON:
    raise ConfigError(
        f"AOI_MIN_LON={AOI_MIN_LON} debe ser menor que AOI_MAX_LON={AOI_MAX_LON}."
    )
if AOI_MIN_LAT >= AOI_MAX_LAT:
    raise ConfigError(
        f"AOI_MIN_LAT={AOI_MIN_LAT} debe ser menor que AOI_MAX_LAT={AOI_MAX_LAT}."
    )

# Período de análisis
DATE_START = _get_str("DATE_START", "2025-12-01")
DATE_END = _get_str("DATE_END", "2026-12-01")

try:
    DATE_START_PARSED = datetime.strptime(DATE_START, "%Y-%m-%d").date()
except (TypeError, ValueError):
    raise ConfigError(
        f"Variable de entorno inválida DATE_START={DATE_START!r}: se esperaba una fecha AAAA-MM-DD."
    ) from None
try:
    DATE_END_PARSED = datetime.strptime(DATE_END, "%Y-%m-%d").date()
except (TypeError, ValueError):
    raise ConfigError(
        f"Variable de entorno inválida DATE_END={DATE_END!r}: se esperaba una fecha AAAA-MM-DD."
    ) from None

if DATE_START_PARSED >= DATE_END_PARSED:
    raise ConfigError(
        f"DATE_START={DATE_START} debe ser anterior a DATE_END={DATE_END}."
    )

# Grilla: resolución en grados (configurable). cell_id estable = fila * n_columnas + columna.
GRID_RES_DEG = _get_float("GRID_RES_DEG", 0.1)
if GRID_RES_DEG <= 0:
    raise ConfigError(f"GRID_RES_DEG={GRID_RES_DEG} debe ser positivo.")

# Umbrales de anomalía y ranking
Z_THRESHOLD = _get_float("Z_THRESHOLD", 2.0)
# Supuesto: mínimo de celdas en un día para calcular z
MIN_CELLS_DAY = _get_int("MIN_CELLS_DAY", 30)
if MIN_CELLS_DAY <= 0:
    raise ConfigError(f"MIN_CELLS_DAY={MIN_CELLS_DAY} debe ser positivo.")

MIN_OBS = _get_int("MIN_OBS", 20)
if MIN_OBS <= 0:
    raise ConfigError(f"MIN_OBS={MIN_OBS} debe ser positivo.")

# Semilla para el modelo de IA
ISOLATION_FOREST_SEED = _get_int("ISOLATION_FOREST_SEED", 42)

