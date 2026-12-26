<div align="center">

# 👻 Fantasmas de Metano

### El metano no se ve. Desde el espacio, podemos buscar sus huellas.

Datos satelitales, IA y geoinformática para decidir **dónde mirar primero**.

![Estado](https://img.shields.io/badge/estado-en%20desarrollo-orange)
![Python](https://img.shields.io/badge/python-3.13-blue)
![Desafío](https://img.shields.io/badge/Innovat%C3%B3n-Space-8A2BE2)

[El problema](#-el-problema) · [La propuesta](#-la-propuesta) · [Cómo funciona](#-cómo-funciona) · [Hoja de ruta](#️-hoja-de-ruta) · [Instalación](#-instalación)

</div>

---

## 🌍 El problema

El metano es un potente gas de efecto invernadero, invisible al ojo humano. Recorrer grandes áreas en busca de emisiones lleva tiempo y recursos.

**¿Y si los satélites ayudaran a elegir por dónde empezar?**

## 🛰️ La propuesta

Un tablero que transforma observaciones satelitales en una lista priorizada de zonas para analizar en el sector energético e hidrocarburífero.

| | Función | Pregunta que responde |
|---|---|---|
| 🗺️ | Mapa de anomalías | ¿Dónde hay señales fuera de lo habitual? |
| 📈 | Serie temporal | ¿Se repiten en el tiempo? |
| 🎯 | Ranking explicable | ¿Qué zona conviene revisar primero y por qué? |
| 🔍 | Vista de detalle | ¿Qué muestran las imágenes de mayor resolución? |

## ⚙️ Cómo funciona

```mermaid
flowchart LR
    A[🛰️ Sentinel-5P] --> B[🧹 Filtros y grilla]
    B --> C[📊 Anomalías y persistencia]
    C --> D[🎯 Ranking]
    D --> E[🗺️ Tablero]
    F[🔍 Sentinel-2 + viento ERA5] -.-> E
```

El puntaje combina **intensidad**, **persistencia**, **cobertura de datos** y **cercanía a infraestructura** (si hay una fuente disponible). Los pesos son una propuesta inicial, todavía sin validar.

## 🔬 Lo que este proyecto no hace

> Una anomalía candidata **no es una fuga confirmada**.

- No atribuye responsabilidades a empresas.
- No estima caudales de emisión en su primera versión.
- No ofrece monitoreo en tiempo real.
- La falta de datos no significa ausencia de metano.
- Las fugas pequeñas pueden pasar desapercibidas.

## 🗺️ Hoja de ruta

- [ ] Ingesta de datos TROPOMI
- [ ] Detección de anomalías y persistencia
- [ ] Ranking de zonas
- [ ] Tablero interactivo
- [ ] Detalle con Sentinel-2
- [ ] Validación y demo

El plan completo está en [TASKS.md](TASKS.md).

## 🚀 Instalación

```bash
git clone https://github.com/Euler81/fantasmas-de-metano.git
cd fantasmas-de-metano
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Probado con Python 3.13.

El pipeline y el tablero están en desarrollo. Sus comandos previstos figuran en [AGENTS.md](AGENTS.md).

## 📚 Documentación

| Documento | Contenido |
|---|---|
| [PRD.md](PRD.md) | Alcance y requisitos |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Diseño y cálculos |
| [DATA_SOURCES.md](DATA_SOURCES.md) | Fuentes de datos |
| [TASKS.md](TASKS.md) | Plan de trabajo |

---

<div align="center">

**Lo invisible también deja huellas.** 👻

Proyecto para el desafío de detección satelital de metano de Innovatón Space.

</div>
