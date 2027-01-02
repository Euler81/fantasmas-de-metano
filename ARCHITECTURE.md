# Arquitectura

Ingesta -> filtros -> grilla -> anomalías -> ranking -> Parquet -> Streamlit

## Grilla
0.1 grados (configurable). cell_id estable = fila * n_columnas + columna.
La grilla L3 de Earth Engine no implica esa resolución real: TROPOMI observa píxeles de varios km.

## Tablas
daily (una fila por celda y fecha): cell_id, date, lat, lon, xch4_ppb, anomaly_ppb, z, valid_fraction
zones (una fila por celda y período): cell_id, n_obs, intensity, persistence, coverage, infra_proximity, score

## Cálculos
- anomaly_ppb = xch4 - mediana del área ese día
- z = anomaly_ppb / (1.4826 * MAD). Si MAD = 0 o hay pocos datos, NaN.
- Día anómalo: z > Z_THRESHOLD
- persistence = días anómalos / días válidos
- intensity = mediana de z en días anómalos, recortada a [0, 5] y dividida por 5 (0 si no hay, o si hay menos de MIN_ANOMALOUS_DAYS días anómalos). Supuesto no validado.
- coverage = días válidos / días entre la primera y última fecha de los datos, incluidas.
- infra_proximity = max(0, 1 - distancia_km / 20)
- score = 0.35*intensity + 0.35*persistence + 0.20*coverage + 0.10*infra_proximity
- Celdas con menos de MIN_OBS quedan "sin datos suficientes" y fuera del ranking.
- Sin capa de infraestructura: omitir el componente y dividir por 0.90.
Los pesos son una propuesta: probar su sensibilidad.

## IA
Isolation Forest sobre intensity, persistence y std_z (semilla: `ISOLATION_FOREST_SEED`).
Calcula un puntaje de "Rareza (IA)" como el negativo del `score_samples` del modelo, donde valores mayores indican celdas más inusuales.
El resultado es un valor continuo, útil para detectar celdas que varían mucho (alta desviación estándar en z) aunque no tengan señales altas repetidas.
No reemplaza al score principal, sirve como segunda opinión.

## Detalle Sentinel-2 (MBMP, Varon et al. 2021)
MBSP = (c*B12 - B11) / B11, con c ajustado sin ordenada entre B12 y B11.
MBMP = MBSP(fecha) - MBSP(referencia). Valores negativos sugieren absorción.
Contrastar con viento ERA5 e imagen visible. No cuantificar.

## Cercanía a pozos
infra_proximity = max(0, 1 - distancia_km / 10), desde el centro de la celda al pozo más cercano (todos los estados). Peso 0.10. Sin el archivo de pozos se divide el resto por 0.90. La distancia de referencia es un supuesto sin validar.
