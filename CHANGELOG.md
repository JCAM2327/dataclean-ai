# Changelog

Todos los cambios notables de este proyecto se documentan en este archivo.

El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/),
y este proyecto adhiere a [Versionado Semántico](https://semver.org/lang/es/).

## [Unreleased]

### Documentado
- Revisión del estado del repositorio al 2026-12-02: no se identificaron ítems pendientes en el ROADMAP.
- Propuesta de siguiente ítem: exposición de parámetros opcionales en el endpoint de aplicación de plan para sobrescritura selectiva de estrategias de limpieza.

## [0.52.0] - 2026-12-01

### Añadido
- Endpoint `POST /datasets/{id}/apply` que aplica de forma explícita el plan de limpieza almacenado en el informe del dataset.
- Persistencia automática de los datos limpios (`cleaned.csv` y `cleaned.parquet`) mediante `DatasetStore.update` al ejecutar el endpoint.
- Actualización del registro del dataset marcando `applied=True`.
- Cobertura de pruebas en `tests/test_api.py` que verifica la aplicación del plan, la generación del archivo limpio y la descarga posterior.

### Cambiado
- Actualización de la versión a 0.52.0.
- Documentación del nuevo endpoint en `README.md`.

## [0.51.0] - 2026-11-30

### Añadido
- Persistencia automática del informe HTML autocontenido en el directorio del dataset (`report.html`) mediante `DatasetStore.persist_html_report`.
- Endpoint `GET /datasets/{id}/report.html/download` que genera, persiste y devuelve el informe como archivo adjunto descargable.
- Endpoint `GET /datasets/{id}/cleaned.csv` para la descarga de datos limpios cuando el plan de limpieza ha sido aplicado y el archivo `cleaned.csv` existe.
- Cobertura de pruebas para los nuevos endpoints de exportación en `tests/test_api.py`.

### Cambiado
- El endpoint existente de informe HTML ahora también actualiza la persistencia del archivo.
- Actualización de la versión a 0.51.0.

## [0.50.0] - 2026-11-29

### Añadido
- Autenticación opcional por API key (header `X-API-Key`) en los endpoints protegidos de la API cuando `DATACLEAN_API_KEY` está configurada.
- Dependencia `require_api_key` que rechaza solicitudes con clave ausente o incorrecta (HTTP 401).
- Ampliación de la cobertura de pruebas en `tests/test_api.py`: archivo vacío, archivo inválido, dataset no encontrado, aislamiento por usuario y escenarios de autenticación (clave ausente, incorrecta y correcta).

### Cambiado
- Actualización de la versión a 0.50.0.

## [0.49.0] - 2026-11-28

### Añadido
- Pruebas de integración end-to-end para la CLI en `tests/test_cli.py`.
- Cobertura de análisis básico, generación de informe JSON, aplicación del plan con CSV limpio, ayuda y manejo de archivo inválido.
- Verificación de la presencia de secciones clave (profile, issues, plan, target, modeling, advisor, summary) y del parámetro bootstrap.

### Cambiado
- Actualización de la versión a 0.49.0.

## [0.48.0] - 2026-11-27

### Añadido
- Implementación funcional de la API FastAPI en `dataclean/api.py` con documentación OpenAPI enriquecida (tags, summaries, descriptions, parámetros).
- Endpoints: `GET /health`, `POST /datasets` (carga y análisis), `GET /datasets/{id}`, `GET /datasets/{id}/report.html`.
- Documentación de ejemplos de uso de la CLI en `docs/cli-examples.md`.
- Ampliación del `README.md` con instrucciones de instalación, ejemplos y arranque de la API.
- Pruebas básicas de la API en `tests/test_api.py`.

### Cambiado
- Actualización de la versión a 0.48.0.

## [0.47.0] - 2026-11-26

### Añadido
- Intervalos de confianza bootstrap (percentil 95%) para las métricas de clustering adicionales: inercia, Davies-Bouldin y Calinski-Harabasz, además de la silueta existente.
- Campos en `clustering_results`: medias, desviaciones estándar y límites de IC para cada métrica bootstrap.
- Actualización de la versión a 0.47.0.

### Cambiado
- El texto de recomendación del asesor incluye el IC95% de la silueta cuando está disponible.

## [0.46.0] - 2026-11-25

### Añadido
- Exposición del parámetro `--bootstrap-resamples` en la CLI para configurar el número de remuestreos bootstrap en el asesor de estrategias de modelado.
- Integración del asesor (`suggest_modeling_strategy`) en el flujo de análisis de la CLI, incluyendo los resultados de clustering y recomendaciones en el informe JSON.
- Actualización de la versión a 0.46.0.

### Cambiado
- El informe generado por la CLI ahora incluye la clave `advisor` con la sugerencia de estrategia.

## [0.45.0] - 2026-11-24

### Añadido
- Parámetro de query opcional `bootstrap_resamples` en el endpoint `POST /datasets`.
- Sincronización de versiones y documentación.
