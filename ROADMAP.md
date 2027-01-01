# Roadmap — DataClean AI

Estado del desarrollo del sistema de perfilado, calidad, limpieza y modelado de datos tabulares.

## Completado

- [x] Carga de formatos tabulares (CSV, Excel, Parquet) con preservación de tipos.
- [x] Perfilado de columnas y detección de issues de calidad.
- [x] Construcción y aplicación de plan de limpieza ejecutable (duplicados, constantes, IDs, imputación, clipping IQR configurable, escalado, codificación).
- [x] Detección automática de variable objetivo y tipo de tarea.
- [x] Comparación de modelos baseline vs. lineales y árboles de profundidad limitada, con importancias.
- [x] Asesor de estrategias de modelado (incluyendo evaluación de clustering con métricas de estabilidad).
- [x] Informe HTML autocontenido.
- [x] Persistencia aislada por usuario con snapshot Parquet.
- [x] CLI completa con flags de configuración del plan.
- [x] Exportaciones CSV/HTML de perfil, advisor y resultados de modelado.
- [x] API REST básica (carga, consulta, aplicación de plan, descarga).
- [x] Endpoints adicionales de exportación (perfil.csv, advisor.csv, modeling.csv) integrados en la API.
- [x] Soporte para sobrescrituras de parámetros del plan en el endpoint de aplicación.

## En curso / Próximos

- [x] Validación de esquema y reglas de calidad avanzadas expuestas en la API.
- [ ] Conectores a bases de datos (SQLAlchemy).
- [ ] Modelos adicionales (XGBoost, Random Forest completo).
- [ ] Interfaz web (frontend estático o SPA ligera).
- [ ] Empaquetado y publicación en PyPI.
- [ ] Cobertura de pruebas > 90 % y CI en GitHub Actions.

Última actualización: 2027-01-01
