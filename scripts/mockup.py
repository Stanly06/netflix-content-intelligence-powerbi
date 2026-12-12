"""Vista previa (mockup) de las 2 páginas del dashboard, dibujada con los datos reales."""
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.patches import FancyBboxPatch
from pathlib import Path

D = Path("data/model")
OUT = Path("assets/design"); OUT.mkdir(parents=True, exist_ok=True)
f = pd.read_csv(D / "fact_titles.csv", parse_dates=["date_added"])
co = pd.read_csv(D / "bridge_title_country.csv")
ge = pd.read_csv(D / "bridge_title_genre.csv")
di = pd.read_csv(D / "bridge_title_director.csv")
ac = pd.read_csv(D / "bridge_title_actor.csv")

BG, CARD, EDGE, RED, DRED, TXT, MUT, GREY = "#141414", "#1F1F1F", "#2B2B2B", "#E50914", "#831010", "#F5F5F1", "#B3B3B3", "#5A5A5A"
CMAP = LinearSegmentedColormap.from_list("nf", ["#2A1A1A", "#5C0A0E", "#B20710", "#E50914", "#FF8A8A"])
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": TXT, "axes.labelcolor": MUT,
                     "xtick.color": MUT, "ytick.color": MUT, "axes.edgecolor": EDGE})
SRC = "Fuente: Netflix Movies and TV Shows (Kaggle / TidyTuesday 2021) · 7,787 títulos añadidos hasta el 16-01-2021 · Vista previa del diseño"

n = f.show_id.nunique(); mov = (f.type == "Movie").sum(); ser = (f.type == "TV Show").sum()
mv = f[f.type == "Movie"]; tv = f[f.type == "TV Show"]
known = co[co.country != "Desconocido"]


def box(fig, x, y, w, h, fc=CARD, ec=EDGE):
    fig.patches.append(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.008",
                                      transform=fig.transFigure, fc=fc, ec=ec, lw=1, zorder=-1))


def fig_base(subtitle, page):
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor=BG)
    fig.patches.append(FancyBboxPatch((0.02, 0.928), 0.005, 0.045, boxstyle="square,pad=0",
                                      transform=fig.transFigure, fc=RED, ec="none", zorder=-1))
    fig.text(0.032, 0.952, "Netflix Content Intelligence", fontsize=22, fontweight="bold")
    fig.text(0.032, 0.928, subtitle, color=MUT, fontsize=11)
    for i, lab in enumerate(["Resumen", "Contenido y talento"]):
        x = 0.70 + i * 0.12
        fig.patches.append(FancyBboxPatch((x, 0.93), 0.105, 0.035, boxstyle="round,pad=0,rounding_size=0.012",
                                          transform=fig.transFigure, fc=RED if i == page else CARD, ec=EDGE, zorder=-1))
        fig.text(x + 0.0525, 0.947, lab, ha="center", va="center", fontsize=11)
    fig.text(0.98, 0.008, SRC, ha="right", fontsize=8.5, color=MUT)
    return fig


def card(fig, rect, title, sub=None):
    x, y, w, h = rect
    box(fig, x, y, w, h)
    fig.text(x + 0.01, y + h - 0.03, title, fontsize=12.5, fontweight="bold")
    if sub:
        fig.text(x + 0.01, y + h - 0.052, sub, fontsize=9.5, color=MUT)


def style(ax, grid_x=False):
    ax.set_facecolor(CARD)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(EDGE); ax.spines["bottom"].set_color(EDGE)
    ax.tick_params(labelsize=9.5, length=0)
    if grid_x:
        ax.grid(axis="x", color=EDGE, lw=.6); ax.set_axisbelow(True)


def kpis(fig, items):
    w = 0.96 / len(items)
    for i, (lab, val, note) in enumerate(items):
        x = 0.02 + i * w
        box(fig, x + 0.004, 0.775, w - 0.008, 0.125)
        fig.text(x + w / 2, 0.872, lab.upper(), ha="center", fontsize=10.5, color=RED, fontweight="bold")
        fig.text(x + w / 2, 0.815, val, ha="center", fontsize=30, fontweight="bold")
        fig.text(x + w / 2, 0.789, note, ha="center", fontsize=9.5, color=MUT)


