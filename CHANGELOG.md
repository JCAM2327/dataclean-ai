# Changelog

Todos los cambios notables de este proyecto se documentan en este archivo.

El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/),
y este proyecto adhiere a [Versionado Semántico](https://semver.org/lang/es/).

## [Unreleased]

## [0.65.0] - 2026-12-16

### Añadido
- Bandera `recalculated` en las métricas de impacto cuando se recalculan dinámicamente mediante `recalculate_impact=True` en el endpoint de reanálisis.
- Indicador visual diferenciado en la sección de impacto del informe HTML (badge "Recalculado" y nota explicativa) cuando las métricas after y delta han sido actualizadas tras reanálisis sobre datos limpios.
- Ampliación de la prueba de integración `test_reanalyze_recalculates_impact_on_cleaned` para verificar la bandera y el contenido diferenciado en el HTML.

### Cambiado
- Actualización de la versión a 0.65.0.

## [0.64.0] - 2026-12-15

### Añadido
- Parámetro opcional `recalculate_impact` en el endpoint `POST /datasets/{dataset_id}/reanalyze`.
- Cuando es verdadero, `use_cleaned=True` y existen métricas previas, se recalculan dinámicamente las métricas `after` y `delta` sobre el DataFrame limpio actual, preservando el bloque `before` original.
- Prueba de integración `test_reanalyze_recalculates_impact_on_cleaned` que verifica la preservación de `before` y la recomputación de `after`/`delta`.

### Cambiado
- Actualización de la versión a 0.64.0.
- Descripción OpenAPI del endpoint de reanálisis actualizada para documentar el recálculo opcional.

## [0.63.0] - 2026-12-14

### Añadido
- Preservación de las métricas de impacto de la limpieza en el informe y en la respuesta del endpoint `POST /datasets/{dataset_id}/reanalyze`, cuando dichas métricas existían previamente.
- Inclusión del campo `impact` en la respuesta del reanálisis (null si no hay métricas).

### Cambiado
- Actualización de la versión a 0.63.0.
- Descripción OpenAPI del endpoint de reanálisis actualizada para reflejar la preservación de métricas de impacto.

## [0.62.0] - 2026-12-13

### Añadido
- Endpoint `POST /datasets/{dataset_id}/reanalyze` que reejecuta el análisis completo sobre datos limpios (si existen y se solicita) u originales, con parámetros opcionales `target`, `bootstrap_resamples` y `use_cleaned`.
- Actualización automática del informe y regeneración del HTML tras el reanálisis.
- Alineación del código con la prueba de integración existente `test_reanalyze_endpoint`.

### Cambiado
- Actualización de la versión a 0.62.0.

## [0.61.0] - 2026-12-12

### Añadido
- Endpoint `GET /datasets/{dataset_id}/impact.csv` que exporta las métricas de impacto del plan de limpieza en formato CSV tabular (fases before, after y delta).
- Prueba de integración `test_impact_csv_endpoint` que verifica el código 404 previo a la aplicación y la generación correcta del CSV posterior.

### Cambiado
- Actualización de la versión a 0.61.0.

## [0.60.0] - 2026-12-11

### Añadido
- Endpoint `GET /datasets/{dataset_id}/impact` que exporta en formato estructurado (JSON) las métricas de impacto del plan de limpieza (antes, después y delta) cuando el plan ha sido aplicado.
- Prueba de integración `test_impact_endpoint` que verifica el código 404 previo a la aplicación y la presencia correcta de las métricas posteriores.

### Cambiado
- Actualización de la versión a 0.60.0.

## [0.59.0] - 2026-12-10

### Añadido
- Cálculo y persistencia de métricas de impacto del plan de limpieza (comparación antes/después de filas, columnas, duplicados e issues de calidad) al aplicar el plan vía `POST /datasets/{id}/apply`.
- Sección "Impacto de la limpieza" en el informe HTML autocontenido, con tabla comparativa de métricas y deltas.
- Cobertura de pruebas para el renderizado de la sección de impacto y para la presencia de las métricas en la respuesta del endpoint de aplicación.

### Cambiado
- Actualización de la versión a 0.59.0.
- Descripción OpenAPI del endpoint de aplicación actualizada para mencionar el cálculo de métricas de impacto.

## [0.58.0] - 2026-12-08

### Añadido
- Endpoint `POST /datasets/{dataset_id}/reanalyze` que reejecuta el análisis completo sobre datos limpios (si existen) o originales.
- Parámetros opcionales `target`, `bootstrap_resamples` y `use_cleaned` en el endpoint de reanálisis.
- Prueba de integración `test_reanalyze_endpoint` que verifica la actualización del informe y la inferencia/selección de objetivo.

### Cambiado
- Actualización de la versión a 0.58.0.

## [0.57.0] - 2026-12-07

### Añadido
- Ejemplos de uso combinado de parámetros de sobrescritura en `docs/cli-examples.md` para el endpoint `POST /datasets/{id}/apply`.
- Aclaración en la descripción OpenAPI del endpoint de aplicación sobre la posibilidad de combinar múltiples sobrescrituras en una sola llamada.

### Cambiado
- Actualización de la versión a 0.57.0.

## [0.56.0] - 2026-12-06

### Añadido
- Prueba de integración `test_apply_with_combined_overrides` que verifica la aplicación simultánea de múltiples sobrescrituras en `POST /datasets/{id}/apply` (imputación numérica/categórica, multiplicador IQR, escalado, codificación one-hot con drop_first, umbrales de baja varianza y alta correlación).
- Verificación de persistencia de `plan_overrides` y de la regeneración del plan bajo combinación de parámetros.

### Cambiado
- Actualización de la versión a 0.56.0.

## [0.55.0] - 2026-12-05

### Añadido
- Documentación OpenAPI consolidada y enriquecida para todos los parámetros de sobrescritura del endpoint `POST /datasets/{id}/apply` (imputación, multiplicador IQR, escalado, codificación, umbrales de varianza y correlación).
- Descripciones precisas, restricciones de valores y aclaraciones de comportamiento en el esquema OpenAPI del endpoint de aplicación del plan.
- Prueba de verificación de la presencia de los parámetros de sobrescritura en el esquema OpenAPI generado.

### Cambiado
- Actualización de la versión a 0.55.0.
- Mejora de la descripción del endpoint y de la aplicación en OpenAPI para reflejar el soporte completo de sobrescrituras.

## [0.54.0] - 2026-12-04

### Añadido
- Parámetros opcionales en `POST /datasets/{id}/apply` para sobrescribir selectivamente estrategias de limpieza al aplicar el plan: `scale_numeric`, `encode_categorical`, `onehot_drop_first`, `drop_low_variance_threshold` y `drop_high_correlation_threshold`.
- Reconstrucción del plan de limpieza incluyendo escalado numérico, codificación categórica y umbrales de exclusión de baja varianza/alta correlación cuando se proporcionan sobrescrituras.
- Persistencia de las nuevas sobrescrituras en el informe del dataset (`plan_overrides`).
- Cobertura de pruebas para la aplicación del plan con sobrescrituras de escalado y codificación.

### Cambiado
- Actualización de la versión a 0.54.0.

## [0.53.0] - 2026-12-03

### Añadido
- Parámetros opcionales en `POST /datasets/{id}/apply` para sobrescribir selectivamente estrategias de limpieza al aplicar el plan: `impute_numeric`, `impute_categorical`, `impute_constant_value` y `clip_outliers_iqr_multiplier`.
- Reconstrucción del plan de limpieza sobre los datos originales cuando se proporcionan sobrescrituras.
- Persistencia de las sobrescrituras aplicadas en el informe del dataset (`plan_overrides`).
- Cobertura de pruebas para la aplicación del plan con sobrescrituras de imputación y multiplicador IQR.

### Cambiado
- Actualización de la versión a 0.53.0.

## [0.52.0] - 2026-12-01

### Añadido
- Endpoint `POST /datasets/{id}/apply` que aplica de forma explícita el plan de limpieza almacenado en el informe del dataset.
- Persistencia automática de los datos limpios (`cleaned.csv` y `cleaned.parquet`) mediante `DatasetStore.update` al ejecutar el endpoint.
- Actualización del registro del dataset marcando `applied=True`.
- Cobertura de pruebas en `tests/test_api.py` que verifica la aplicación del plan, la generación del archivo limpio y la descarga posterior.

### Cambiado
- Actualización de la versión a 0.52.0.
- Documentación del nuevo endpoint en `README.md`.
