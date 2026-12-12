<p align="center">
  <img src="https://img.shields.io/badge/Power%20BI-Report-E50914?style=for-the-badge&labelColor=141414" alt="Power BI">
  <img src="https://img.shields.io/badge/DAX-28%20measures-E50914?style=for-the-badge&labelColor=141414" alt="DAX">
  <img src="https://img.shields.io/badge/Python-pandas%20ETL-3776AB?style=for-the-badge&logo=python&logoColor=white&labelColor=141414" alt="Python">
  <img src="https://img.shields.io/badge/Model-star%20schema%20%2B%20bridges-F5F5F1?style=for-the-badge&labelColor=141414" alt="Star schema">
</p>

<h1 align="center">Netflix Content Intelligence</h1>

<p align="center">
  <b>What is in the Netflix catalog, where it comes from and when it arrives: 7,787 titles analyzed in Power BI.</b><br>
  <sub>Python cleaning · star schema with bridge tables for multi-value fields · 28 DAX measures · 2-page report · choropleth map, weekday × month heatmap and data-backed findings</sub>
</p>

<p align="center">
  <a href="#-key-findings">Findings</a> ·
  <a href="#-dashboard">Dashboard</a> ·
  <a href="#-data-model">Data model</a> ·
  <a href="#-data-preparation">Data preparation</a> ·
  <a href="#-run-it">Run it</a> ·
  <a href="docs/Guia_de_construccion_PowerBI.md">Build guide (ES)</a>
</p>

> [!NOTE]
> Independent portfolio project, not affiliated with Netflix. The Netflix name is used only to describe the dataset. The Netflix logo is not used.

---

## 🔎 Key findings

| | Finding |
|---|---|
| **29%** | of titles are added on a **Friday** (2,287), almost twice as many as on Thursday (1,147), the next busiest day. |
| **27%** | of titles land on the **1st day of the month**. December has the most additions (833) and February the fewest (472). |
| **55%** | of titles with a known country are **not from the US**, even though the US leads with 3,297 titles, followed by India with 990. |
| **92% vs 74%** | India's titles are mostly **movies** (915 of 990), while South Korea's are mostly **series** (157 of 212). |
| **91%** | of the catalog was added between 2017 and 2020, and 70% of all titles were released in 2015 or later. |
| **67%** | of series have a **single season**. Movies run 99 minutes on average, and 19% are longer than 2 hours. |
| **45%** | of the catalog targets adults (TV-MA, R, NC-17). TV-MA is the most common rating, with 2,863 titles. |

Every figure above is produced by the scripts and measures in this repo.

## 📊 Dashboard

> [!IMPORTANT]
> The images below are the **design reference**, rendered in Python from the real data. Screenshots of the finished Power BI report and the `.pbix` file will be added to `assets/screenshots/`.

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="assets/design/pagina1_resumen.png" alt="Overview page">
      <p><b>1 · Overview</b><br><sub>KPI cards, titles by rating, choropleth map by producing country, movies vs series donut, weekday × month heatmap, titles by release year and key findings.</sub></p>
    </td>
    <td width="50%" valign="top">
      <img src="assets/design/pagina2_contenido_talento.png" alt="Content and talent page">
      <p><b>2 · Content & talent</b><br><sub>Top genres, movie length distribution, format by country, top directors and actors, and the time between release and arrival on Netflix.</sub></p>
    </td>
  </tr>
</table>

## 🧩 Data model

The source stores several values in one cell ("United States, India"). Counting those as-is would create fake countries and genres, so each multi-value field is split into a **bridge table**:

```
dim_country ─1:*─ bridge_title_country ─*:1─┐
dim_genre   ─1:*─ bridge_title_genre    ─*:1─┤
dim_director─1:*─ bridge_title_director ─*:1─┼─ fact_titles ─*:1─ dim_calendar
dim_actor   ─1:*─ bridge_title_actor    ─*:1─┘
```

| Table | Rows | Description |
|---|---:|---|
| `fact_titles` | 7,787 | One row per title: type, rating, audience, release year, date added, minutes or seasons |
| `bridge_title_country` | – | Title ↔ country (118 values, including "Desconocido") |
| `bridge_title_genre` | – | Title ↔ genre (42) |
| `bridge_title_director` | – | Title ↔ director (4,478) |
| `bridge_title_actor` | – | Title ↔ actor (32,881) |
| `dim_calendar` | 5,114 | 2008–2021, with month and weekday in Spanish |

Fact ↔ bridge relationships use **both-direction filtering**, so selecting a genre or a country filters every KPI.

## 🛠 Data preparation

[`scripts/build_model.py`](scripts/build_model.py) turns the raw CSV into the model:

- Converts `date_added` from text ("August 14, 2020") to a real date. 10 titles have no date.
- Splits `duration` into `duration_min` (movies) and `seasons` (series).
- Groups the 14 ratings into 4 audiences: kids, older kids, teens and adults.
- Computes `years_to_netflix`, the years between release and arrival on Netflix.
- Explodes country, genre, director and cast into bridge tables. Titles with no country are labeled "Desconocido" so they stay visible when filtering.

**Measures** ([`dax/Netflix_Measures.dax`](dax/Netflix_Measures.dax)): KPIs, shares, YoY growth, cumulative catalog, country ranking and the finding measures (`% Añadidos en viernes`, `% Fuera de EE. UU.`, among others).

**Theme** ([`theme/Netflix_Dark.json`](theme/Netflix_Dark.json)): a dark background with the red accent.

## ⚠️ Limitations

- The data ends on **16 Jan 2021**, so 2021 is incomplete.
- A title with several countries or genres counts once in each, which means country totals add up to more than 7,787.
- 2,389 titles have no director and 718 have no cast listed.
- The dataset describes the **catalog**, not viewership: it says nothing about popularity.

## ▶ Run it

```bash
pip install -r requirements.txt
python scripts/build_model.py   # data/raw -> data/model (star schema)
python scripts/mockup.py        # design reference images
```

Then follow the [step-by-step Power BI build guide](docs/Guia_de_construccion_PowerBI.md) (Spanish).

## 📁 Repository structure

```
data/raw/         original dataset
data/model/       cleaned star schema (CSV)
dax/              DAX measures
theme/            Power BI theme
scripts/          Python cleaning and design reference
docs/             build guide (ES)
assets/design/    design reference images
```

## Data source

*Netflix Movies and TV Shows* by Shivam Bansal, published on Kaggle and mirrored by [TidyTuesday (2021-04-20)](https://github.com/rfordatascience/tidytuesday/tree/master/data/2021/2021-04-20).

---

<p align="center"><sub>Built by <b>Stanly Fernández</b> · Industrial engineer · Data & BI · <a href="https://github.com/Stanly06">github.com/Stanly06</a></sub></p>
