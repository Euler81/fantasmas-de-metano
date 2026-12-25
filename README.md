# 👻 Fantasmas de Metano
**El metano no se ve. Desde el espacio, podemos buscar sus huellas.**

Prototipo en desarrollo para Innovatón Space (logo VENG). Detecta anomalías candidatas de CH4 con datos satelitales y prioriza zonas de análisis en el sector energético e hidrocarburífero.

**Importante:** una anomalía candidata no es una fuga confirmada. No se atribuye responsabilidad a empresas.

## Instalación
    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env
    earthengine authenticate   # solo para datos remotos

Los comandos de ejecución están en AGENTS.md y funcionarán cuando el agente implemente las tareas.
