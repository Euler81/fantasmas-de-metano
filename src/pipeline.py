"""CLI para procesar datos de metano: ingesta -> preprocesamiento."""
from __future__ import annotations

import argparse
import logging
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from src.config import DATA_SOURCE, DATE_END_PARSED, DATE_START_PARSED
from src.ingestion.earth_engine import descargar_rango

# Logger configurado
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

PROCESSED_DIR = Path("data/processed")
SAMPLE_DIR = Path("data/sample")
RAW_DIR = Path("data/raw")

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

    # Guardar en processed
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out_file = PROCESSED_DIR / f"processed_{start.strftime('%Y%m%d')}_{end.strftime('%Y%m%d')}.parquet"
    valid_data.to_parquet(out_file, index=False)
    
    logger.info("Pipeline completado.")
    logger.info(f"Fuente: {source}")
    logger.info(f"Filas: {len(valid_data)}")
    logger.info(f"Fechas con datos: {valid_data['date'].nunique()}")
    logger.info(f"Rango fechas: {valid_data['date'].min()} a {valid_data['date'].max()}")
    logger.info(f"Celdas únicas: {valid_data['cell_id'].nunique()}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pipeline de datos de metano")
    parser.add_argument("--source", choices=["sample", "remote"], default=DATA_SOURCE)
    parser.add_argument("--start", help="Fecha inicio (YYYY-MM-DD)")
    parser.add_argument("--end", help="Fecha fin (YYYY-MM-DD)")
    
    args = parser.parse_args()
    
    start = date.fromisoformat(args.start) if args.start else DATE_START_PARSED
    end = date.fromisoformat(args.end) if args.end else DATE_END_PARSED
    
    procesar_datos(args.source, start, end)
