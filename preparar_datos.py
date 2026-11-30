"""Paso 1 del proyecto: limpieza del dataset de películas de TMDB.

Uso (una sola vez, en local):
    python preparar_datos.py ruta/a/TMDB_all_movies.csv

Lee el CSV completo de Kaggle (~800 MB, 1,26 millones de películas), aplica los
filtros de limpieza en orden y guarda datos/peliculas_limpias.csv, que es el
archivo liviano que lee el notebook en Google Colab.

Dataset original: "TMDB Movies Dataset 2026 (Daily Updates)" de Alan Vourc'h,
Kaggle, licencia Apache 2.0:
https://www.kaggle.com/datasets/alanvourch/tmdb-movies-daily-updates
"""
import sys
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Parámetros de la limpieza
# ---------------------------------------------------------------------------
UMBRAL_USD = 1_000_000         # presupuesto y recaudación mínimos (filtra errores de digitación)
ANIO_MIN, ANIO_MAX = 1980, 2024
ANIO_EXCLUIDO = 2020           # pandemia: salas cerradas
DURACION_MIN = 40              # minutos; solo largometrajes
ANIO_BASE_IPC = 2024           # los presupuestos se expresan en dólares de 2024

SALIDA = Path(__file__).parent / "datos" / "peliculas_limpias.csv"

# IPC de EE. UU. (CPI-U, todos los ítems, promedio de ciudades, sin ajuste estacional,
# serie CUUR0000SA0), promedio anual de los 12 meses.
# Fuente: U.S. Bureau of Labor Statistics, https://www.bls.gov/cpi/ (API pública, nov. 2026).
IPC = {
    1980: 82.408, 1981: 90.925, 1982: 96.500, 1983: 99.600, 1984: 103.883,
    1985: 107.567, 1986: 109.608, 1987: 113.625, 1988: 118.258, 1989: 123.967,
    1990: 130.658, 1991: 136.192, 1992: 140.317, 1993: 144.458, 1994: 148.225,
    1995: 152.383, 1996: 156.850, 1997: 160.517, 1998: 163.008, 1999: 166.575,
    2000: 172.200, 2001: 177.067, 2002: 179.875, 2003: 183.958, 2004: 188.883,
    2005: 195.292, 2006: 201.592, 2007: 207.342, 2008: 215.303, 2009: 214.537,
    2010: 218.056, 2011: 224.939, 2012: 229.594, 2013: 232.957, 2014: 236.736,
    2015: 237.017, 2016: 240.007, 2017: 245.120, 2018: 251.107, 2019: 255.657,
    2020: 258.811, 2021: 270.970, 2022: 292.655, 2023: 304.702, 2024: 313.689,
}

# Solo las columnas que se usan. Se dejan fuera las que existen recién después
# del estreno (vote_average, vote_count, popularity, imdb_rating, imdb_votes):
# usarlas sería fuga de datos. La recaudación se conserva solo para crear la etiqueta.
COLUMNAS = [
    "id", "title", "status", "release_date", "budget", "revenue", "runtime", "imdb_id",
    "original_language", "genres", "production_companies", "production_countries",
    "certification_us",
]


def filtrar(df, pasos):
    """Aplica los filtros en orden y anota cuántas películas elimina cada uno."""
    registro = [("Dataset completo", 0, len(df))]
    for nombre, condicion in pasos:
        antes = len(df)
        df = df[condicion(df)]
        registro.append((nombre, antes - len(df), len(df)))
    tabla = pd.DataFrame(registro, columns=["Filtro", "Eliminadas", "Quedan"])
    return df, tabla


