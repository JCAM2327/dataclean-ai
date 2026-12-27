# ROADMAP

## Completadas

- [x] Exportación del perfil de columnas en formatos adicionales (CSV, HTML) — reimplementación (2026-12-27)
- [x] Exportación del asesor de modelado en formatos adicionales (CSV, HTML) (2026-12-26)
- [x] Exportación del perfil de columnas en formatos adicionales (CSV, HTML) (2026-12-25)
- [x] Exportación del plan de limpieza en formatos adicionales (CSV, HTML) (2026-12-24)
- [x] Exportación de issues de calidad detectados en formatos adicionales (CSV, HTML) (2026-12-23)
- [x] Exportación de historial de validaciones de esquema en formatos adicionales (CSV, HTML) (2026-12-22)
- [x] Exportación de comparaciones de impacto en formatos adicionales (CSV, HTML) (2026-12-21)
- [x] Persistencia y consulta de historial de validaciones de esquema (2026-12-20)
- [x] Endpoint para comparar métricas de impacto históricas entre aplicaciones sucesivas del plan de limpieza (2026-12-19)
- [x] Soporte para reglas de validación personalizadas definidas por el usuario en el endpoint de reanálisis `POST /datasets/{id}/reanalyze` mediante parámetro `custom_rules` (2026-12-18)
- [x] Validación de esquema opcional en el endpoint de reanálisis `POST /datasets/{id}/reanalyze` mediante parámetro `validate_schema`, con inclusión en informe y HTML (2026-12-17)
- [x] Diferenciación de métricas de impacto recalculadas en el informe HTML mediante bandera y nota visual (2026-12-16)
- [x] Recálculo dinámico opcional de métricas de impacto al reanalizar sobre datos limpios mediante parámetro `recalculate_impact` en `POST /datasets/{id}/reanalyze` (2026-12-15)
- [x] Preservación de métricas de impacto en el endpoint de reanálisis `POST /datasets/{id}/reanalyze` (2026-12-14)
- [x] Endpoint POST /datasets/{id}/reanalyze para reejecutar análisis completo sobre datos limpios u originales con parámetros opcionales (2026-12-13)
- [x] Endpoint GET /datasets/{id}/impact.csv para exportación de métricas de impacto en formato CSV (2026-12-12)
- [x] Endpoint GET /datasets/{id}/impact para exportación estructurada de métricas de impacto de la limpieza (2026-12-11)
- [x] Adición de métricas de impacto del plan de limpieza en el informe HTML (comparación antes/después de issues, filas, columnas y estadísticas relevantes) (2026-12-10)
- [x] Endpoint de reanálisis posterior a la limpieza con parámetros opcionales de objetivo y remuestreos bootstrap (2026-12-08)
- [x] Documentación de ejemplos de uso combinado de sobrescrituras en `docs/cli-examples.md` y aclaración en descripción OpenAPI del endpoint de aplicación (2026-12-07)
- [x] Ampliación de cobertura de pruebas de integración para escenarios de sobrescritura combinados en el endpoint de aplicación del plan (2026-12-06)
- [x] Consolidación de la documentación OpenAPI de todos los parámetros de sobrescritura del endpoint de aplicación del plan de limpieza (2026-12-05)
- [x] Exposición de parámetros opcionales en POST /datasets/{id}/apply para sobrescribir selectivamente estrategias de limpieza al aplicar el plan (escalado numérico, codificación categórica, umbrales de baja varianza y alta correlación) (2026-12-04)
- [x] Exposición de parámetros opcionales en POST /datasets/{id}/apply para sobrescribir selectivamente estrategias de limpieza al aplicar el plan (imputación, multiplicador IQR, etc.) (2026-12-03)
- [x] Exposición de un endpoint para aplicar el plan de limpieza y generar datos limpios de forma explícita (2026-12-01)
- [x] Mejoras en la persistencia y exportación de informes (2026-11-30)
- [x] Fase 41: Ampliación de cobertura de pruebas de la API y escenarios de autenticación (2026-11-29)
- [x] Fase 40: Pruebas de integración end-to-end para la CLI (2026-11-28)
- [x] Fase 39: Mejoras en la documentación de la API (OpenAPI) y ejemplos de uso de la CLI (2026-11-27)
- [x] Fase 38: Intervalos de confianza bootstrap para métricas de clustering adicionales (inercia, Davies-Bouldin, Calinski-Harabasz) (2026-11-26)
- [x] Fase 37: Exposición del parámetro de remuestreos bootstrap en la CLI e integración del asesor en el flujo CLI (2026-11-25)
- [x] Fase 36: Exposición completa del parámetro de remuestreos bootstrap en la API (2026-11-24)
- [x] Fase 35: Configuración del número de remuestreos bootstrap en el asesor (2026-11-23)
- [x] Fase 34: Evaluación bootstrap de la estabilidad de la silueta (2026-11-22)
- [x] Fases anteriores: perfilado, calidad, planes de limpieza, detección de objetivo, comparación de modelos, API FastAPI, informes HTML, asesor de modelado, métricas de clustering, etc.

## En progreso / Siguiente

- Ninguno identificado.

## Pendientes

- Ninguno identificado en este momento. Considerar extensiones como integración con sistemas de monitoreo o exportación de resultados de EDA/modelos en formatos adicionales.
