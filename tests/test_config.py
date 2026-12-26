"""Pruebas para src/config.py.

Usa variables de entorno sintéticas (rotuladas), nunca datos reales.
"""
from __future__ import annotations

import importlib

import pytest

from src import config

_CLaves = (
    "DATA_SOURCE",
    "EE_PROJECT",
    "AOI_MIN_LON",
    "AOI_MAX_LON",
    "AOI_MIN_LAT",
    "AOI_MAX_LAT",
    "DATE_START",
    "DATE_END",
    "GRID_RES_DEG",
    "Z_THRESHOLD",
    "MIN_OBS",
)


def _limpiar_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Elimina todas las variables de configuración del entorno."""
    for key in _CLaves:
        monkeypatch.delenv(key, raising=False)


def _validos_base(monkeypatch: pytest.MonkeyPatch) -> None:
    """Establece valores válidos mínimos para pasar todas las validaciones previas."""
    monkeypatch.setenv("DATA_SOURCE", "sample")
    monkeypatch.setenv("AOI_MIN_LON", "-70.5")
    monkeypatch.setenv("AOI_MAX_LON", "-67.0")
    monkeypatch.setenv("AOI_MIN_LAT", "-40.0")
    monkeypatch.setenv("AOI_MAX_LAT", "-37.0")
    monkeypatch.setenv("DATE_START", "2025-11-01")
    monkeypatch.setenv("DATE_END", "2026-11-01")
    monkeypatch.setenv("GRID_RES_DEG", "0.1")
    monkeypatch.setenv("Z_THRESHOLD", "2.0")
    monkeypatch.setenv("MIN_OBS", "20")


def _reload() -> None:
    importlib.reload(config)


def test_valores_por_defecto(monkeypatch: pytest.MonkeyPatch) -> None:
    """Si no hay variables de entorno, se usan los valores por defecto."""
    _limpiar_env(monkeypatch)
    # Forzar EE_PROJECT vacío para que load_dotenv() (override=False) no lo
    # recargue desde un .env local que pudiera tenerlo definido.
    monkeypatch.setenv("EE_PROJECT", "")
    _reload()

    assert config.DATA_SOURCE == "sample"
    assert config.EE_PROJECT == ""
    assert config.AOI_MIN_LON == -70.5
    assert config.AOI_MAX_LON == -67.0
    assert config.AOI_MIN_LAT == -40.0
    assert config.AOI_MAX_LAT == -37.0
    assert config.DATE_START == "2025-11-01"
    assert config.DATE_END == "2026-11-01"
    assert config.GRID_RES_DEG == 0.1
    assert config.Z_THRESHOLD == 2.0
    assert config.MIN_OBS == 20


def test_lectura_desde_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    """Lee correctamente las variables definidas en el entorno."""
    _limpiar_env(monkeypatch)
    env = {
        "DATA_SOURCE": "remote",
        "EE_PROJECT": "mi-proyecto-ee",
        "AOI_MIN_LON": "-71.0",
        "AOI_MAX_LON": "-66.0",
        "AOI_MIN_LAT": "-41.0",
        "AOI_MAX_LAT": "-36.0",
        "DATE_START": "2025-01-01",
        "DATE_END": "2025-12-31",
        "GRID_RES_DEG": "0.05",
        "Z_THRESHOLD": "3.5",
        "MIN_OBS": "50",
    }
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    _reload()

    assert config.DATA_SOURCE == "remote"
    assert config.EE_PROJECT == "mi-proyecto-ee"
    assert config.AOI_MIN_LON == -71.0
    assert config.AOI_MAX_LON == -66.0
    assert config.AOI_MIN_LAT == -41.0
    assert config.AOI_MAX_LAT == -36.0
    assert config.DATE_START == "2025-01-01"
    assert config.DATE_END == "2025-12-31"
    assert config.GRID_RES_DEG == 0.05
    assert config.Z_THRESHOLD == 3.5
    assert config.MIN_OBS == 50


def test_valor_invalido_lanza_error_claro(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un valor numérico mal formado lanza ValueError con variable y valor."""
    _limpiar_env(monkeypatch)
    _validos_base(monkeypatch)
    monkeypatch.setenv("Z_THRESHOLD", "no-es-un-numero")
    with pytest.raises(ValueError) as exc:
        _reload()
    assert "Z_THRESHOLD" in str(exc.value)
    assert "no-es-un-numero" in str(exc.value)


