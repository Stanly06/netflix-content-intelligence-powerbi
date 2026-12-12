# Netflix Content Intelligence (Power BI)

Dashboard del catálogo de Netflix: 7,787 títulos (5,377 películas y 2,410 series) añadidos entre 2008 y enero de 2021.

**Fuente:** *Netflix Movies and TV Shows*, publicado en Kaggle y copiado en TidyTuesday el 20-04-2021 (`rfordatascience/tidytuesday`).

---

## Contenido del kit

| Carpeta | Qué contiene |
|---|---|
| `data/model/` | Datos ya limpios en modelo estrella: 1 tabla de hechos, 5 dimensiones y 4 tablas puente |
| `dax/Netflix_Measures.dax` | 28 medidas listas para copiar y pegar |
| `theme/Netflix_Dark.json` | Tema oscuro con rojo Netflix para Power BI |
| `assets/design/` | Vista previa de las 2 páginas del reporte, para replicarlas |
| `scripts/` | El código Python de la limpieza (`build_model.py`) y de la vista previa |

## Limpieza aplicada (`build_model.py`)

- `date_added` de texto ("August 14, 2020") a fecha real. 10 títulos no tienen fecha.
- `duration` separado en `duration_min` (películas) y `seasons` (series).
- Clasificación (`rating`) agrupada en público: Niños, Niños mayores, Adolescentes, Adultos.
- `years_to_netflix` = año en que se añadió − año de estreno (los valores negativos se dejan vacíos).
- Las columnas con varios valores separados por coma (país, género, director, reparto) se separan en **tablas puente**. Si no, "United States, India" contaría como un país más.
- Títulos sin país → "Desconocido", para que no desaparezcan al filtrar.

## Modelo

```
dim_country ─1:*─ bridge_title_country ─*:1─ fact_titles ─*:1─ dim_calendar
dim_genre   ─1:*─ bridge_title_genre    ─*:1─┘   │  │
dim_director─1:*─ bridge_title_director ─*:1─────┘  │
dim_actor   ─1:*─ bridge_title_actor    ─*:1────────┘
```

- `fact_titles[show_id]` → `bridge_*[show_id]`: **uno a varios, filtro cruzado en AMBAS direcciones** (así, al elegir un género se filtran los KPI).
- `dim_*[columna]` → `bridge_*[columna]`: uno a varios, una dirección.
- `dim_calendar[date]` → `fact_titles[date_added]`: uno a varios, una dirección. Marca `dim_calendar` como tabla de fechas.

---

## Paso a paso en Power BI Desktop

### 1. Cargar los datos
1. **Inicio → Obtener datos → Texto/CSV** y carga los 10 archivos de `data/model/` (uno por uno, o con **Carpeta** + Combinar si prefieres).
2. En Power Query revisa los tipos:
   - `fact_titles`: `date_added` = Fecha; `release_year`, `year_added`, `years_to_netflix`, `duration_min`, `seasons` = Número entero.
   - `dim_calendar`: `date` = Fecha.
3. **Cerrar y aplicar.**

### 2. Relaciones
En la **vista de modelo**, borra las relaciones que Power BI haya creado solo y crea las del diagrama de arriba. Revisa la dirección del filtro.

### 3. Tabla de fechas
Selecciona `dim_calendar` → **Herramientas de tabla → Marcar como tabla de fechas** → columna `date`.
Ordena `dim_calendar[month]` por `month_num` (**Ordenar por columna**).

### 4. Medidas
**Inicio → Especificar datos** → crea una tabla vacía llamada `_Medidas`. Pega cada medida de `dax/Netflix_Measures.dax` con **Nueva medida**. Formatos sugeridos:
- `% …` → Porcentaje, 1 decimal
- `Total Títulos`, `Películas`, `Series`, `Actores` → Número entero con separador de miles

### 5. Tema
**Vista → Temas → Examinar temas** → `theme/Netflix_Dark.json`.
Lienzo: 1920 × 1080 (**Formato de página → Lienzo → Personalizado**).

