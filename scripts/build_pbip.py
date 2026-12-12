"""Genera el proyecto de Power BI (PBIP: TMDL + PBIR) a partir de data/model y dax.

Los datos se cargan desde el repositorio de GitHub (parámetro pRutaDatos), así el
proyecto abre en cualquier computadora sin cambiar rutas.
"""
import json, shutil, uuid, hashlib
from pathlib import Path

NAME = "Netflix_Content_Intelligence"
ROOT = Path(".")
SM = ROOT / f"{NAME}.SemanticModel"
RP = ROOT / f"{NAME}.Report"
BASE_THEME = Path(__file__).with_name("Fluent2-CY26SU10.json")
DATA_URL = "https://raw.githubusercontent.com/Stanly06/netflix-content-intelligence-powerbi/main/data/model/"

for p in (SM, RP):
    if p.exists():
        shutil.rmtree(p)


def uid(seed):  # identificadores estables entre ejecuciones
    return str(uuid.UUID(hashlib.md5(seed.encode()).hexdigest()))


def hid(seed):
    return hashlib.md5(seed.encode()).hexdigest()[:20]


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def wjson(path, obj):
    write(path, json.dumps(obj, indent=2, ensure_ascii=False))


# =====================================================================
# Modelo semántico (TMDL)
# =====================================================================
wjson(SM / ".platform", {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
    "metadata": {"type": "SemanticModel", "displayName": NAME},
    "config": {"version": "2.0", "logicalId": uid("sm")}})
wjson(SM / "definition.pbism", {"version": "4.2", "settings": {}})
write(SM / "definition/database.tmdl", "database\n\tcompatibilityLevel: 1606\n\n")

# tabla: (nombre, archivo, [(columna, tipo, extras)], oculta)
S, I, D = "string", "int64", "dateTime"
TABLES = [
    ("fact_titles", [("show_id", S, {"hidden": True}), ("title", S, {}), ("type", S, {"hidden": True}), ("type_es", S, {}),
                     ("rating", S, {}), ("audience", S, {}), ("release_year", I, {}), ("date_added", D, {}),
                     ("year_added", I, {}), ("years_to_netflix", I, {}), ("duration_min", I, {}), ("duration_bin", I, {}),
                     ("seasons", I, {}), ("description", S, {})]),
    ("dim_country", [("country", S, {"dataCategory": "Country"})]),
    ("dim_genre", [("genre", S, {})]),
    ("dim_director", [("director", S, {})]),
    ("dim_actor", [("actor", S, {})]),
    ("bridge_title_country", [("show_id", S, {"hidden": True}), ("country", S, {"hidden": True})]),
    ("bridge_title_genre", [("show_id", S, {"hidden": True}), ("genre", S, {"hidden": True})]),
    ("bridge_title_director", [("show_id", S, {"hidden": True}), ("director", S, {"hidden": True})]),
    ("bridge_title_actor", [("show_id", S, {"hidden": True}), ("actor", S, {"hidden": True})]),
    ("dim_calendar", [("date", D, {"key": True, "hidden": True}), ("year", I, {}), ("month_num", I, {"hidden": True}),
                      ("month", S, {"sortBy": "month_num"}), ("year_month", S, {}), ("weekday_num", I, {"hidden": True}),
                      ("weekday", S, {"sortBy": "weekday_num"}), ("day", I, {})]),
]
MTYPE = {S: "type text", I: "Int64.Type", D: "type date"}


