"""Limpia netflix_titles.csv y genera un modelo estrella para Power BI."""
import pandas as pd
from pathlib import Path

RAW = Path("data/raw/netflix_titles.csv")
OUT = Path("data/model")
OUT.mkdir(parents=True, exist_ok=True)

d = pd.read_csv(RAW)
for c in ["type", "title", "director", "cast", "country", "date_added", "rating", "duration", "listed_in"]:
    d[c] = d[c].astype("string").str.strip()

# Fechas
d["description"] = d["description"].str.replace(r"\s+", " ", regex=True).str.strip()
d["date_added"] = pd.to_datetime(d["date_added"], format="%B %d, %Y", errors="coerce")

# Duración separada en minutos (películas) y temporadas (series)
num = d["duration"].str.extract(r"(\d+)")[0].astype("Int64")
d["duration_min"] = num.where(d["type"] == "Movie")
d["seasons"] = num.where(d["type"] == "TV Show")
d["duration_bin"] = (d["duration_min"] // 10 * 10).clip(upper=200).astype("Int64")

# Clasificación -> público
audience = {
    "TV-Y": "Niños", "TV-Y7": "Niños", "TV-Y7-FV": "Niños", "TV-G": "Niños", "G": "Niños",
    "PG": "Niños mayores", "TV-PG": "Niños mayores",
    "PG-13": "Adolescentes", "TV-14": "Adolescentes",
    "R": "Adultos", "TV-MA": "Adultos", "NC-17": "Adultos",
    "NR": "Sin clasificar", "UR": "Sin clasificar",
}
d["rating"] = d["rating"].fillna("Sin clasificar")
d["audience"] = d["rating"].map(audience).fillna("Sin clasificar")

d["year_added"] = d["date_added"].dt.year.astype("Int64")
d["years_to_netflix"] = (d["year_added"] - d["release_year"]).astype("Int64")
d.loc[d["years_to_netflix"] < 0, "years_to_netflix"] = pd.NA  # errores de origen
d["type_es"] = d["type"].map({"Movie": "Película", "TV Show": "Serie"})

fact = d[["show_id", "title", "type", "type_es", "rating", "audience", "release_year",
          "date_added", "year_added", "years_to_netflix", "duration_min", "duration_bin", "seasons", "description"]]
fact.to_csv(OUT / "fact_titles.csv", index=False, date_format="%Y-%m-%d")


def explode(col, name):
    s = d[["show_id", col]].dropna()
    s = s.assign(**{name: s[col].str.split(",")}).explode(name)
    s[name] = s[name].str.strip()
    s = s[s[name] != ""][["show_id", name]].drop_duplicates()
    return s


countries = explode("country", "country")
genres = explode("listed_in", "genre")
directors = explode("director", "director")
cast = explode("cast", "actor")

# Títulos sin país -> "Desconocido" para no perderlos en el mapa/filtros
missing = d.loc[d["country"].isna(), ["show_id"]].assign(country="Desconocido")
countries = pd.concat([countries, missing])

for df, name in [(countries, "country"), (genres, "genre"), (directors, "director"), (cast, "actor")]:
    df.to_csv(OUT / f"bridge_title_{name}.csv", index=False)
    pd.DataFrame({name: sorted(df[name].unique())}).to_csv(OUT / f"dim_{name}.csv", index=False)

# Calendario
cal = pd.DataFrame({"date": pd.date_range("2008-01-01", "2021-12-31")})
cal["year"] = cal.date.dt.year
cal["month_num"] = cal.date.dt.month
meses = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
cal["month"] = cal.month_num.map(lambda m: meses[m - 1])
cal["year_month"] = cal.date.dt.strftime("%Y-%m")
dias = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
cal["weekday_num"] = cal.date.dt.dayofweek + 1
cal["weekday"] = cal.weekday_num.map(lambda d: dias[d - 1])
cal["day"] = cal.date.dt.day
cal.to_csv(OUT / "dim_calendar.csv", index=False, date_format="%Y-%m-%d")

print("fact", len(fact), "| países", countries.country.nunique(), "| géneros", genres.genre.nunique(),
      "| directores", directors.director.nunique(), "| actores", cast.actor.nunique())
print(d.type.value_counts().to_dict())
print("fecha sin dato", d.date_added.isna().sum(), "| rango", d.date_added.min(), d.date_added.max())
print("top países", countries[countries.country != "Desconocido"].country.value_counts().head(8).to_dict())
print("top géneros", genres.genre.value_counts().head(8).to_dict())
print("audiencia", d.audience.value_counts().to_dict())
print("añadidos por año", d.year_added.value_counts().sort_index().to_dict())
print("duración media películas", round(d.duration_min.mean(), 1), "| mediana años a Netflix", d.years_to_netflix.median())
print("series 1 temporada %", round((d.seasons == 1).sum() / (d.type == "TV Show").sum() * 100, 1))
