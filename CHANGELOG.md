## [0.76.0] - 2026-12-27

### Added
- Endpoints `GET /datasets/{id}/profile.csv` y `GET /datasets/{id}/profile.html` para exportación y visualización del perfil estadístico de columnas (reimplementados tras restauración parcial de api.py).
- El CSV incluye nombre, tipo, clase, conteos de faltantes y únicos, porcentajes y estadísticas numéricas (mín, máx, media, mediana, desviación estándar) cuando aplica.
- El HTML genera una tabla comparativa autocontenida con el perfil de cada columna y un resumen del dataset.
- Prueba de integración `test_profile_export_endpoints` que verifica ambos formatos tras la carga de un dataset.

### Changed
- Versión incrementada a 0.76.0.

## [0.75.0] - 2026-12-26

### Added
- Endpoints `GET /datasets/{id}/advisor.csv` y `GET /datasets/{id}/advisor.html` para exportación y visualización de las recomendaciones del asesor de modelado.
- El CSV aplana estrategia, viabilidad de clustering, conteos, recomendaciones numeradas y métricas de clustering (excluyendo labels).
- El HTML presenta estrategia, justificación, lista de recomendaciones y tabla de métricas de clustering cuando existen.
- Prueba de integración `test_advisor_export_endpoints` que verifica ambos formatos tras la carga de un dataset.
- Restauración de `dataclean/api.py` (eliminado temporalmente en commit previo por corrupción).

### Changed
- Versión incrementada a 0.75.0.

# Changelog

Todos los cambios notables de este proyecto se documentan en este archivo.

El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/),
y este proyecto adhiere a [Versionado Semántico](https://semver.org/spec/v2.0.0.html).

## [0.74.0] - 2026-12-25

### Added
- Endpoints `GET /datasets/{id}/profile.csv` y `GET /datasets/{id}/profile.html` para exportación y visualización del perfil estadístico de columnas.
- El CSV incluye nombre, tipo, clase, conteos de faltantes y únicos, porcentajes y estadísticas numéricas (mín, máx, media, mediana, desviación estándar) cuando aplica.
- El HTML genera una tabla comparativa autocontenida con el perfil de cada columna para facilitar la revisión visual.
- Prueba de integración `test_profile_export_endpoints` que verifica la generación correcta de ambos formatos tras la carga de un dataset.

### Changed
- Versión incrementada a 0.74.0.

## [0.73.0] - 2026-12-24

### Added
- Endpoints `GET /datasets/{id}/plan.csv` y `GET /datasets/{id}/plan.html` para exportación y visualización del plan de limpieza generado.
- El CSV incluye índice, columna, acción, justificación y parámetros serializados en JSON.
- El HTML genera una tabla comparativa con los pasos del plan para facilitar la revisión visual.
- Prueba de integración `test_plan_export_endpoints` que verifica la generación correcta de ambos formatos tras la carga de un dataset.

### Changed
- Versión incrementada a 0.73.0.
