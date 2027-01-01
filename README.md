# DataClean AI

Sistema para el perfilado, evaluación de calidad, generación y aplicación de planes de limpieza, detección de objetivo, comparación de modelos simples y asesoramiento de estrategias sobre datasets tabulares.

## Instalación

```bash
pip install -r requirements.txt
```

## Uso por línea de comandos

```bash
python -m dataclean.cli datos.csv --out informe.json --apply --cleaned limpio.csv
```

Véase `docs/cli-examples.md` para más ejemplos.

## API REST

Iniciar el servidor:

```bash
uvicorn dataclean.api:app --reload
```

Documentación interactiva disponible en `/docs`.

### Endpoints principales

- `POST /datasets` — carga y análisis de un archivo tabular.
- `GET /datasets` — listado de datasets del usuario.
- `GET /datasets/{id}` — registro completo con informe.
- `GET /datasets/{id}/report.html` — informe HTML.
- `GET /datasets/{id}/profile.csv` — perfil de columnas en CSV.
- `GET /datasets/{id}/advisor.csv` — recomendaciones del asesor en CSV.
- `GET /datasets/{id}/modeling.csv` — métricas de modelado en CSV.
- `POST /datasets/{id}/apply` — aplicación del plan de limpieza (acepta sobrescrituras de parámetros en el cuerpo JSON).
- `GET /datasets/{id}/rules` — sugerencia automática de reglas de calidad.
- `POST /datasets/{id}/validate` — evaluación de reglas de calidad (sugeridas o personalizadas) con score multidimensional.
- `GET /datasets/{id}/cleaned.csv` — descarga del resultado limpio.
- `DELETE /datasets/{id}` — eliminación.

## Estructura del paquete

- `dataclean.profile` / `quality` — perfilado e issues.
- `dataclean.plan` — construcción y aplicación del plan.
- `dataclean.target` / `models` / `advisor` — objetivo, comparación y asesor.
- `dataclean.report` — renderizado HTML.
- `dataclean.store` — persistencia por usuario.
- `dataclean.api` — API FastAPI.
- `dataclean.cli` — interfaz de línea de comandos.

Versión actual: 0.81.0
