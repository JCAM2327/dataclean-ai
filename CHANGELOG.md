# Changelog

Todos los cambios notables de este proyecto se documentan en este archivo.

El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/),
y este proyecto adhiere a [Versionado Semántico](https://semver.org/spec/v2.0.0.html).

## [0.73.0] - 2026-12-24

### Added
- Endpoints `GET /datasets/{id}/plan.csv` y `GET /datasets/{id}/plan.html` para exportación y visualización del plan de limpieza generado.
- El CSV incluye índice, columna, acción, justificación y parámetros serializados en JSON.
- El HTML genera una tabla comparativa con los pasos del plan para facilitar la revisión visual.
- Prueba de integración `test_plan_export_endpoints` que verifica la generación correcta de ambos formatos tras la carga de un dataset.

### Changed
- Versión incrementada a 0.73.0.

## [0.72.0] - 2026-12-23

### Added
- Endpoints `GET /datasets/{id}/issues.csv` y `GET /datasets/{id}/issues.html` para exportación y visualización de los issues de calidad detectados.
- El CSV incluye código, severidad, columna, mensaje, recomendación y campos adicionales serializados en JSON.
- El HTML genera una tabla comparativa con código de colores por severidad para facilitar la revisión visual.
- Prueba de integración `test_issues_export_endpoints` que verifica la generación correcta de ambos formatos tras la carga de un dataset con problemas de calidad.

### Changed
- Versión incrementada a 0.72.0.

## [0.71.0] - 2026-12-22

### Added
- Endpoints `GET /datasets/{id}/validation/history.csv` y `GET /datasets/{id}/validation/history.html` para exportación del historial de validaciones de esquema en formatos CSV tabular y HTML visual.
- El CSV aplana métricas clave (puntuación, readiness, scores por dimensión, conteos de blockers/warnings) de cada validación sucesiva junto con timestamp, origen de datos y de reglas.
- El HTML genera una tabla comparativa que facilita la revisión de la evolución de la calidad del esquema entre reanálisis.
- Prueba de integración `test_validation_history_export_endpoints` que verifica la generación correcta de ambos formatos tras múltiples validaciones.

### Changed
- Versión incrementada a 0.71.0.

## [0.70.0] - 2026-12-21

### Added
- Endpoints `GET /datasets/{id}/impact/history.csv` y `GET /datasets/{id}/impact/history.html` para exportación del historial de comparaciones de impacto en formatos CSV tabular y HTML visual.
- El CSV aplana métricas clave (filas, issues, severidad) de cada aplicación sucesiva junto con timestamp, pasos del plan y sobrescrituras.
- El HTML genera una tabla comparativa que facilita la revisión de la evolución de las métricas entre aplicaciones.
- Prueba de integración `test_impact_history_export_endpoints` que verifica la generación correcta de ambos formatos tras múltiples aplicaciones.

### Changed
- Versión incrementada a 0.70.0.

## [0.69.0] - 2026-12-20

### Added
- Persistencia automática del historial de validaciones de esquema en `report["validation_history"]` al ejecutar reanálisis con `validate_schema` o `custom_rules`. Cada entrada incluye timestamp UTC, origen de los datos, origen de las reglas y el resultado completo de la evaluación.
- Endpoint `GET /datasets/{id}/validation/history` que expone el historial completo de validaciones de esquema para consulta y comparación temporal.
- Prueba de integración `test_validation_history_endpoint` que verifica el registro de múltiples validaciones y la recuperación del historial.

### Changed
- El endpoint de reanálisis registra las evaluaciones de esquema en el historial cuando se solicita validación.
- Versión incrementada a 0.69.0.

## [0.68.0] - 2026-12-19

### Added
- Endpoint `GET /datasets/{id}/impact/history` que expone el historial de métricas de impacto registradas en cada aplicación sucesiva del plan de limpieza.
- Registro automático de cada aplicación en `report["impact_history"]`, incluyendo timestamp, sobrescrituras aplicadas y métricas de impacto.
- Prueba de integración que verifica la acumulación del historial tras múltiples aplicaciones con distintos parámetros.

### Changed
- El endpoint de aplicación del plan ahora mantiene el historial de impactos para permitir comparaciones entre estrategias sucesivas.
- Versión incrementada a 0.68.0.