def insights(fig, rect, title, items):
    x, y, w, h = rect
    card(fig, rect, title)
    step = (h - 0.07) / len(items)
    for i, (big, txt) in enumerate(items):
        yy = y + h - 0.075 - i * step
        fig.text(x + 0.012, yy, big, fontsize=19, fontweight="bold", color=RED, va="top")
        fig.text(x + 0.012, yy - 0.033, txt, fontsize=9.8, va="top", linespacing=1.35)


# =================== Página 1 · Resumen ===================
fig = fig_base("Resumen del catálogo · qué hay, de dónde viene y cuándo llega", 0)
kpis(fig, [
    ("Títulos", f"{n:,}", "en el catálogo"),
    ("Películas", f"{mov:,}", f"{mov/n:.0%} del total"),
    ("Series", f"{ser:,}", f"{ser/n:.0%} del total"),
    ("Países", f"{known.country.nunique()}", "productores"),
    ("Géneros", f"{ge.genre.nunique()}", "categorías"),
    ("Directores", f"{di.director.nunique():,}", "distintos"),
])

# --- Clasificación (rating)
card(fig, (0.02, 0.405, 0.22, 0.35), "Títulos por clasificación", "Top 8 · rojo = público adulto")
ax = fig.add_axes([0.065, 0.425, 0.165, 0.265])
r = f.rating.value_counts().head(8)[::-1]
adult = {"TV-MA", "R", "NC-17"}
style(ax, True); ax.barh(r.index, r.values, color=[RED if k in adult else GREY for k in r.index], height=.7)
for i, v in enumerate(r.values): ax.text(v + 40, i, f"{v:,}", va="center", fontsize=9)
ax.set_xlim(0, r.max() * 1.25); ax.set_xticks([])

# --- Mapa
card(fig, (0.25, 0.405, 0.46, 0.35), "Títulos por país productor", "Escala logarítmica · un título con varios países cuenta en cada uno")
w = gpd.read_file(gpd.datasets.get_path("naturalearth_lowres"))
w = w[w.name != "Antarctica"]
alias = {"United States": "United States of America", "Dominican Republic": "Dominican Rep.", "Czech Republic": "Czechia",
         "Bosnia and Herzegovina": "Bosnia and Herz.", "Soviet Union": None, "West Germany": "Germany", "East Germany": "Germany",
         "Vatican City": None}
cc = known.assign(country=known.country.replace(alias)).dropna().groupby("country").show_id.nunique()
w["n"] = w.name.map(cc)
ax = fig.add_axes([0.255, 0.42, 0.45, 0.28]); ax.set_facecolor(CARD); ax.axis("off")
w.plot(ax=ax, color="#2E2E2E", edgecolor=CARD, linewidth=.3)
w.dropna(subset=["n"]).plot(ax=ax, column="n", cmap=CMAP, norm=LogNorm(1, cc.max()), edgecolor=CARD, linewidth=.3)
for name, lab, dx, dy in [("United States of America", "EE. UU. 3,297", -62, -22), ("India", "India 990", 8, -14),
                          ("United Kingdom", "Reino Unido 723", -48, 14), ("Japan", "Japón 287", 14, 8)]:
    c = w[w.name == name].geometry.iloc[0].representative_point()
    ax.annotate(lab, (c.x, c.y), xytext=(c.x + dx, c.y + dy), fontsize=9, color=TXT,
                arrowprops=dict(arrowstyle="-", color=MUT, lw=.7))
sm = plt.cm.ScalarMappable(cmap=CMAP, norm=LogNorm(1, cc.max()))
cb = fig.colorbar(sm, cax=fig.add_axes([0.60, 0.425, 0.09, 0.008]), orientation="horizontal")
cb.outline.set_visible(False); cb.ax.tick_params(labelsize=8, colors=MUT, length=0)
cb.set_ticks([1, 10, 100, 1000]); cb.set_ticklabels(["1", "10", "100", "1k"])