def main(ruta_csv):
    df = pd.read_csv(ruta_csv, usecols=COLUMNAS, low_memory=False)
    df["fecha"] = pd.to_datetime(df["release_date"], format="%Y-%m-%d", errors="coerce")
    df["anio"] = df["fecha"].dt.year

    pasos = [
        # Las no estrenadas no tienen recaudación real.
        ("Estrenada (status = Released)", lambda d: d["status"] == "Released"),
        # Sin fecha no se puede ubicar la película en un bloque temporal.
        ("Fecha de estreno válida", lambda d: d["fecha"].notna()),
        # En TMDB, 0 significa "no registrado", no "costó cero".
        ("Presupuesto y recaudación > 0", lambda d: (d["budget"] > 0) & (d["revenue"] > 0)),
        # 2025-2026 todavía acumulan recaudación; 2020 es el año de la pandemia.
        (f"Años {ANIO_MIN}-{ANIO_MAX} sin {ANIO_EXCLUIDO}",
         lambda d: d["anio"].between(ANIO_MIN, ANIO_MAX) & (d["anio"] != ANIO_EXCLUIDO)),
        ("Sin id duplicado", lambda d: ~d["id"].duplicated()),
        ("Sin imdb_id duplicado", lambda d: d["imdb_id"].isna() | ~d["imdb_id"].duplicated()),
        # El mismo monto copiado en ambos campos es un dato de relleno.
        ("Presupuesto distinto de recaudación", lambda d: d["budget"] != d["revenue"]),
        # Elimina presupuestos anotados "en millones" (budget = 5) y otros errores.
        (f"Presupuesto y recaudación >= {UMBRAL_USD:,} USD",
         lambda d: (d["budget"] >= UMBRAL_USD) & (d["revenue"] >= UMBRAL_USD)),
        (f"Duración >= {DURACION_MIN} min", lambda d: d["runtime"] >= DURACION_MIN),
        # Las películas para TV no tienen taquilla.
        ("Sin género TV Movie", lambda d: ~d["genres"].fillna("").str.contains("TV Movie")),
        # Montos exactos y redondos con un ratio enorme (p. ej. 1 M -> 100 M): inventados.
        ("Sin montos inventados",
         lambda d: ~((d["budget"] % 1_000_000 == 0)
                     & (d["revenue"] % 10_000_000 == 0)
                     & (d["revenue"] / d["budget"] >= 10))),
        ("Con géneros informados", lambda d: d["genres"].notna()),
    ]
    df, tabla = filtrar(df, pasos)

    # Etiqueta: rentable si recauda al menos el doble de su presupuesto
    # (el marketing y la distribución cuestan aproximadamente lo mismo que el rodaje).
    rentable = (df["revenue"] >= 2 * df["budget"]).astype(int)

    # Presupuesto en dólares de 2024, para que la inflación no parezca un cambio en los datos.
    presupuesto_real = df["budget"] * IPC[ANIO_BASE_IPC] / df["anio"].map(IPC)

    limpio = pd.DataFrame({
        "id": df["id"].astype(int),
        "titulo": df["title"],
        "fecha_estreno": df["fecha"].dt.strftime("%Y-%m-%d"),
        "anio": df["anio"].astype(int),
        "mes": df["fecha"].dt.month.astype(int),
        "presupuesto": df["budget"].astype(int),
        "presupuesto_real": presupuesto_real.round().astype(int),
        "recaudacion": df["revenue"].astype(int),
        "rentable": rentable,
        "duracion": df["runtime"].astype(int),
        "idioma_original": df["original_language"],
        "generos": df["genres"],
        # Vacíos: sin productora o país informado, y sin clasificación de EE. UU.
        # (esta última es casi siempre una película no estadounidense).
        "productoras": df["production_companies"].fillna(""),
        "paises": df["production_countries"].fillna(""),
        "clasificacion": df["certification_us"].fillna("Sin clasificación"),
    }).sort_values(["fecha_estreno", "id"])

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    limpio.to_csv(SALIDA, index=False)

    print("Filtros aplicados:")
    print(tabla.to_string(index=False))

    bloque = pd.cut(limpio["anio"], [ANIO_MIN - 1, 2014, 2019, ANIO_MAX],
                    labels=["1980-2014", "2015-2019", "2021-2024"])
    resumen = limpio.groupby(bloque, observed=True)["rentable"].agg(
        peliculas="size", rentables="mean")
    resumen["rentables"] = (100 * resumen["rentables"]).round(1)
    print("\nPelículas y % de rentables por bloque:")
    print(resumen.to_string())
    print(f"\nGuardado: {SALIDA} ({len(limpio)} películas, "
          f"{SALIDA.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Uso: python preparar_datos.py ruta/a/TMDB_all_movies.csv")
    main(sys.argv[1])
