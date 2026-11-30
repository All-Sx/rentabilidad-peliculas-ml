# ¿El pasado predice el presente? Rentabilidad de películas con validación temporal

Proyecto semestral de *Introducción a las Aplicaciones de Machine Learning y Deep Learning* (Universidad del Bío-Bío).

Se busca predecir, **solo con información disponible antes del estreno**, si una película será rentable
(recaudación ≥ 2 × presupuesto). El foco es la forma de evaluar: un modelo entrenado con películas de
1980–2014 se prueba con las de 2015–2019 y con las de 2021–2024 (pospandemia), y se compara con el
split aleatorio habitual.

## Contenido

| Archivo | Qué es |
|---|---|
| `preparar_datos.py` | Limpieza del dataset original (paso 1). Se ejecuta una sola vez, en local. |
| `datos/peliculas_limpias.csv` | Resultado de la limpieza: 8.224 películas. Es lo que lee el notebook. |
| `proyecto.ipynb` | Notebook para Google Colab: variables y análisis exploratorio (paso 2). [Abrir en Colab](https://colab.research.google.com/github/All-Sx/rentabilidad-peliculas-ml/blob/main/proyecto.ipynb) |

## Reproducir la limpieza

1. Descargar `TMDB_all_movies.csv` desde Kaggle:
   <https://www.kaggle.com/datasets/alanvourch/tmdb-movies-daily-updates>
2. Ejecutar (requiere `pandas`):

   ```bash
   python preparar_datos.py ruta/a/TMDB_all_movies.csv
   ```

El dataset de Kaggle se actualiza a diario, así que una descarga posterior puede dar unas pocas películas
de diferencia. El CSV incluido corresponde a la descarga del 15-10-2026.

## Usar los datos en Google Colab

```python
import pandas as pd
URL = "https://raw.githubusercontent.com/All-Sx/rentabilidad-peliculas-ml/main/datos/peliculas_limpias.csv"
df = pd.read_csv(URL)
```

## Fuentes y licencias

- Datos: *TMDB Movies Dataset 2026 (Daily Updates)*, Alan Vourc'h, Kaggle, licencia
  [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0). `datos/peliculas_limpias.csv` es un extracto
  filtrado y con columnas renombradas.
- Los datos provienen de [TMDB](https://www.themoviedb.org/). Este proyecto usa datos de la API de TMDB,
  pero no está respaldado ni certificado por TMDB.
- IPC: U.S. Bureau of Labor Statistics, CPI-U (serie CUUR0000SA0), promedios anuales.
