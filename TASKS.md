# Tareas
## Fase 0
- [ ] Revisar bases (fecha, formato, criterios, datos provistos)
- [ ] Confirmar acceso a Earth Engine
## Fase 1: datos
- [x] Estructura, config y dependencias; congelar versiones probadas
- [ ] Ingesta TROPOMI y exportación de una muestra real a data/sample
- [ ] src/pipeline.py con --source sample|remote
## Fase 2: análisis
- [ ] Grilla, anomalías y persistencia (test: pico sintético, NaN, MAD = 0)
- [ ] Ranking (test: puntaje entre 0 y 1, celdas sin datos excluidas)
## Fase 3: producto
- [ ] Tablero con mapa, serie, ranking, cobertura y CSV
- [ ] Capa de infraestructura
## Fase 4: profundizar (si hay tiempo)
- [ ] MBMP en 3 zonas
- [ ] Isolation Forest
## Fase 5: entrega
- [ ] Zonas de control y revisión de falsos positivos
- [ ] Probar con una persona no técnica; demo y pitch
