# Changelog

Todos los cambios notables de este proyecto se documentan en este archivo.

El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/),
y este proyecto adhiere a [Versionado Semántico](https://semver.org/lang/es/).

## [0.81.0] - 2027-01-01

### Added
- Endpoints de validación de reglas de calidad en la API REST:
  - `GET /datasets/{id}/rules`: sugiere reglas automáticamente a partir de nombres y tipos de columnas.
  - `POST /datasets/{id}/validate`: evalúa reglas (sugeridas o personalizadas en el cuerpo JSON) y devuelve la evaluación multidimensional de calidad (completitud, unicidad, consistencia, validez, integridad, coherencia), score, readiness, blockers y warnings.
- Pruebas de integración para los nuevos endpoints de validación.

### Changed
- Versión del paquete actualizada a 0.81.0.
- Documentación de la API y del README actualizada.

## [0.80.0] - 2026-12-31

### Added
- Soporte para sobrescrituras de parámetros del plan en el endpoint `POST /datasets/{id}/apply`.
  El cuerpo JSON acepta una lista de overrides que identifican pasos por índice o por columna/acción
  y fusionan nuevos valores en `params`. El plan efectivo queda registrado en `report.applied.plan`.
- Pruebas de integración para la aplicación del plan con sobrescrituras.

### Changed
- Versión del paquete actualizada a 0.80.0.
- Documentación de la API y del README actualizada para reflejar el nuevo cuerpo opcional del endpoint de aplicación.

## [0.79.0] - 2026-12-30

### Added
- Endpoints de exportación CSV en la API REST: `/datasets/{id}/profile.csv`, `/datasets/{id}/advisor.csv` y `/datasets/{id}/modeling.csv`.
- Pruebas de integración para los nuevos endpoints de exportación.

### Changed
- Versión del paquete actualizada a 0.79.0.

## [0.78.0] - 2026-12-29

### Added
- API REST con FastAPI que expone carga de datasets, listado, obtención de informe JSON y HTML, aplicación del plan de limpieza y descarga del CSV limpio.
- Pruebas de integración para los endpoints principales de la API.

### Changed
- Versión del paquete actualizada a 0.78.0.

## [0.77.0] - 2026-12-28

### Added
- Exportación de resultados de modelado en formatos CSV y HTML.

## [Unreleased]

### Planned
- Soporte para conectores a bases de datos relacionales.
- Ampliación de la familia de modelos (gradient boosting, etc.).
- Interfaz web interactiva.
