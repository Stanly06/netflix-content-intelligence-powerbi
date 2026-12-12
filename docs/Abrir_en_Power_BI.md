# Abrir el reporte en Power BI Desktop

El reporte está guardado en formato **PBIP** (proyecto de Power BI: modelo en TMDL y reporte en PBIR). Es el mismo formato del proyecto DIGESETT.

## Pasos

1. Descarga el repositorio: **Code → Download ZIP**, o `git clone`.
2. En Power BI Desktop, activa la vista previa si todavía no lo has hecho: **Archivo → Opciones → Características en versión preliminar → "Formato de proyecto de Power BI (.pbip)"** y **"Almacenar el informe con el formato PBIR"**.
3. Activa los mapas: **Archivo → Opciones → Seguridad → "Usar objetos visuales de mapa y mapa coroplético"**.
4. Abre `Netflix_Content_Intelligence.pbip`.
5. Pulsa **Actualizar**. Los datos se descargan del propio repositorio en GitHub (parámetro `pRutaDatos`). Si Power BI pregunta por el acceso a `raw.githubusercontent.com`, elige **Anónimo**.
6. Para trabajar sin internet, cambia `pRutaDatos` (**Transformar datos → Parámetros**) a la carpeta local `data/model/` y reemplaza `Web.Contents` por `File.Contents` en las consultas.

## Qué trae

| | |
|---|---|
| **Modelo** | `fact_titles`, 5 dimensiones (`dim_country`, `dim_genre`, `dim_director`, `dim_actor`, `dim_calendar`) y 4 tablas puente. Las relaciones de hechos a puentes filtran en ambas direcciones. |
| **Medidas** | 29 medidas en `_Measures`, organizadas en carpetas: Base, Contenido, Tiempo, Hallazgos, Top N y Textos. |
| **Página 1 · Resumen** | 6 KPI, títulos por clasificación, mapa coroplético por país, dona películas/series, mapa de calor día × mes (matriz con color de fondo), títulos añadidos por año y 3 tarjetas de hallazgos. |
| **Página 2 · Contenido y talento** | 6 KPI, top 10 géneros, duración de películas, títulos por año de estreno, top 10 directores, top 10 actores y tabla de títulos. |
| **Interacción** | Filtrado cruzado entre todos los visuales: un clic en un país, una celda, una barra o un segmento filtra la página. Ctrl + clic para elegir varios. Hay 3 segmentadores (tipo, público y año) y botones para cambiar de página. |

## Si algo no carga

- **El mapa sale en blanco:** revisa el paso 3. En cuentas de trabajo, el administrador también tiene que permitir los mapas.
- **Un visual sale vacío o con advertencia:** arrastra de nuevo el campo indicado (ver la tabla de arriba). El modelo y las medidas no cambian.
- **Error al actualizar:** comprueba la conexión a internet o cambia `pRutaDatos` a la carpeta local (paso 6).

El proyecto se genera con `python scripts/build_pbip.py`. Si cambias algo en Power BI Desktop, guarda desde ahí: el formato PBIP queda listo para hacer commit.