def table_tmdl(name, cols):
    hidden_tbl = name.startswith("bridge_")
    out = [f"table {name}", f"\tlineageTag: {uid('t'+name)}"]
    if name == "dim_calendar":
        out.append("\tdataCategory: Time")
    out.append("")
    for c, t, x in cols:
        out.append(f"\tcolumn {c}")
        out.append(f"\t\tdataType: {t}")
        if x.get("hidden") or hidden_tbl:
            out.append("\t\tisHidden")
        if x.get("key"):
            out.append("\t\tisKey")
        if t == D:
            out.append("\t\tformatString: dd/mm/yyyy")
        elif t == I:
            out.append("\t\tformatString: 0")
        if "dataCategory" in x:
            out.append(f"\t\tdataCategory: {x['dataCategory']}")
        out.append(f"\t\tlineageTag: {uid('c'+name+c)}")
        out.append("\t\tsummarizeBy: none")
        out.append(f"\t\tsourceColumn: {c}")
        if "sortBy" in x:
            out.append(f"\t\tsortByColumn: {x['sortBy']}")
        if t == D:
            out += ["", "\t\tannotation UnderlyingDateTimeDataType = Date"]
        out.append("")
    nullable = [c for c, t, _ in cols if t != S]
    types = ", ".join("{" + f'"{c}", {MTYPE[t]}' + "}" for c, t, _ in cols)
    nulls = ", ".join(f'"{c}"' for c in nullable)
    m = [
        "let",
        f'\tOrigen = Csv.Document(Web.Contents(pRutaDatos & "{name}.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
        "\tEncabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),",
    ]
    last = "Encabezados"
    if nullable:
        m.append(f"\tVaciosANulo = Table.ReplaceValue(Encabezados, \"\", null, Replacer.ReplaceValue, {{{nulls}}}),")
        last = "VaciosANulo"
    m += [f'\tTipos = Table.TransformColumnTypes({last}, {{{types}}}, "en-US")', "in", "\tTipos"]
    out += [f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource ="]
    out += ["\t\t\t\t" + line for line in m]
    out += ["", "\tannotation PBI_ResultType = Table", ""]
    return "\n".join(out)


for name, cols in TABLES:
    write(SM / f"definition/tables/{name}.tmdl", table_tmdl(name, cols))

# ---------------- medidas ----------------
# (carpeta, nombre, expresión, formato, descripción)
MEAS = [
    ("01 Base", "Total Títulos", "DISTINCTCOUNT ( fact_titles[show_id] )", "#,0", "Títulos únicos en el contexto actual."),
    ("01 Base", "Películas", 'CALCULATE ( [Total Títulos], fact_titles[type] = "Movie" )', "#,0", ""),
    ("01 Base", "Series", 'CALCULATE ( [Total Títulos], fact_titles[type] = "TV Show" )', "#,0", ""),
    ("01 Base", "% Películas", "DIVIDE ( [Películas], [Total Títulos] )", "0.0%", ""),
    ("01 Base", "% Series", "DIVIDE ( [Series], [Total Títulos] )", "0.0%", ""),
    ("01 Base", "Países", 'CALCULATE ( DISTINCTCOUNT ( bridge_title_country[country] ), bridge_title_country[country] <> "Desconocido" )', "#,0", "Países productores, sin contar Desconocido."),
    ("01 Base", "Géneros", "DISTINCTCOUNT ( bridge_title_genre[genre] )", "#,0", ""),
    ("01 Base", "Directores", "DISTINCTCOUNT ( bridge_title_director[director] )", "#,0", ""),
    ("01 Base", "Actores", "DISTINCTCOUNT ( bridge_title_actor[actor] )", "#,0", ""),
    ("02 Contenido", "Duración media películas (min)", "AVERAGE ( fact_titles[duration_min] )", "0", ""),
    ("02 Contenido", "Películas de más de 2 h", "CALCULATE ( [Películas], fact_titles[duration_min] > 120 )", "#,0", ""),
    ("02 Contenido", "% Películas de más de 2 h", "DIVIDE ( [Películas de más de 2 h], [Películas] )", "0%", ""),
    ("02 Contenido", "Temporadas promedio", "AVERAGE ( fact_titles[seasons] )", "0.0", ""),
    ("02 Contenido", "% Series de 1 temporada", "DIVIDE ( CALCULATE ( [Series], fact_titles[seasons] = 1 ), [Series] )", "0%", ""),
    ("02 Contenido", "% Contenido adulto", 'DIVIDE ( CALCULATE ( [Total Títulos], fact_titles[audience] = "Adultos" ), [Total Títulos] )', "0%", ""),
    ("02 Contenido", "Años promedio hasta Netflix", "AVERAGE ( fact_titles[years_to_netflix] )", '0.0', "Años entre el estreno y la llegada a Netflix."),
    ("02 Contenido", "% Estrenados desde 2015", "DIVIDE ( CALCULATE ( [Total Títulos], fact_titles[release_year] >= 2015 ), [Total Títulos] )", "0%", ""),
    ("03 Tiempo", "Títulos añadidos", "CALCULATE ( [Total Títulos], NOT ISBLANK ( fact_titles[date_added] ) )", "#,0", "Títulos con fecha de alta; se filtra con dim_calendar."),
    ("03 Tiempo", "Títulos añadidos año anterior", "CALCULATE ( [Títulos añadidos], SAMEPERIODLASTYEAR ( dim_calendar[date] ) )", "#,0", ""),
    ("03 Tiempo", "Crecimiento YoY %", "DIVIDE ( [Títulos añadidos] - [Títulos añadidos año anterior], [Títulos añadidos año anterior] )", "0.0%", ""),
    ("03 Tiempo", "Catálogo acumulado", "CALCULATE ( [Títulos añadidos], FILTER ( ALL ( dim_calendar[date] ), dim_calendar[date] <= MAX ( dim_calendar[date] ) ) )", "#,0", ""),
    ("04 Hallazgos", "% Añadidos en viernes", "DIVIDE ( CALCULATE ( [Títulos añadidos], dim_calendar[weekday_num] = 5 ), [Títulos añadidos] )", "0%", ""),
    ("04 Hallazgos", "% Añadidos el día 1", "DIVIDE ( CALCULATE ( [Títulos añadidos], dim_calendar[day] = 1 ), [Títulos añadidos] )", "0%", ""),
    ("04 Hallazgos", "% Fuera de EE. UU.",
     'VAR ConPais = CALCULATE ( DISTINCTCOUNT ( bridge_title_country[show_id] ), bridge_title_country[country] <> "Desconocido" )\n'
     'VAR DeEEUU = CALCULATE ( DISTINCTCOUNT ( bridge_title_country[show_id] ), bridge_title_country[country] = "United States" )\n'
     "RETURN DIVIDE ( ConPais - DeEEUU, ConPais )", "0%", "Títulos con país conocido que no incluyen a EE. UU."),
    ("05 Top N", "Títulos Top 10 País", "IF ( RANKX ( ALLSELECTED ( dim_country[country] ), [Total Títulos], , DESC, DENSE ) <= 10, [Total Títulos] )", "#,0", ""),
    ("05 Top N", "Títulos Top 10 Género", "IF ( RANKX ( ALLSELECTED ( dim_genre[genre] ), [Total Títulos], , DESC, DENSE ) <= 10, [Total Títulos] )", "#,0", ""),
    ("05 Top N", "Títulos Top 10 Director", "IF ( RANKX ( ALLSELECTED ( dim_director[director] ), [Total Títulos], , DESC, SKIP ) <= 10, [Total Títulos] )", "#,0", ""),
    ("05 Top N", "Títulos Top 10 Actor", "IF ( RANKX ( ALLSELECTED ( dim_actor[actor] ), [Total Títulos], , DESC, SKIP ) <= 10, [Total Títulos] )", "#,0", ""),
    ("06 Textos", "Subtítulo filtros", 'IF ( ISFILTERED ( fact_titles ) || ISCROSSFILTERED ( fact_titles ), "con los filtros", "en el catálogo" )', "", ""),
]
mt = ["table _Measures", f"\tlineageTag: {uid('tm')}", ""]
for folder, n, e, fmt, desc in MEAS:
    q = "'" + n.replace("'", "''") + "'"
    if desc:
        mt.append(f"\t/// {desc}")
    if "\n" in e:
        mt.append(f"\tmeasure {q} =")
        mt += ["\t\t\t" + line for line in e.split("\n")]
    else:
        mt.append(f"\tmeasure {q} = {e}")
    if fmt:
        mt.append(f"\t\tformatString: {fmt}")
    mt += [f"\t\tdisplayFolder: {folder}", f"\t\tlineageTag: {uid('m'+n)}", ""]
mt += ["\tpartition _Measures = m", "\t\tmode: import", "\t\tsource =",
       '\t\t\t\tlet', '\t\t\t\t\tOrigen = #table(type table [Medidas = text], {})', '\t\t\t\tin', '\t\t\t\t\tOrigen', "",
       "\tannotation PBI_ResultType = Table", ""]
# columna fantasma requerida por la partición
mt.insert(3, "\tcolumn Medidas\n\t\tdataType: string\n\t\tisHidden\n\t\tlineageTag: " + uid("cmed") +
          "\n\t\tsummarizeBy: none\n\t\tsourceColumn: Medidas\n")
write(SM / "definition/tables/_Measures.tmdl", "\n".join(mt))

write(SM / "definition/expressions.tmdl",
      f'expression pRutaDatos = "{DATA_URL}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
      f"\tlineageTag: {uid('param')}\n\n\tannotation PBI_ResultType = Text\n\n")

rels = []
for k in ["country", "genre", "director", "actor"]:
    rels.append(f"relationship {uid('rb'+k)}\n\tcrossFilteringBehavior: bothDirections\n"
                f"\tfromColumn: bridge_title_{k}.show_id\n\ttoColumn: fact_titles.show_id\n")
    rels.append(f"relationship {uid('rd'+k)}\n\tfromColumn: bridge_title_{k}.{k}\n\ttoColumn: dim_{k}.{k}\n")
rels.append(f"relationship {uid('rcal')}\n\tfromColumn: fact_titles.date_added\n\ttoColumn: dim_calendar.date\n")
write(SM / "definition/relationships.tmdl", "\n".join(rels))

names = ["_Measures"] + [t for t, _ in TABLES]
write(SM / "definition/model.tmdl", "\n".join([
    "model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3", "\tsourceQueryCulture: en-US",
    "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
    "annotation __PBI_TimeIntelligenceEnabled = 0", "",
    "annotation PBI_QueryOrder = " + json.dumps(["pRutaDatos"] + names, ensure_ascii=False), "",
] + [f"ref table {n}" for n in names] + [""]))

# =====================================================================
# Reporte (PBIR)
# =====================================================================
RED, TXT, MUT, CARD = "#E50914", "#F5F5F1", "#A3A3A3", "#1F1F1F"
VSCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.14.0/schema.json"


def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, (int, float)):
        s = f"{v}D"
    else:
        s = "'" + v + "'"
    return {"expr": {"Literal": {"Value": s}}}


