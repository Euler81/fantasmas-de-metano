"""CLI para procesar datos de metano: ingesta -> preprocesamiento."""
from __future__ import annotations

import argparse
import logging
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from src.config import (
    AOI_MAX_LAT,
    AOI_MAX_LON,
    AOI_MIN_LAT,
    AOI_MIN_LON,
    DATA_SOURCE,
    DATE_END_PARSED,
    DATE_START_PARSED,
    GRID_RES_DEG,
    MIN_CELLS_DAY,
    MIN_OBS,
    Z_THRESHOLD,
)
from src.features.analisis import calcular_anomalias_diarias, calcular_persistencia
from src.features.ranking import calcular_ranking
from src.ingestion.earth_engine import descargar_rango
from src.ingestion.grilla import Grilla

# Logger configurado
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

PROCESSED_DIR = Path("data/processed")
SAMPLE_DIR = Path("data/sample")
RAW_DIR = Path("data/raw")
POZOS_PATH = Path("data/external/pozos_procesados.parquet")

def procesar_datos(source: str, start: date, end: date) -> None:
    """Procesa los datos según la fuente configurada."""
    logger.info(f"Iniciando pipeline. Fuente: {source}. Período: {start} a {end}")
    
    if source == "remote":
        # Descarga a data/raw
        out_dir = RAW_DIR
        reporte = descargar_rango(start, end, out_dir=out_dir)
        source_dir = [Path(reporte["archivo"])]
    else:
        # Usa data/sample
        source_dir = list(SAMPLE_DIR.glob("*.parquet"))

    # Leer parquet
    files = source_dir
    if not files:
        logger.error(f"No se encontraron archivos .parquet en {source_dir}")
        return

    # Proceso simple: consolidar y validar
    dfs = []
    for f in files:
        df = pd.read_parquet(f)
        dfs.append(df)
    
    data = pd.concat(dfs, ignore_index=True)
    
    # Validaciones básicas
    required_cols = {"date", "cell_id", "xch4_ppb"}
    if not required_cols.issubset(data.columns):
        logger.error(f"Faltan columnas requeridas: {required_cols - set(data.columns)}")
        return

    # Validar duplicados (date, cell_id)
    duplicates = data.duplicated(subset=["date", "cell_id"])
    if duplicates.any():
        n_dup = duplicates.sum()
        logger.error(f"El pipeline falló: se encontraron {n_dup} registros duplicados (date, cell_id).")
        raise ValueError(f"Datos duplicados encontrados: {n_dup}")

    # Validar fechas y rangos
    data["date"] = pd.to_datetime(data["date"]).dt.date
    valid_data = data[(data["date"] >= start) & (data["date"] < end)]
    
    if len(valid_data) < len(data):
        logger.warning(f"Se descartaron {len(data) - len(valid_data)} registros fuera del rango solicitado.")

    # Verificar cobertura de fechas
    if valid_data.empty:
        logger.warning(f"No hay datos para el período pedido: {start} a {end}")
    else:
        desde = valid_data["date"].min()
        hasta = valid_data["date"].max()
        if desde > start or hasta < end - timedelta(days=1):
            logger.warning(
                f"Cobertura parcial. Pedido: {start} a {end}. "
                f"Disponible: {desde} a {hasta}"
            )

    if valid_data.empty:
        return

    # Anomalías y persistencia
    grilla = Grilla(
        res_deg=GRID_RES_DEG,
        lat_min=AOI_MIN_LAT,
        lat_max=AOI_MAX_LAT,
        lon_min=AOI_MIN_LON,
        lon_max=AOI_MAX_LON,
    )
    daily = calcular_anomalias_diarias(
        valid_data, grilla.n_filas * grilla.n_columnas, MIN_CELLS_DAY
    )
    zonas = calcular_persistencia(daily, Z_THRESHOLD, MIN_OBS)
    pozos = pd.read_parquet(POZOS_PATH) if POZOS_PATH.exists() else None
    if pozos is None:
        logger.warning(f"Sin archivo de pozos ({POZOS_PATH}): puntaje sin cercanía.")
    ranking = calcular_ranking(daily, zonas, Z_THRESHOLD, pozos=pozos)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    sufijo = f"{start:%Y%m%d}_{end:%Y%m%d}.parquet"
    daily.to_parquet(PROCESSED_DIR / f"daily_{sufijo}", index=False)
    zonas.to_parquet(PROCESSED_DIR / f"zones_{sufijo}", index=False)
    ranking.to_parquet(PROCESSED_DIR / f"ranking_{sufijo}", index=False)

    logger.info("Pipeline completado.")
    logger.info(f"Fuente: {source}")
    logger.info(f"Filas: {len(daily)}")
    logger.info(f"Fechas con datos: {daily['date'].nunique()}")
    logger.info(f"Fechas con z válido: {daily.loc[daily['z'].notna(), 'date'].nunique()}")
    logger.info(f"Celdas con datos suficientes: {int(zonas['datos_suficientes'].sum())}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pipeline de datos de metano")
    parser.add_argument("--source", choices=["sample", "remote"], default=DATA_SOURCE)
    parser.add_argument("--start", help="Fecha inicio (YYYY-MM-DD)")
    parser.add_argument("--end", help="Fecha fin (YYYY-MM-DD)")
    
    args = parser.parse_args()
    
    start = date.fromisoformat(args.start) if args.start else DATE_START_PARSED
    end = date.fromisoformat(args.end) if args.end else DATE_END_PARSED
    
    procesar_datos(args.source, start, end)