def test_data_source_invalido_lanza_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """DATA_SOURCE debe ser 'sample' o 'remote'; otro valor lanza error."""
    _limpiar_env(monkeypatch)
    monkeypatch.setenv("DATA_SOURCE", "otro")
    with pytest.raises(ValueError) as exc:
        _reload()
    assert "DATA_SOURCE" in str(exc.value)
    assert "otro" in str(exc.value)


def test_aomin_lon_menor_que_amax_lon(monkeypatch: pytest.MonkeyPatch) -> None:
    """AOI_MIN_LON debe ser menor que AOI_MAX_LON."""
    _limpiar_env(monkeypatch)
    monkeypatch.setenv("AOI_MIN_LON", "-60.0")
    monkeypatch.setenv("AOI_MAX_LON", "-70.0")
    with pytest.raises(ValueError) as exc:
        _reload()
    assert "AOI_MIN_LON" in str(exc.value)
    assert "AOI_MAX_LON" in str(exc.value)


def test_aomin_lat_menor_que_amax_lat(monkeypatch: pytest.MonkeyPatch) -> None:
    """AOI_MIN_LAT debe ser menor que AOI_MAX_LAT."""
    _limpiar_env(monkeypatch)
    monkeypatch.setenv("AOI_MIN_LAT", "-30.0")
    monkeypatch.setenv("AOI_MAX_LAT", "-40.0")
    with pytest.raises(ValueError) as exc:
        _reload()
    assert "AOI_MIN_LAT" in str(exc.value)
    assert "AOI_MAX_LAT" in str(exc.value)


def test_date_start_anterior_a_date_end(monkeypatch: pytest.MonkeyPatch) -> None:
    """DATE_START debe ser anterior a DATE_END."""
    _limpiar_env(monkeypatch)
    monkeypatch.setenv("DATE_START", "2026-01-01")
    monkeypatch.setenv("DATE_END", "2025-01-01")
    with pytest.raises(ValueError) as exc:
        _reload()
    assert "DATE_START" in str(exc.value)
    assert "DATE_END" in str(exc.value)


def test_fecha_invalida_formato(monkeypatch: pytest.MonkeyPatch) -> None:
    """DATE_START con formato inválido lanza ValueError."""
    _limpiar_env(monkeypatch)
    monkeypatch.setenv("DATE_START", "01-01-2026")
    with pytest.raises(ValueError) as exc:
        _reload()
    assert "DATE_START" in str(exc.value)
    assert "AAAA-MM-DD" in str(exc.value)


def test_fecha_inexistente(monkeypatch: pytest.MonkeyPatch) -> None:
    """DATE_START con fecha inexistente lanza ValueError."""
    _limpiar_env(monkeypatch)
    monkeypatch.setenv("DATE_START", "2025-02-30")
    with pytest.raises(ValueError) as exc:
        _reload()
    assert "DATE_START" in str(exc.value)
    assert "AAAA-MM-DD" in str(exc.value)


def test_grid_res_deg_positivo(monkeypatch: pytest.MonkeyPatch) -> None:
    """GRID_RES_DEG debe ser positivo."""
    _limpiar_env(monkeypatch)
    _validos_base(monkeypatch)
    monkeypatch.setenv("GRID_RES_DEG", "-0.1")
    with pytest.raises(ValueError) as exc:
        _reload()
    assert "GRID_RES_DEG" in str(exc.value)


def test_min_obs_positivo(monkeypatch: pytest.MonkeyPatch) -> None:
    """MIN_OBS debe ser positivo."""
    _limpiar_env(monkeypatch)
    _validos_base(monkeypatch)
    monkeypatch.setenv("MIN_OBS", "0")
    with pytest.raises(ValueError) as exc:
        _reload()
    assert "MIN_OBS" in str(exc.value)
