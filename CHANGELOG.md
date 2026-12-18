# Changelog

Todos los cambios notables de este proyecto se documentan en este archivo.

El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/),
y este proyecto adhiere a [Versionado Semántico](https://semver.org/spec/v2.0.0.html).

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
