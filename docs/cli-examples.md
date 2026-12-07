# Ejemplos de uso de la CLI

La interfaz de línea de comandos permite analizar datasets tabulares y generar informes JSON con perfil, calidad, plan de limpieza, detección de objetivo, comparación de modelos y asesor de estrategias.

## Ejemplo básico

```bash
python -m dataclean.cli examples/sample.csv
```

## Con remuestreos bootstrap personalizados

```bash
python -m dataclean.cli examples/sample.csv --bootstrap-resamples 30 --out informe.json
```

## Aplicando el plan y guardando el CSV limpio

```bash
python -m dataclean.cli examples/sample.csv --apply --cleaned limpio.csv --target objetivo
```

## Con opciones de preprocesamiento

```bash
python -m dataclean.cli datos.csv \
  --scale-numeric \
  --encode-categorical onehot \
  --drop-low-variance-threshold 0.01 \
  --importance-threshold 0.01 \
  --bootstrap-resamples 40
```

## Ejemplos de la API: aplicación del plan con sobrescrituras combinadas

El endpoint `POST /datasets/{dataset_id}/apply` admite múltiples parámetros de sobrescritura en una sola llamada. Ejemplo con imputación, escalado, codificación y umbrales:

```bash
curl -X POST "http://localhost:8000/datasets/DATASET_ID/apply?user_id=anonymous&impute_numeric=median&impute_categorical=mode&scale_numeric=true&encode_categorical=onehot&onehot_drop_first=true&drop_low_variance_threshold=0.01&drop_high_correlation_threshold=0.95"
```

Tras la aplicación, los datos limpios pueden descargarse desde `GET /datasets/DATASET_ID/cleaned.csv`.

## Ayuda completa

```bash
python -m dataclean.cli --help
```
