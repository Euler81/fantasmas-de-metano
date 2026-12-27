<div align="center">

# 👻 Fantasmas de Metano

### El metano no se ve. Desde el espacio, podemos buscar sus huellas.

Un tablero que usa datos satelitales para decidir **dónde mirar primero** en la cuenca Neuquina.

![Estado](https://img.shields.io/badge/estado-prototipo%20funcional-brightgreen)
![Python](https://img.shields.io/badge/python-3.13-blue)
![Datos](https://img.shields.io/badge/datos-Sentinel--5P%20TROPOMI-8A2BE2)

[El problema](#-el-problema) · [Resultados](#-qué-encontramos) · [Cómo funciona](#-cómo-funciona) · [Probalo](#-probalo) · [Limitaciones](#-limitaciones)

![Tablero de Fantasmas de Metano](tablero.png)

<sub>Datos del 1 de septiembre al 30 de noviembre de 2026. Las celdas son candidatas para revisar, no fugas confirmadas.</sub>

</div>

---

## 🌍 El problema

El metano es un potente gas de efecto invernadero e invisible al ojo humano. Recorrer grandes áreas buscando emisiones lleva tiempo y recursos.

**Fantasmas de Metano** convierte observaciones satelitales en una lista priorizada de zonas, y explica por qué cada una ocupa su lugar.

## ✨ Qué hace

| | Función | Pregunta que responde |
|---|---|---|
| 🗺 | Mapa satelital por celdas | ¿Dónde hay señales fuera de lo habitual? |
| 🎯 | Ranking explicable | ¿Qué zona conviene revisar primero y por qué? |
| 📈 | Serie temporal | ¿La señal se repite? |
| 📥 | Descarga en CSV | ¿Cómo sigo el análisis fuera del tablero? |

## 📍 Qué encontramos

Con la muestra incluida: **63 fechas** con datos, **55** con anomalías calculables y **765 celdas** con observaciones suficientes.

| Puesto | Celda | Latitud, longitud | Días anómalos | Puntaje |
|---|---|---|---|---|
| 1 | 331 | -37,95, -68,85 | 6 de 20 | 0,395 |
| 2 | 162 | -37,45, -68,25 | 3 de 21 | 0,354 |
| 3 | 268 | -37,75, -68,15 | 3 de 26 | 0,339 |

Estas posiciones indican prioridad de revisión. **No demuestran que allí haya una emisión.**

### Las zonas, de cerca

![Acercamiento a los cuatro grupos de celdas mejor puntuadas](zonas.png)

Las 10 primeras celdas se concentran en cuatro grupos. Cada cuadrado mide 0,1° (unos 9 × 11 km).

| Grupo | Puestos | Dónde está | Qué conviene revisar |
|---|---|---|---|
| A | 2, 3 | Noreste, al este de Rincón de los Sauces | Son dos celdas separadas, con 3 días anómalos cada una |
| B | 1, 5 | Al sureste de Rincón de los Sauces | Incluye la celda 331, con más días anómalos (6 de 20); limita con zonas sin datos suficientes |
| C | 4, 6, 7, 8, 10 | Al sur de Añelo | Es el grupo más numeroso; hay actividad hidrocarburífera y también embalses en los alrededores |
| D | 9 | Al suroeste de la ciudad de Neuquén | Celda aislada entre las 10 primeras |

Celdas vecinas con puntaje alto no son confirmaciones independientes: un mismo píxel del satélite, de varios kilómetros, puede influir en más de una. Antes de sacar conclusiones hay que cruzar cada grupo con infraestructura, viento, tipo de superficie e imágenes de mayor resolución.

## 🎯 Cómo funciona

![Cómo funciona: observar, comparar, repetir y priorizar](como-funciona.png)

1. **Anomalía:** cada celda se compara con la mediana del área ese mismo día. Se considera anómala si `z > 2`.
2. **Filtros:** se exigen al menos 30 celdas con dato por día y 20 observaciones por celda.
3. **Puntaje:**

| Componente | Peso | Qué mide |
|---|---|---|
| Intensidad | 0,35 | Qué tan fuerte es la señal en los días anómalos (requiere 3 o más) |
| Persistencia | 0,35 | Proporción de observaciones anómalas |
| Cobertura | 0,20 | Proporción de días del período con dato |

El total se divide por 0,90, porque todavía no hay una capa de infraestructura (peso previsto: 0,10). Pesos y umbrales son supuestos de diseño, **sin validar**.

## 🚀 Probalo

La muestra está en el repositorio: **no necesitás cuenta de Earth Engine**.

```bash
git clone https://github.com/Euler81/fantasmas-de-metano.git
cd fantasmas-de-metano
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m src.pipeline --source sample
streamlit run app/main.py
```

Para descargar datos nuevos, copiá `.env.example` como `.env`, completá `EE_PROJECT`, autenticate con `earthengine authenticate` y ejecutá:

```bash
python -m src.pipeline --source remote --start 2026-11-01 --end 2026-11-04
```

La fecha final no se incluye. El tablero muestra el período configurado en `.env`, así que una descarga parcial con `--start` y `--end` sirve para probar el pipeline.

Pruebas y estilo: `pytest` y `ruff check .`

## 🔬 Limitaciones

- La muestra cubre **tres meses**, no los doce del período configurado.
- En octubre de 2026 hubo datos válidos solo en 9 de 31 días (causa no determinada).
- La superficie, el relieve y los cuerpos de agua pueden generar **falsos positivos**.
- TROPOMI observa píxeles de varios kilómetros: no identifica instalaciones ni fugas pequeñas.
- No cuantifica caudales, no atribuye responsabilidades y no monitorea en tiempo real.
- Que falten datos no significa que falte metano.

## 🧭 Hoja de ruta

- [x] Ingesta de datos TROPOMI
- [x] Anomalías y persistencia
- [x] Ranking de zonas
- [x] Tablero interactivo
- [ ] Capa de infraestructura
- [ ] Detalle con Sentinel-2 y viento ERA5
- [ ] Validación de falsos positivos

## 📚 Documentación

[Requisitos](PRD.md) · [Arquitectura](ARCHITECTURE.md) · [Fuentes de datos](DATA_SOURCES.md) · [Tareas](TASKS.md)

---

<div align="center">

**Lo invisible también deja huellas.** 👻

Proyecto para el desafío de detección satelital de metano de Innovatón Space.

</div>
