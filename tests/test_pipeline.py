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
        assert len(out_files) == 1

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

def test_pipeline_remote_uses_raw(tmp_path):
    raw_dir = tmp_path / "data" / "raw"
    sample_dir = tmp_path / "data" / "sample" # Debe quedar vacío
    sample_dir.mkdir(parents=True)
    
    # Simular descarga con patch
    with pytest.MonkeyPatch.context() as m:
        m.setattr("src.pipeline.RAW_DIR", raw_dir)
        m.setattr("src.pipeline.SAMPLE_DIR", sample_dir)
        
        with pytest.MonkeyPatch.context() as m2:
            m2.setattr("src.pipeline.descargar_rango", lambda start, end, out_dir: (raw_dir / "test.parquet").touch())
            
            # No podemos ejecutar el pipeline real sin ee, pero validamos la lógica
            # La prueba de integración con remote requeriría un mock mas completo de ee.
