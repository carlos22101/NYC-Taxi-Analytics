# AI_USAGE.md — Declaración de uso de IA

## Herramientas usadas
- Claude (Anthropic) — generación del frontend React, estructura de la API FastAPI, andamiaje del proyecto

## Qué generé con IA

### Frontend (React + Vite + Tailwind)
- Componentes de todas las páginas: Dashboard, OLAPExplorer, Predictor, ModelMetrics
- Sistema de routing con react-router-dom
- Capa de servicios `api.js` con axios
- Configuración de Vite, Tailwind y PostCSS

### API (FastAPI)
- Estructura de routers y middleware CORS
- Schemas Pydantic para validación de entrada
- Endpoints OLAP y de predicción

### Andamiaje general
- Estructura de directorios del proyecto
- pyproject.toml y package.json
- README con pasos de reproducción

## Qué hice y entiendo yo

### Núcleo de minería de datos
- Comprensión general del diseño del esquema estrella y de la función de las tablas de dimensiones y hechos, con pequeñas modificaciones en su estructura.
-Comprensión básica del proceso de limpieza de datos, participando mínimamente en algunos filtros aplicados al dataset.
Entendimiento de por qué se utilizaron únicamente viajes con tarjeta para la clasificación.
-  Conocimiento general de la elección de Ridge frente a regresión lineal simple debido a la relación entre algunas variables.
- Comprensión de la selección de Árbol de Decisión y Regresión Logística como modelos de clasificación.
- Comprensión del propósito del split estratificado para conservar la proporción de clases entre entrenamiento y prueba.
- Comprensión general del concepto de pipeline y de la importancia de evitar data leakage, aunque con poca intervención en su implementación.

## Qué NO supe explicar de lo que generó la IA
- interpretaciones de los resultado de ml
- el diseño y entrenamiento de los modelos para los resultados 
- parte de la limpieza de datos para la utilización 
- poco entendimiento de que datos del dataset serían mejores para la tarea 


