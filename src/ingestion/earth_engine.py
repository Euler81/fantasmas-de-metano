"""Ingesta de TROPOMI desde Google Earth Engine.

Descarga una muestra real de CH4 (banda corregida por sesgo) para un mes,
combina órbitas del mismo día, la regrillea a la resolución configurada y la
exporta a data/sample con metadatos.

La lógica de construcción de grilla y armado de DataFrame vive en
:mod:`src.ingestion.grilla` y no requiere Earth Engine.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path

import ee
import numpy as np

from src.config import (
    AOI_MAX_LAT,
    AOI_MAX_LON,
    AOI_MIN_LAT,
    AOI_MIN_LON,
    GRID_RES_DEG,
)
from src.ingestion.grilla import Grilla, armar_dataframe_grilla

# Banda corregida por sesgo (verificada en el catálogo de Earth Engine).
BANDA_CH4 = "CH4_column_volume_mixing_ratio_dry_air_bias_corrected"
COLECCION = "COPERNICUS/S5P/OFFL/L3_CH4"

MUESTRA_DIR = Path("data/sample")
METADATOS_NOMBRE = "metadatos.json"


def _inicializar_ee() -> None:
    """Inicializa Earth Engine con el proyecto configurado."""
    from src.config import EE_PROJECT

    if not EE_PROJECT:
        raise RuntimeError(
            "EE_PROJECT no está definido. Definilo en .env para modo remoto."
        )
    try:
        ee.Initialize(project=EE_PROJECT)
    except Exception as exc:  # pragma: no cover - depende del entorno de EE
        raise RuntimeError(f"No se pudo inicializar Earth Engine: {exc}") from exc


def _a_milis(fecha: date) -> int:
    """Convierte una fecha a milisegundos desde epoch (UTC)."""
    dt = datetime(fecha.year, fecha.month, fecha.day, tzinfo=UTC)
    return int(dt.timestamp() * 1000)


def _rango_mes(anio: int, mes: int) -> tuple[date, date]:
    """Devuelve (primer_dia, primer_dia_del_mes_siguiente).

    Earth Engine usa filterDate(start, end) con el extremo superior **excluido**,
    por lo que el mes queda [primero, siguiente).
    """
    primero = date(anio, mes, 1)
    if mes == 12:
        siguiente = date(anio + 1, 1, 1)
    else:
        siguiente = date(anio, mes + 1, 1)
    return primero, siguiente


def coleccion_para_mes(
    anio: int,
    mes: int,
    funcion_ee: Callable[[str], ee.ImageCollection] | None = None,
) -> ee.ImageCollection:
    """Devuelve la colección filtrada a un mes completo."""
    if funcion_ee is None:
        funcion_ee = ee.ImageCollection

    primero, siguiente = _rango_mes(anio, mes)
    geometria = ee.Geometry.Rectangle(
        [AOI_MIN_LON, AOI_MIN_LAT, AOI_MAX_LON, AOI_MAX_LON]
    )
    return (
        funcion_ee(COLECCION)
        .filterDate(_a_milis(primero), _a_milis(siguiente))
        .filterBounds(geometria)
    )


# Constantes de la ingesta.
ESCALA_NATIVA_M = 7000  # resolución nativa de TROPOMI OFFL L3 CH4 (7x7 km^2)


def _muestrear_por_celdas(
    imagen: ee.Image, grilla: Grilla, geom_aoi: ee.Geometry
) -> np.ndarray:
    """Muestrea la imagen sobre la región de interés usando sample() con escala nativa.

    Devuelve una matriz 2D con NaN donde no hay observación (nunca cero).
    """
    matriz = np.full((grilla.n_filas, grilla.n_columnas), np.nan, dtype=float)

    try:
        muestras = imagen.sample(
            region=geom_aoi,
            scale=ESCALA_NATIVA_M,
            geometries=True,
        ).getInfo()
    except Exception:  # noqa: BLE001
        return matriz

    for feature in muestras.get("features", []):
        coords = feature.get("geometry", {}).get("coordinates", [])
        if len(coords) < 2:
            continue
        lon, lat = float(coords[0]), float(coords[1])
        props = feature.get("properties", {})
        valor = props.get(BANDA_CH4)
        if valor is None:
            continue
        if not grilla.contiene(lat, lon):
            continue
        fila = int((grilla.lat_max - lat) / grilla.res_deg)
        col = int((lon - grilla.lon_min) / grilla.res_deg)
        if 0 <= fila < grilla.n_filas and 0 <= col < grilla.n_columnas:
            try:
                matriz[fila, col] = float(valor)
            except (TypeError, ValueError):
                continue
    return matriz


def _matriz_por_fecha(
    coleccion: ee.ImageCollection,
    grilla: Grilla,
    geom_aoi: ee.Geometry,
) -> dict[date, np.ndarray]:
    """Combina órbitas del mismo día promediando píxeles válidos y devuelve {fecha: matriz 2D}.

    Sin observación en una celda queda NaN (nunca cero).
    """
    imagenes = coleccion.toList(coleccion.size()).getInfo()

    # Agrupar imágenes por fecha (UTC)
    por_fecha: dict[date, list[ee.Image]] = {}
    for item in imagenes:
        props = item.get("properties", {})
        ts_ms = props.get("system:time_start")
        if ts_ms is None:
            continue
        fecha = datetime.fromtimestamp(ts_ms / 1000, tz=UTC).date()
        imagen = ee.Image(item["id"]).select(BANDA_CH4)
        por_fecha.setdefault(fecha, []).append(imagen)

    resultado: dict[date, np.ndarray] = {}
    for fecha, imgs in por_fecha.items():
        if len(imgs) == 1:
            mosaico = imgs[0]
        else:
            # Combinar múltiples órbitas del mismo día mediante el promedio de píxeles válidos
            col_imgs = ee.ImageCollection(imgs)
            mosaico = col_imgs.mean()

        matriz = _muestrear_por_celdas(mosaico, grilla, geom_aoi)
        # Solo registrar la fecha si efectivamente tiene al menos un píxel con datos válidos
        if not np.isnan(matriz).all():
            resultado[fecha] = matriz

    return resultado


def descargar_mes(
    anio: int,
    mes: int,
    out_dir: Path | str = MUESTRA_DIR,
    funcion_ee: Callable[[str], ee.ImageCollection] | None = None,
) -> dict:
    """Descarga un mes de TROPOMI y guarda muestra + metadatos en data/sample.

    Devuelve un diccionario con el reporte (fechas, % válidos, rango ppb,
    tamaño del archivo).
    """
    _inicializar_ee()

    grilla = Grilla(
        res_deg=GRID_RES_DEG,
        lat_min=AOI_MIN_LAT,
        lat_max=AOI_MAX_LAT,
        lon_min=AOI_MIN_LON,
        lon_max=AOI_MAX_LON,
    )

    coleccion = coleccion_para_mes(anio, mes, funcion_ee=funcion_ee)
    geom_aoi = ee.Geometry.Rectangle(
        [AOI_MIN_LON, AOI_MIN_LAT, AOI_MAX_LON, AOI_MAX_LAT]
    )
    datos_por_fecha = _matriz_por_fecha(coleccion, grilla, geom_aoi)

    df = armar_dataframe_grilla(datos_por_fecha, grilla, banda_nombre="xch4_ppb")

    # Guardar parquet + metadatos
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    parquet_path = out_dir / f"tropomi_ch4_{anio:04d}{mes:02d}.parquet"
    df.to_parquet(parquet_path, index=False)

    fechas_con_datos = sorted(datos_por_fecha.keys())
    celdas_con_datos = int(df["cell_id"].nunique()) if not df.empty else 0
    total_celdas = grilla.n_filas * grilla.n_columnas

    # Conteo detallado de celdas con datos por fecha
    celdas_por_fecha_dict = (
        df.groupby("date")["cell_id"].nunique().to_dict()
        if not df.empty
        else {}
    )

    valores = df["xch4_ppb"].to_numpy(dtype=float) if not df.empty else np.array([])
    ppb_min = float(np.nanmin(valores)) if valores.size else float("nan")
    ppb_max = float(np.nanmax(valores)) if valores.size else float("nan")

    # Porcentaje de datos válidos sobre el total posible (celdas * fechas con datos reales)
    n_fechas_efectivas = len(fechas_con_datos)
    pct_validos = (
        100.0 * len(df) / (total_celdas * n_fechas_efectivas)
        if n_fechas_efectivas and total_celdas
        else 0.0
    )

    metadatos = {
        "fuente": "Google Earth Engine",
        "coleccion": COLECCION,
        "banda": BANDA_CH4,
        "periodo": f"{anio:04d}-{mes:02d}-01",
        "area": {
            "lon_min": AOI_MIN_LON,
            "lon_max": AOI_MAX_LON,
            "lat_min": AOI_MIN_LAT,
            "lat_max": AOI_MAX_LAT,
            "crs": "EPSG:4326",
        },
        "grilla_res_deg": GRID_RES_DEG,
        "fecha_descarga": datetime.now(tz=UTC).isoformat(),
        "archivo": parquet_path.name,
        "filas": len(df),
        "celdas_con_datos": celdas_con_datos,
        "total_celdas": total_celdas,
        "porcentaje_datos_validos": round(pct_validos, 2),
        "xch4_ppb_min": round(ppb_min, 3) if not np.isnan(ppb_min) else None,
        "xch4_ppb_max": round(ppb_max, 3) if not np.isnan(ppb_max) else None,
        "nota": "Sin observación = NaN. Bandas corregidas por sesgo. Filtro de calidad ya aplicado en L3. Órbitas del mismo día promediadas.",
    }
    with open(out_dir / METADATOS_NOMBRE, "w", encoding="utf-8") as f:
        json.dump(metadatos, f, ensure_ascii=False, indent=2)

    tam_mb = parquet_path.stat().st_size / (1024 * 1024)
    metadatos["tamano_mb"] = round(tam_mb, 3)
    with open(out_dir / METADATOS_NOMBRE, "w", encoding="utf-8") as f:
        json.dump(metadatos, f, ensure_ascii=False, indent=2)

    reporte = {
        "anio": anio,
        "mes": mes,
        "fechas_con_datos": [f.isoformat() for f in fechas_con_datos],
        "n_fechas": n_fechas_efectivas,
        "celdas_con_datos": celdas_con_datos,
        "celdas_con_datos_por_fecha": celdas_por_fecha_dict,
        "total_celdas": total_celdas,
        "porcentaje_datos_validos": round(pct_validos, 2),
        "xch4_ppb_min": round(ppb_min, 3) if not np.isnan(ppb_min) else None,
        "xch4_ppb_max": round(ppb_max, 3) if not np.isnan(ppb_max) else None,
        "archivo": str(parquet_path),
        "tamano_mb": round(tam_mb, 3),
        "min_obs": None,
    }
    return reporte