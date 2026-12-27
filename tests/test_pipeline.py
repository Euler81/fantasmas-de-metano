import logging
from datetime import date

import pandas as pd
import pytest

from src.pipeline import procesar_datos


def test_pipeline_sample_integration(tmp_path):
    # Setup: crear estructura falsa
    sample_dir = tmp_path / "data" / "sample"
    sample_dir.mkdir(parents=True)
    processed_dir = tmp_path / "data" / "processed"
    
    df = pd.DataFrame({
        "date": [date(2026, 11, 1)],
        "cell_id": [1],
        "xch4_ppb": [1800.0]
    })
    df.to_parquet(sample_dir / "test.parquet")
    
    with pytest.MonkeyPatch.context() as m:
        m.setattr("src.pipeline.SAMPLE_DIR", sample_dir)
        m.setattr("src.pipeline.PROCESSED_DIR", processed_dir)
        
        procesar_datos("sample", date(2026, 1, 1), date(2027, 1, 1))
        
        out_files = list(processed_dir.glob("*.parquet"))
        assert len(out_files) == 3  # daily, zones, ranking

def test_pipeline_fails_on_duplicates(tmp_path):
    sample_dir = tmp_path / "data" / "sample"
    sample_dir.mkdir(parents=True)
    
    df = pd.DataFrame({
        "date": [date(2026, 11, 1), date(2026, 11, 1)],
        "cell_id": [1, 1],
        "xch4_ppb": [1800.0, 1810.0]
    })
    df.to_parquet(sample_dir / "test.parquet")
    
    with pytest.MonkeyPatch.context() as m:
        m.setattr("src.pipeline.SAMPLE_DIR", sample_dir)
        with pytest.raises(ValueError, match="Datos duplicados encontrados"):
            procesar_datos("sample", date(2026, 1, 1), date(2027, 1, 1))

def test_pipeline_warns_on_partial_coverage(tmp_path, caplog):
    sample_dir = tmp_path / "data" / "sample"
    sample_dir.mkdir(parents=True)
    processed_dir = tmp_path / "data" / "processed"
    
    df = pd.DataFrame({
        "date": [date(2026, 1, 15)],
        "cell_id": [1],
        "xch4_ppb": [1800.0]
    })
    df.to_parquet(sample_dir / "test.parquet")
    
    with pytest.MonkeyPatch.context() as m:
        m.setattr("src.pipeline.SAMPLE_DIR", sample_dir)
        m.setattr("src.pipeline.PROCESSED_DIR", processed_dir)
        with caplog.at_level(logging.WARNING):
            procesar_datos("sample", date(2026, 1, 1), date(2026, 2, 1))
            assert "Cobertura parcial" in caplog.text

def test_pipeline_remote_uses_raw(tmp_path):
    raw_dir = tmp_path / "data" / "raw"
    sample_dir = tmp_path / "data" / "sample"
    processed_dir = tmp_path / "data" / "processed"
    raw_dir.mkdir(parents=True)
    sample_dir.mkdir(parents=True)
    processed_dir.mkdir(parents=True)
    
    # Crear un archivo "viejo" que no debe ser leído
    (raw_dir / "old_data.parquet").touch()
    
    start_date = date(2026, 1, 1)
    end_date = date(2026, 2, 1)
    
    # Mock para descargar_rango
    remote_file = raw_dir / "remote_data.parquet"
    def mock_descargar(start, end, out_dir):
        # Crear parquet válido
        df = pd.DataFrame({
            "date": [date(2026, 1, 15)],
            "cell_id": [1],
            "xch4_ppb": [1800.0]
        })
        df.to_parquet(remote_file)
        return {"archivo": str(remote_file)}

    with pytest.MonkeyPatch.context() as m:
        m.setattr("src.pipeline.RAW_DIR", raw_dir)
        m.setattr("src.pipeline.SAMPLE_DIR", sample_dir)
        m.setattr("src.pipeline.PROCESSED_DIR", processed_dir)
        m.setattr("src.pipeline.descargar_rango", mock_descargar)
        
        # Ejecutar pipeline
        procesar_datos("remote", start_date, end_date)
        
        # Verificaciones
        assert (processed_dir / "daily_20260101_20260201.parquet").exists()
        assert (processed_dir / "zones_20260101_20260201.parquet").exists()
        assert (processed_dir / "ranking_20260101_20260201.parquet").exists()
        # Verificar que solo leyó el archivo nuevo
        processed_df = pd.read_parquet(processed_dir / "daily_20260101_20260201.parquet")
        assert len(processed_df) == 1
        assert not any(sample_dir.iterdir())