def color(c):
    return {"solid": {"color": lit(c)}}


def col(table, c, display=None):
    p = {"field": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": c}},
         "queryRef": f"{table}.{c}", "nativeQueryRef": c, "active": True}
    if display:
        p["displayName"] = display
    return p


def mea(m, display=None):
    p = {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": m}},
         "queryRef": f"_Measures.{m}", "nativeQueryRef": m}
    if display:
        p["displayName"] = display
    return p


def title(text, show=True, fc=TXT, size=12):
    t = {"show": lit(show)}
    if show:
        t.update({"text": lit(text), "fontColor": color(fc), "fontSize": lit(size), "bold": lit(True)})
    return {"title": [{"properties": t}]}


def visual(page, key, vtype, x, y, w, h, query=None, objects=None, vco=None, sort=None, z=1000):
    v = {"visualType": vtype}
    if query:
        v["query"] = {"queryState": query}
        if sort:
            v["query"]["sortDefinition"] = {"sort": [{"field": sort["field"], "direction": "Descending"}]}
    if objects:
        v["objects"] = objects
    v["visualContainerObjects"] = vco or {}
    v["drillFilterOtherVisuals"] = True
    name = hid(page + key)
    wjson(RP / f"definition/pages/{page}/visuals/{name}/visual.json", {
        "$schema": VSCHEMA, "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z}, "visual": v})


def labels(size=10, fc=TXT):
    return {"labels": [{"properties": {"show": lit(True), "color": color(fc), "fontSize": lit(size)}}]}


def bar_fill(c):
    return {"dataPoint": [{"properties": {"fill": color(c)}}]}


def header(page, sub):
    visual(page, "hdr", "textbox", 24, 10, 1200, 76, objects={"general": [{"properties": {"paragraphs": [
        {"textRuns": [{"value": "Netflix Content Intelligence", "textStyle": {"fontWeight": "bold", "fontSize": "24pt", "color": TXT}}]},
        {"textRuns": [{"value": sub, "textStyle": {"fontSize": "10pt", "color": MUT}}]}]}}]},
        vco={"title": [{"properties": {"show": lit(False)}}], "background": [{"properties": {"show": lit(False)}}]}, z=100)


def nav(page, active):
    for i, (label, target) in enumerate([("Resumen", P1), ("Contenido y talento", P2)]):
        on = target == active
        visual(page, "nav" + str(i), "actionButton", 1500 + i * 206, 24, 196, 44, objects={
            "icon": [{"properties": {"show": lit(False)}}],
            "text": [{"properties": {"show": lit(True)}}, {"properties": {"text": lit(label), "fontColor": color(TXT), "fontSize": lit(11)}, "selector": {"id": "default"}}],
            "fill": [{"properties": {"show": lit(True)}}, {"properties": {"fillColor": color(RED if on else CARD), "transparency": lit(0)}, "selector": {"id": "default"}}],
            "outline": [{"properties": {"show": lit(True)}}, {"properties": {"lineColor": color(RED if on else "#3A3A3A"), "weight": lit(1)}, "selector": {"id": "default"}}]},
            vco={"visualLink": [{"properties": {"show": lit(True), "type": lit("PageNavigation"), "navigationSection": lit(target)}}],
                 "title": [{"properties": {"show": lit(False)}}], "background": [{"properties": {"show": lit(False)}}],
                 "border": [{"properties": {"show": lit(False)}}]}, z=200 + i)


def slicers(page):
    for i, (t, c, label) in enumerate([("fact_titles", "type_es", "Tipo"), ("fact_titles", "audience", "Público"),
                                        ("dim_calendar", "year", "Año en que se añadió")]):
        visual(page, "sl" + c, "slicer", 24 + i * 316, 92, 300, 70, query={"Values": {"projections": [col(t, c, label)]}},
               objects={"data": [{"properties": {"mode": lit("Dropdown")}}], "header": [{"properties": {"show": lit(False)}}]},
               vco=title(label, fc=MUT, size=10), z=300 + i)
    visual(page, "hint", "textbox", 990, 100, 900, 50, objects={"general": [{"properties": {"paragraphs": [
        {"textRuns": [{"value": "Haz clic en cualquier gráfico (país, celda, barra o segmento) y todo el reporte se filtra. Ctrl + clic para elegir varios.",
                       "textStyle": {"fontSize": "10pt", "color": MUT}}]}]}}]},
           vco={"title": [{"properties": {"show": lit(False)}}], "background": [{"properties": {"show": lit(False)}}]}, z=350)


def kpis(page, items):
    w = 298
    for i, (m, label) in enumerate(items):
        visual(page, "k" + m, "card", 24 + i * (w + 16), 176, w, 116, query={"Values": {"projections": [mea(m, label)]}},
               objects={"labels": [{"properties": {"fontSize": lit(30), "color": color(TXT)}}],
                        "categoryLabels": [{"properties": {"show": lit(False)}}]},
               vco=title(label.upper(), fc=RED, size=11), z=400 + i)


P1, P2 = hid("page1"), hid("page2")

# ------------------- Página 1 · Resumen -------------------
header(P1, "Resumen del catálogo · 7,787 títulos añadidos hasta el 16-01-2021 · qué hay, de dónde viene y cuándo llega")
nav(P1, P1); slicers(P1)
kpis(P1, [("Total Títulos", "Títulos"), ("Películas", "Películas"), ("Series", "Series"),
          ("Países", "Países"), ("Géneros", "Géneros"), ("Directores", "Directores")])
visual(P1, "rating", "clusteredBarChart", 24, 308, 440, 360,
       query={"Category": {"projections": [col("fact_titles", "rating", "Clasificación")]},
              "Y": {"projections": [mea("Total Títulos", "Títulos")]}},
       sort=mea("Total Títulos"), objects={**labels(), **bar_fill(RED)}, vco=title("Títulos por clasificación"), z=500)
visual(P1, "map", "filledMap", 480, 308, 880, 360,
       query={"Category": {"projections": [col("dim_country", "country", "País")]},
              "Y": {"projections": [mea("Total Títulos", "Títulos")]}},
       objects={"dataPoint": [{"properties": {"fill": {"solid": {"color": {"expr": {"FillRule": {
           "Input": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": "Total Títulos"}},
           "FillRule": {"linearGradient2": {"min": {"color": {"Literal": {"Value": "'#4A1012'"}}},
                                             "max": {"color": {"Literal": {"Value": "'#FF6B6B'"}}},
                                             "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}}}}},
           "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]},
       vco=title("Títulos por país productor · clic en un país"), z=510)
visual(P1, "donut", "donutChart", 1376, 308, 520, 360,
       query={"Category": {"projections": [col("fact_titles", "type_es", "Tipo")]},
              "Y": {"projections": [mea("Total Títulos", "Títulos")]}},
       objects={"legend": [{"properties": {"show": lit(True), "position": lit("Bottom"), "labelColor": color(TXT)}}],
                "labels": [{"properties": {"show": lit(True), "labelStyle": lit("Percent of total"), "color": color(TXT)}}]},
       vco=title("Películas vs Series"), z=520)
visual(P1, "heat", "pivotTable", 24, 684, 720, 372,
       query={"Rows": {"projections": [col("dim_calendar", "weekday", "Día")]},
              "Columns": {"projections": [col("dim_calendar", "month", "Mes")]},
              "Values": {"projections": [mea("Títulos añadidos", "Títulos añadidos")]}},
       objects={"values": [{"properties": {"backColor": {"solid": {"color": {"expr": {"FillRule": {
           "Input": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": "Títulos añadidos"}},
           "FillRule": {"linearGradient2": {"min": {"color": {"Literal": {"Value": "'#2A1A1A'"}}},
                                             "max": {"color": {"Literal": {"Value": "'#E50914'"}}},
                                             "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}}}},
           "fontColor": color(TXT)}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": "_Measures.Títulos añadidos"}},
           {"properties": {"fontSize": lit(11)}}],
           "subTotals": [{"properties": {"rowSubtotals": lit(False), "columnSubtotals": lit(False)}}],
           "columnHeaders": [{"properties": {"fontSize": lit(11)}}], "rowHeaders": [{"properties": {"fontSize": lit(11)}}]},
       vco=title("¿Cuándo llegan los títulos? · día de la semana × mes"), z=530)
visual(P1, "years", "clusteredColumnChart", 760, 684, 640, 372,
       query={"Category": {"projections": [col("dim_calendar", "year", "Año")]},
              "Y": {"projections": [mea("Títulos añadidos", "Títulos añadidos")]}},
       objects={**labels(9), **bar_fill(RED)}, vco=title("Títulos añadidos por año"), z=540)
for i, (m, label) in enumerate([("% Añadidos en viernes", "Llegan un viernes"),
                                ("% Añadidos el día 1", "Se añaden el día 1 del mes"),
                                ("% Fuera de EE. UU.", "Títulos con país conocido que no son de EE. UU.")]):
    visual(P1, "ins" + str(i), "card", 1416, 684 + i * 128, 480, 116, query={"Values": {"projections": [mea(m, label)]}},
           objects={"labels": [{"properties": {"fontSize": lit(30), "color": color(RED)}}],
                    "categoryLabels": [{"properties": {"show": lit(False)}}]},
           vco=title(label, fc=TXT, size=11), z=550 + i)

# ------------------- Página 2 · Contenido y talento -------------------
header(P2, "Contenido y talento · géneros, formatos, directores y actores")
nav(P2, P2); slicers(P2)
kpis(P2, [("Duración media películas (min)", "Duración media (min)"), ("% Películas de más de 2 h", "Películas +2 h"),
          ("Temporadas promedio", "Temporadas promedio"), ("% Series de 1 temporada", "Series de 1 temporada"),
          ("Actores", "Actores"), ("Años promedio hasta Netflix", "Llega a Netflix")])
visual(P2, "genre", "clusteredBarChart", 24, 308, 620, 360,
       query={"Category": {"projections": [col("dim_genre", "genre", "Género")]},
              "Y": {"projections": [mea("Títulos Top 10 Género", "Títulos")]}},
       sort=mea("Títulos Top 10 Género"), objects={**labels(), **bar_fill(RED)}, vco=title("Top 10 géneros"), z=500)
visual(P2, "dur", "clusteredColumnChart", 660, 308, 620, 360,
       query={"Category": {"projections": [col("fact_titles", "duration_bin", "Minutos (tramos de 10)")]},
              "Y": {"projections": [mea("Películas", "Películas")]}},
       objects=bar_fill(RED), vco=title("Duración de las películas · minutos"), z=510)
visual(P2, "rel", "lineChart", 1296, 308, 600, 360,
       query={"Category": {"projections": [col("fact_titles", "release_year", "Año de estreno")]},
              "Series": {"projections": [col("fact_titles", "type_es", "Tipo")]},
              "Y": {"projections": [mea("Total Títulos", "Títulos")]}},
       objects={"legend": [{"properties": {"show": lit(True), "position": lit("Top"), "labelColor": color(TXT)}}]},
       vco=title("Títulos por año de estreno"), z=520)
visual(P2, "dir", "clusteredBarChart", 24, 684, 440, 372,
       query={"Category": {"projections": [col("dim_director", "director", "Director")]},
              "Y": {"projections": [mea("Títulos Top 10 Director", "Títulos")]}},
       sort=mea("Títulos Top 10 Director"), objects={**labels(), **bar_fill("#B20710")}, vco=title("Top 10 directores"), z=530)
visual(P2, "act", "clusteredBarChart", 480, 684, 440, 372,
       query={"Category": {"projections": [col("dim_actor", "actor", "Actor")]},
              "Y": {"projections": [mea("Títulos Top 10 Actor", "Títulos")]}},
       sort=mea("Títulos Top 10 Actor"), objects={**labels(), **bar_fill("#B20710")}, vco=title("Top 10 actores"), z=540)
visual(P2, "tbl", "tableEx", 936, 684, 960, 372,
       query={"Values": {"projections": [col("fact_titles", "title", "Título"), col("fact_titles", "type_es", "Tipo"),
                                         col("fact_titles", "release_year", "Estreno"), col("fact_titles", "date_added", "Añadido"),
                                         col("fact_titles", "rating", "Clasificación")]}},
       vco=title("Títulos (según los filtros)"), z=550)

# ------------------- páginas, reporte y tema -------------------
PSCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
for pid, disp in [(P1, "Resumen"), (P2, "Contenido y talento")]:
    wjson(RP / f"definition/pages/{pid}/page.json", {"$schema": PSCHEMA, "name": pid, "displayName": disp,
          "displayOption": "FitToPage", "height": 1080, "width": 1920,
          "objects": {"background": [{"properties": {"color": color("#141414"), "transparency": lit(0)}}],
                      "outspace": [{"properties": {"color": color("#141414")}}]}})
wjson(RP / "definition/pages/pages.json", {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
    "pageOrder": [P1, P2], "activePageName": P1})
wjson(RP / "definition/version.json", {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
    "version": "2.0.0"})
theme_name = "Netflix_Dark.json"
shutil.copy(ROOT / "theme/Netflix_Dark.json", (RP / "StaticResources/RegisteredResources").mkdir(parents=True, exist_ok=True) or RP / "StaticResources/RegisteredResources" / theme_name)
(RP / "StaticResources/SharedResources/BaseThemes").mkdir(parents=True, exist_ok=True)
shutil.copy(BASE_THEME, RP / "StaticResources/SharedResources/BaseThemes/Fluent2-CY26SU10.json")
ver = {"visual": "2.14.0", "report": "3.4.0", "page": "2.3.1"}
wjson(RP / "definition/report.json", {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json",
    "themeCollection": {"baseTheme": {"name": "Fluent2-CY26SU10", "reportVersionAtImport": ver, "type": "SharedResources"},
                        "customTheme": {"name": theme_name, "reportVersionAtImport": ver, "type": "RegisteredResources"}},
    "objects": {"outspacePane": [{"properties": {"expanded": lit(False)}}]},
    "resourcePackages": [
        {"name": "SharedResources", "type": "SharedResources",
         "items": [{"name": "Fluent2-CY26SU10", "path": "BaseThemes/Fluent2-CY26SU10.json", "type": "BaseTheme"}]},
        {"name": "RegisteredResources", "type": "RegisteredResources",
         "items": [{"name": theme_name, "path": theme_name, "type": "CustomTheme"}]}],
    "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                 "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                 "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True}})
wjson(RP / ".platform", {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
    "metadata": {"type": "Report", "displayName": NAME}, "config": {"version": "2.0", "logicalId": uid("rp")}})
wjson(RP / "definition.pbir", {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
wjson(ROOT / f"{NAME}.pbip", {"version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
                              "settings": {"enableAutoRecovery": True}})
n_vis = len(list(RP.glob("definition/pages/*/visuals/*/visual.json")))
print(f"PBIP listo: {len(TABLES)+1} tablas, {len(MEAS)} medidas, 2 páginas, {n_vis} visuales")