# --- Dona
card(fig, (0.72, 0.405, 0.26, 0.35), "Películas vs Series")
ax = fig.add_axes([0.725, 0.43, 0.16, 0.26])
ax.pie([mov, ser], colors=[RED, GREY], startangle=90, counterclock=False, wedgeprops=dict(width=.3, edgecolor=CARD, linewidth=2))
ax.text(0, 0.06, f"{n:,}", ha="center", fontsize=21, fontweight="bold"); ax.text(0, -0.2, "títulos", ha="center", color=MUT, fontsize=10.5)
fig.text(0.89, 0.62, "Películas", color=MUT, fontsize=10.5); fig.text(0.89, 0.585, f"{mov:,}", fontsize=17, fontweight="bold", color=RED)
fig.text(0.89, 0.567, f"{mov/n:.1%}", fontsize=10, color=MUT)
fig.text(0.89, 0.51, "Series", color=MUT, fontsize=10.5); fig.text(0.89, 0.475, f"{ser:,}", fontsize=17, fontweight="bold")
fig.text(0.89, 0.457, f"{ser/n:.1%}", fontsize=10, color=MUT)

# --- Mapa de calor día × mes
card(fig, (0.02, 0.03, 0.36, 0.36), "¿Cuándo llegan los títulos?", "Títulos añadidos por día de la semana y mes (2008–2021)")
d = f.dropna(subset=["date_added"])
hm = d.pivot_table(index=d.date_added.dt.dayofweek, columns=d.date_added.dt.month, values="show_id", aggfunc="count").fillna(0)
ax = fig.add_axes([0.05, 0.06, 0.32, 0.25]); ax.set_facecolor(CARD)
ax.imshow(hm.values, cmap=CMAP, aspect="auto")
for i in range(hm.shape[0]):
    for j in range(hm.shape[1]):
        v = int(hm.values[i, j]); ax.text(j, i, v, ha="center", va="center", fontsize=8, color="#141414" if v > 240 else TXT)
