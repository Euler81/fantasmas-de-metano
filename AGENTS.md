# AGENTS.md: reglas para agentes de IA

## Proyecto
Detección satelital de emisiones de metano (Innovatón Space, logo VENG).
Prototipo que detecta anomalías de CH4 y prioriza zonas de análisis en el sector energético e hidrocarburífero.
Bases, fechas y criterios: [A CONFIRMAR]. No inventar requisitos oficiales.

## Leer en este orden
PRD.md, ARCHITECTURE.md, DATA_SOURCES.md, TASKS.md

## Estructura
    src/config.py        lee .env
    src/pipeline.py      CLI: ingesta -> features -> puntaje
    src/ingestion/       Earth Engine y lectura de muestra
    src/features/        anomalías y persistencia
    src/models/          ranking, Isolation Forest, MBMP
    app/main.py          solo interfaz
    data/sample/         recorte real pequeño, versionado
    data/raw|processed/  no versionar
    tests/

## Comandos
    pip install -r requirements.txt
    python -m src.pipeline --source sample
    streamlit run app/main.py
    ruff check . && pytest

## Reglas
- Decir "anomalía candidata", nunca "fuga confirmada". No atribuir responsabilidad a empresas.
- No inventar datos ni etiquetas. Datos sintéticos solo en tests, rotulados.
- Un píxel sin observación es NaN, nunca cero ni "sin anomalía".
- Cada resultado guarda fuente, fecha, banda, filtros y versión de parámetros.
- EPSG:4326 para guardar y mostrar; distancias geodésicas; áreas en EPSG:6933.
- Verificar colecciones y bandas en el catálogo antes de usarlas.
- Sin credenciales en el repositorio.
- Una tarea de TASKS.md por vez, con su prueba. Preguntar antes de cambiar el alcance.
