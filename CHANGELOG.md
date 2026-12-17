# Changelog

Todos los cambios notables de este proyecto se documentan en este archivo.

El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/),
y este proyecto adhiere a [Versionado Semántico](https://semver.org/lang/es/).

## [Unreleased]

## [0.66.0] - 2026-12-17

### Añadido
- Parámetro opcional `validate_schema` en el endpoint `POST /datasets/{dataset_id}/reanalyze`.
- Cuando es verdadero, se generan reglas de validación sugeridas automáticamente y se evalúa la calidad multidimensional del DataFrame analizado mediante `assess_quality`.
- Inclusión del resultado de validación en el informe persistido y en la respuesta del endpoint.
- Sección "Validación de esquema" en el informe HTML cuando la validación ha sido ejecutada, con puntuación, dimensiones, bloqueadores, advertencias y resultados de reglas.
- Prueba de integración `test_reanalyze_with_schema_validation` que verifica la presencia de la validación en la respuesta y en el HTML.

### Cambiado
- Actualización de la versión a 0.66.0.
- Descripción OpenAPI del endpoint de reanálisis actualizada para documentar la validación de esquema opcional.

## [0.65.0] - 2026-12-16

### Añadido
- Bandera `recalculated` en las métricas de impacto cuando se recalculan dinámicamente mediante `recalculate_impact=True` en el endpoint de reanálisis.
- Indicador visual diferenciado en la sección de impacto del informe HTML (badge "Recalculado" y nota explicativa) cuando las métricas after y delta han sido actualizadas tras reanálisis sobre datos limpios.
- Ampliación de la prueba de integración `test_reanalyze_recalculates_impact_on_cleaned` para verificar la bandera y el contenido diferenciado en el HTML.

### Cambiado
- Actualización de la versión a 0.65.0.