### 6. Página 1 · Resumen (ver `assets/design/pagina1_resumen.png`)
| Visual | Campos y formato |
|---|---|
| 6 tarjetas | Total Títulos, Películas, Series, Países, Géneros, Directores. Etiqueta de categoría en rojo arriba y subtítulo gris abajo (tarjeta nueva → Valor de referencia o Subtítulo) |
| Barras horizontales | `fact_titles[rating]` · Total Títulos · Top N 8. Color condicional (fx → reglas): rojo si es TV-MA, R o NC-17, gris si no |
| **Mapa coroplético** | Ubicación: `dim_country[country]` (Categoría de datos → **País/región**) · Saturación de color: Total Títulos · Colores degradados de `#2A1A1A` a `#E50914`. Antes: Archivo → Opciones → Seguridad → activar *Usar objetos visuales de mapa y mapa coroplético* |
| **Dona** | Leyenda: `type_es` · Valores: Total Títulos · Radio interior 70%. Pon una tarjeta encima con Total Títulos para el número del centro |
| **Mapa de calor** | Visual **Matriz**. Filas: `dim_calendar[weekday]` (ordenar por `weekday_num`). Columnas: `dim_calendar[month]` (ordenar por `month_num`). Valores: Títulos añadidos. Formato → Elementos de celda → **Color de fondo** fx (degradado `#2A1A1A` → `#E50914`) |
| Áreas | Eje X: `fact_titles[release_year]` (1940 en adelante) · Valores: Total Títulos · Leyenda: `type_es` |
| Hallazgos | 3 tarjetas con `% Añadidos en viernes`, `% Añadidos el día 1` y `% Fuera de EE. UU.` en rojo grande, más un cuadro de texto que las explica |
| Segmentadores | `type_es`, `dim_calendar[year]`, `audience` (en un panel lateral o con un botón de filtros) |

### 7. Página 2 · Contenido y talento (ver `assets/design/pagina2_contenido_talento.png`)
| Visual | Campos |
|---|---|
| 6 tarjetas | Duración media películas (min), % Películas de más de 2 h, Temporadas promedio, % Series de 1 temporada, Actores, Años promedio hasta Netflix |
| Barras | `dim_genre[genre]` · Top 10. El top 3 en rojo claro |
| Histograma | Columnas con `duration_min` en **grupos de 5** (clic derecho → Nuevo grupo) + línea de referencia con el promedio (panel Análisis) |
| Hallazgos | India: 92% películas · Corea del Sur: 74% series (matriz país × `type_es`, o 2 tarjetas filtradas por país) |
| Barras | Top 10 `dim_director` y Top 10 `dim_actor` |
| Columnas | Tramos de `years_to_netflix` (grupos: 0, 1, 2–5, 6–10, +10) |

### 8. Navegación
Agrega dos botones (**Insertar → Botones → Navegador de páginas**) arriba a la derecha, como en la vista previa.

---

## Hallazgos (datos verificados)
- **29% de los títulos llega un viernes** (2,287), casi el doble que el jueves (1,147). Así se ve la estrategia de estrenos de fin de semana.
- 27% se añade el día 1 del mes. Diciembre es el mes con más altas (833) y febrero el que menos (472).
- 55% de los títulos con país conocido no es de EE. UU. Aun así, EE. UU. lidera con 3,297, seguido de India con 990.
- India apuesta por el cine (92% películas) y Corea del Sur por las series (74%).
- 91% del catálogo se añadió entre 2017 y 2020, y 70% se estrenó de 2015 en adelante.
- 45% del catálogo es para adultos (TV-MA, R, NC-17), y TV-MA es la clasificación más común (2,863).
- 67% de las series tiene una sola temporada. Las películas duran 99 minutos en promedio y 19% pasa de 2 horas.
- 8 de los 10 actores con más títulos son del cine indio.

## Limitaciones
- El dataset llega hasta el 16-01-2021. 2021 está incompleto y no se debe comparar con años completos.
- Un título con varios países o géneros cuenta en cada uno de ellos. Por eso la suma por país es mayor que el total de títulos.
- 2,389 títulos no tienen director y 718 no tienen reparto.
- No incluye audiencia ni vistas: mide el **catálogo**, no la popularidad.

> No uses el logo de Netflix en el reporte: es una marca registrada. Con el nombre en texto y la paleta de colores basta.