ax.set_yticks(range(7)); ax.set_yticklabels(["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"])
ax.set_xticks(range(12)); ax.set_xticklabels(["E", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"])
ax.tick_params(length=0, labelsize=9.5)
for s in ax.spines.values(): s.set_visible(False)
ax.add_patch(plt.Rectangle((-0.5, 3.5), 12, 1, fill=False, ec=TXT, lw=1.2))

# --- Año de estreno
card(fig, (0.39, 0.03, 0.33, 0.36), "Títulos por año de estreno", "Desde 1940 · el catálogo es mayormente reciente")
ry = f.groupby(["release_year", "type"]).size().unstack(fill_value=0).loc[1940:2020]
ax = fig.add_axes([0.42, 0.065, 0.29, 0.25]); style(ax)
ax.fill_between(ry.index, ry["Movie"], color=RED, alpha=.35); ax.plot(ry.index, ry["Movie"], color=RED, lw=2, label="Películas")
ax.fill_between(ry.index, ry["TV Show"], color=TXT, alpha=.12); ax.plot(ry.index, ry["TV Show"], color=TXT, lw=2, label="Series")
ax.legend(frameon=False, fontsize=9.5, loc="upper left")
ax.annotate(f"{(f.release_year>=2015).mean():.0%} se estrenó\nde 2015 en adelante", (2016, 700), xytext=(1975, 500), fontsize=9.5,
            arrowprops=dict(arrowstyle="->", color=MUT))

# --- Hallazgos
fri = (d.date_added.dt.dayofweek == 4).mean()
day1 = (d.date_added.dt.day == 1).mean()
insights(fig, (0.73, 0.03, 0.25, 0.36), "Hallazgos clave", [
    (f"{fri:.0%}", f"de los títulos llega un viernes:\n{(d.date_added.dt.dayofweek==4).sum():,}, casi el doble que el jueves (1,147)."),
    (f"{day1:.0%}", "se añade el día 1 del mes. Diciembre\nes el mes con más altas (833)."),
    (f"{1-len(set(co[co.country=='United States'].show_id))/known.show_id.nunique():.0%}", "de los títulos con país conocido\nno es de EE. UU.: el catálogo es global."),
])
fig.savefig(OUT / "pagina1_resumen.png", facecolor=BG)
plt.close(fig)

# =================== Página 2 · Contenido y talento ===================
fig = fig_base("Contenido y talento · géneros, formatos, directores y actores", 1)
kpis(fig, [
    ("Duración media", f"{mv.duration_min.mean():.0f} min", "por película"),
    ("Películas +2 h", f"{(mv.duration_min>120).mean():.0%}", f"{(mv.duration_min>120).sum():,} títulos"),
    ("Temporadas", f"{tv.seasons.mean():.1f}", "promedio por serie"),
    ("1 temporada", f"{(tv.seasons==1).mean():.0%}", "de las series"),
    ("Actores", f"{ac.actor.nunique():,}", "en el reparto"),
    ("Llega a Netflix", f"{f.years_to_netflix.mean():.1f} años", "después del estreno"),
])

card(fig, (0.02, 0.405, 0.40, 0.35), "Top 10 géneros")
g = ge.genre.value_counts().head(10)[::-1]
ax = fig.add_axes([0.16, 0.425, 0.24, 0.27]); style(ax, True)
ax.barh(g.index, g.values, color=[RED if i >= 7 else DRED for i in range(10)], height=.7)
for i, v in enumerate(g.values): ax.text(v + 25, i, f"{v:,}", va="center", fontsize=9)
ax.set_xlim(0, g.max() * 1.18); ax.set_xticks([])

card(fig, (0.43, 0.405, 0.30, 0.35), "Duración de las películas", "Minutos · la mayoría dura entre 85 y 120")
ax = fig.add_axes([0.455, 0.44, 0.265, 0.24]); style(ax)
ax.hist(mv.duration_min.dropna().clip(upper=200), bins=40, color=RED, edgecolor=CARD)
ax.axvline(mv.duration_min.mean(), color=TXT, ls="--", lw=1.3)
ax.text(mv.duration_min.mean() + 4, ax.get_ylim()[1] * .88, f"Media {mv.duration_min.mean():.0f} min", fontsize=9.5)

ind = co[co.country == "India"].merge(f[["show_id", "type"]]).type.value_counts()
kor = co[co.country == "South Korea"].merge(f[["show_id", "type"]]).type.value_counts()
insights(fig, (0.74, 0.405, 0.24, 0.35), "Cada país, su formato", [
    (f"{ind['Movie']/ind.sum():.0%}", f"de los títulos de India son películas\n({ind['Movie']:,} de {ind.sum():,})."),
    (f"{kor['TV Show']/kor.sum():.0%}", f"de los títulos de Corea del Sur son\nseries ({kor['TV Show']} de {kor.sum()})."),
])

card(fig, (0.02, 0.03, 0.30, 0.36), "Top 10 directores")
dd = di.director.value_counts().head(10)[::-1]
ax = fig.add_axes([0.14, 0.05, 0.17, 0.27]); style(ax, True); ax.barh(dd.index, dd.values, color=DRED, height=.7)
for i, v in enumerate(dd.values): ax.text(v + .3, i, v, va="center", fontsize=9)
ax.set_xticks([])

card(fig, (0.33, 0.03, 0.30, 0.36), "Top 10 actores", "8 de los 10 son de cine indio; 2, voces de anime japonés")
ax = fig.add_axes([0.45, 0.05, 0.17, 0.26]); style(ax, True); ax.barh(aa := ac.actor.value_counts().head(10)[::-1].index, ac.actor.value_counts().head(10)[::-1].values, color=DRED, height=.7)
for i, v in enumerate(ac.actor.value_counts().head(10)[::-1].values): ax.text(v + .5, i, v, va="center", fontsize=9)
ax.set_xticks([])

card(fig, (0.64, 0.03, 0.34, 0.36), "Del estreno a Netflix", "Años entre el estreno y la llegada al catálogo")
b = pd.cut(f.years_to_netflix.dropna(), [-1, 0, 1, 5, 10, 200], labels=["Mismo año", "1 año", "2–5", "6–10", "+10"]).value_counts().sort_index()
ax = fig.add_axes([0.665, 0.06, 0.30, 0.25]); style(ax)
ax.bar(b.index.astype(str), b.values, color=[RED, RED, DRED, DRED, GREY], width=.65)
for i, v in enumerate(b.values): ax.text(i, v + 40, f"{v/b.sum():.0%}", ha="center", fontsize=10)
ax.set_yticks([])
fig.savefig(OUT / "pagina2_contenido_talento.png", facecolor=BG)
print("top actores", ac.actor.value_counts().head(10).index.tolist())
