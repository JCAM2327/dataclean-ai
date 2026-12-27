# DataClean AI

Plataforma para perfilar datasets tabulares, detectar problemas de calidad, generar y aplicar planes de limpieza, detectar variable objetivo, comparar modelos baseline e informar importancia de variables. Incluye asesor de estrategias de modelado con evaluación de clustering (KMeans) y estabilidad bootstrap configurable con intervalos de confianza para métricas de clustering.

## Instalación

```bash
pip install -r requirements.txt
```

## Uso básico de la CLI

```bash
python -m dataclean.cli examples/sample.csv --bootstrap-resamples 30
```

Consulte [docs/cli-examples.md](docs/cli-examples.md) para ejemplos adicionales (aplicación del plan, preprocesamiento, exportación y sobrescrituras combinadas en la API).

## API

La API FastAPI expone endpoints documentados en OpenAPI:

- `GET /health` — estado del servicio
- `POST /datasets` — carga y análisis de un dataset
- `GET /datasets/{id}` — recuperación del informe
- `POST /datasets/{id}/apply` — aplicación explícita del plan de limpieza y generación de datos limpios (soporta parámetros opcionales de sobrescritura: impute_numeric, impute_categorical, clip_outliers_iqr_multiplier, scale_numeric, encode_categorical, onehot_drop_first, drop_low_variance_threshold, drop_high_correlation_threshold; documentación OpenAPI consolidada y ejemplos de uso combinado; calcula métricas de impacto antes/después; registra historial de aplicaciones)
- `GET /datasets/{id}/impact` — exportación estructurada (JSON) de las métricas de impacto de la limpieza
- `GET /datasets/{id}/impact.csv` — descarga de las métricas de impacto en formato CSV
- `GET /datasets/{id}/impact/history` — historial de métricas de impacto de aplicaciones sucesivas del plan
- `GET /datasets/{id}/impact/history.csv` — exportación del historial de comparaciones de impacto en CSV
- `GET /datasets/{id}/impact/history.html` — visualización HTML de la comparación del historial de impacto
- `POST /datasets/{id}/reanalyze` — reanálisis del dataset (datos limpios u originales) con parámetros opcionales de objetivo, remuestreos bootstrap, recálculo de impacto y validación de esquema (reglas sugeridas o personalizadas vía custom_rules; registra historial de validaciones)
- `GET /datasets/{id}/validation/history` — historial de validaciones de esquema ejecutadas en reanálisis sucesivos
- `GET /datasets/{id}/validation/history.csv` — exportación del historial de validaciones de esquema en CSV
- `GET /datasets/{id}/validation/history.html` — visualización HTML del historial de validaciones de esquema
- `GET /datasets/{id}/issues.csv` — exportación de issues de calidad detectados en formato CSV
- `GET /datasets/{id}/issues.html` — visualización HTML de los issues de calidad
- `GET /datasets/{id}/plan.csv` — exportación del plan de limpieza en formato CSV
- `GET /datasets/{id}/plan.html` — visualización HTML del plan de limpieza
- `GET /datasets/{id}/profile.csv` — exportación del perfil de columnas en CSV
- `GET /datasets/{id}/profile.html` — visualización HTML del perfil de columnas
- `GET /datasets/{id}/advisor.csv` — exportación del asesor de modelado en CSV
- `GET /datasets/{id}/advisor.html` — visualización HTML de las recomendaciones del asesor
- `GET /datasets/{id}/report.html` — informe HTML (incluye sección de impacto de la limpieza cuando el plan ha sido aplicado; diferencia métricas recalculadas)
- `GET /datasets/{id}/report.html/download` — descarga del informe HTML
- `GET /datasets/{id}/cleaned.csv` — descarga de datos limpios (si el plan fue aplicado)

Inicie con:

```bash
uvicorn dataclean.api:app --reload
```

La documentación interactiva está disponible en `/docs`.

## Versión

0.76.0
