# Changelog

Todos los cambios notables de este proyecto se documentan en este archivo.

El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/),
y este proyecto adhiere a [Versionado Semántico](https://semver.org/spec/v2.0.0.html).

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

## [0.67.0] - 2026-12-18

### Added
- Soporte para reglas de validación personalizadas en el endpoint `POST /datasets/{id}/reanalyze` mediante el parámetro `custom_rules` (array JSON). Las reglas reemplazan o complementan las sugeridas automáticamente cuando se solicita validación de esquema.
- Prueba de integración `test_reanalyze_with_custom_rules` que verifica el parsing, la aplicación y el manejo de errores de reglas personalizadas.

### Changed
- Descripción OpenAPI del endpoint de reanálisis actualizada para documentar el nuevo parámetro.
- Versión incrementada a 0.67.0.

## [0.66.0] - 2026-12-17

### Added
- Validación de esquema opcional en el endpoint de reanálisis mediante parámetro `validate_schema`, con inclusión de resultados en el informe y en el HTML.
