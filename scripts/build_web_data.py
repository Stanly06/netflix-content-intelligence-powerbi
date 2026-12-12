"""Genera web/data.js (datos compactos) y web/world.js (mapa) para el dashboard web."""
import json, warnings
warnings.filterwarnings("ignore")
import pandas as pd
import geopandas as gpd
from pathlib import Path

M = Path("data/model"); W = Path("web")
f = pd.read_csv(M / "fact_titles.csv")
br = {k: pd.read_csv(M / f"bridge_title_{k}.csv") for k in ["country", "genre", "director", "actor"]}

dicts, lists = {}, {}
for k, b in br.items():
    vals = sorted(b[k].unique()); idx = {v: i for i, v in enumerate(vals)}
    dicts[k] = vals
    lists[k] = b.assign(i=b[k].map(idx)).groupby("show_id").i.apply(list).to_dict()

ratings = sorted(f.rating.unique()); aud = ["Niños", "Niños mayores", "Adolescentes", "Adultos", "Sin clasificar"]
rows = []
for r in f.itertuples():
    d = None
    if isinstance(r.date_added, str):
        d = int(r.date_added.replace("-", ""))
    rows.append([
        r.title, 0 if r.type == "Movie" else 1, ratings.index(r.rating), aud.index(r.audience), int(r.release_year), d,
        None if pd.isna(r.duration_min) else int(r.duration_min), None if pd.isna(r.seasons) else int(r.seasons),
        lists["country"].get(r.show_id, []), lists["genre"].get(r.show_id, []),
        lists["director"].get(r.show_id, []), lists["actor"].get(r.show_id, []),
    ])
data = {"cols": ["title", "type", "rating", "aud", "ry", "date", "min", "seasons", "c", "g", "d", "a"],
        "ratings": ratings, "aud": aud, "country": dicts["country"], "genre": dicts["genre"],
        "director": dicts["director"], "actor": dicts["actor"], "rows": rows}
(W / "data.js").write_text("window.NF=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf-8")

# Mapa mundial simplificado con nombres iguales a los del dataset
w = gpd.read_file(gpd.datasets.get_path("naturalearth_lowres"))
w = w[w.name != "Antarctica"].copy()
ren = {"United States of America": "United States", "Dominican Rep.": "Dominican Republic", "Czechia": "Czech Republic",
       "Bosnia and Herz.": "Bosnia and Herzegovina", "Central African Rep.": "Central African Republic",
       "Dem. Rep. Congo": "Democratic Republic of the Congo", "S. Sudan": "South Sudan", "eSwatini": "Eswatini"}
w["name"] = w["name"].replace(ren)
w["geometry"] = w.geometry.simplify(0.15, preserve_topology=True)
gj = json.loads(w[["name", "geometry"]].to_json())
for ft in gj["features"]:
    ft.pop("id", None)
txt = json.dumps(gj, separators=(",", ":"))
import re
txt = re.sub(r"(-?\d+\.\d{2})\d+", r"\1", txt)
(W / "world.js").write_text("window.WORLD=" + txt + ";", encoding="utf-8")
missing = sorted(set(dicts["country"]) - set(w.name) - {"Desconocido"})
print("sin polígono:", len(missing), missing[:40])
for p in ["data.js", "world.js"]:
    print(p, round((W / p).stat().st_size / 1024), "KB")
