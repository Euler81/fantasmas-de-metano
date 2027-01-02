# Fuentes

| Uso | ID en Earth Engine | Bandas |
|---|---|---|
| CH4 regional | COPERNICUS/S5P/OFFL/L3_CH4 | CH4_column_volume_mixing_ratio_dry_air_bias_corrected (ppb) |
| Detalle | COPERNICUS/S2_HARMONIZED | B11, B12 |
| Viento | ECMWF/ERA5_LAND/HOURLY | u_component_of_wind_10m, v_component_of_wind_10m |

- L3_CH4 es una conversión por órbita; revisar en el catálogo el filtro de calidad ya aplicado.
- Si hay varias órbitas en un día, combinarlas antes de calcular.
- **Cobertura y huecos temporales**: En el área de estudio (Cuenca Neuquina), octubre de 2026 registra solo 9 de 31 días con píxeles válidos (causa no determinada por nubosidad, calidad o filtrado de órbita). Esta limitación de cobertura espacial/temporal debe reflejarse y visualizarse claramente en el tablero.
- Infraestructura (pozos, plantas, ductos): fuente oficial abierta [A CONFIRMAR]; guardar fecha y licencia.

- Validación externa opcional: UNEP IMEO, Carbon Mapper, EMIT.
- SAOCOM es radar y no mide metano.

## Pozos
Secretaría de Energía, "Capítulo IV - Pozos" (datos.energia.gob.ar), CC BY 4.0. Recorte del área en data/external, sin nombres de empresas.
