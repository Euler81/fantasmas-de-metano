import shutil
from datetime import timedelta
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from src import config as c


def test_tablero_completo_sin_excepciones(tmp_path):
    # Copia de la app: así lee tmp_path/data/processed y no los datos reales
    app = tmp_path / "app" / "main.py"
    app.parent.mkdir()
    shutil.copy(Path(__file__).resolve().parents[1] / "app" / "main.py", app)

    salida = tmp_path / "data" / "processed"
    salida.mkdir(parents=True)
    sufijo = f"{c.DATE_START_PARSED:%Y%m%d}_{c.DATE_END_PARSED:%Y%m%d}.parquet"
    fechas = [c.DATE_START_PARSED, c.DATE_START_PARSED + timedelta(days=1)]
    # Datos sintéticos, solo para probar la interfaz
    pd.DataFrame({"date": fechas, "cell_id": 1, "z": [3.0, 0.5]}).to_parquet(
        salida / f"daily_{sufijo}"
    )
    pd.DataFrame(
        [{
            "cell_id": 1, "lat": -38.45, "lon": -68.75, "n_obs": 2, "n_anomalous": 1,
            "intensity": 0.0, "persistence": 0.5, "coverage": 1.0, "score": 0.4,
            "model_score": 0.5,
        }]
    ).to_parquet(salida / f"ranking_{sufijo}")

    at = AppTest.from_file(str(app), default_timeout=60).run()

    assert not at.exception, [e.value for e in at.exception]
    # Confirma que la app no se detuvo antes de llegar al final
    assert len(at.selectbox) == 1
    assert len(at.dataframe) == 1

