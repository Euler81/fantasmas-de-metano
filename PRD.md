# PRD

## Objetivo
Responder qué zonas conviene analizar primero y por qué.

## Usuarios (supuesto)
Analista ambiental y responsable de inspecciones de una operadora u organismo.

## MVP
- RF-01 Ingesta de TROPOMI para el área y período configurados; modo muestra sin credenciales.
- RF-02 Anomalía diaria y persistencia por celda.
- RF-03 Ranking de zonas con el aporte de cada componente.
- RF-04 Tablero: mapa, serie temporal, ranking, % de datos válidos, exportación CSV.
- RF-05 Detalle Sentinel-2 (MBMP) para las 3 zonas principales.

## Fuera del MVP
Cuantificar caudales, alertas en tiempo real, redes de segmentación.

## Criterios de éxito
Un comando reproduce los resultados; cada zona se explica; una persona sin SIG entiende el tablero; las limitaciones están visibles.

## Riesgos
| Riesgo | Mitigación |
|---|---|
| Huecos por nubes o calidad | Mostrar cobertura y exigir mínimo de observaciones |
| Falsos positivos por superficie | Banda corregida, control visual y zonas de control |
| Sin fugas detectables en el período | Presentarlo como resultado; no forzar detecciones |
| Sin acceso a Earth Engine | Muestra local en data/sample |
