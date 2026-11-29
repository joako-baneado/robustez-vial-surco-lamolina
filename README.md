> **Entrega mejorada del TF (29/11/2026):** artículo de 17 páginas, PowerPoint editable, notebook ejecutado, código y datos completos en [tf_mejorado/LEEME_ENTREGA.md](tf_mejorado/LEEME_ENTREGA.md). Continúa el TP y añade simulaciones dirigidas/aleatorias y sensibilidad de muestra, parámetros y borde. El video será grabado por los integrantes con voz propia. Véase la [matriz de rúbrica](tf_mejorado/REVISION_RUBRICA.md).

# Robustez y Vulnerabilidad Estructural de la Red Vial: Santiago de Surco y La Molina

Proyecto aplicado del curso **Complex Networks (`1ACC0202`)** — Periodo **2026-2**, Escuela de Ciencias de la Computación, **Universidad Peruana de Ciencias Aplicadas (UPC)**.  
**Tema 3 (Opción 2 – OpenStreetMap):** *Robustez y vulnerabilidad ante cortes de vía*.

## Equipo
* **Joaquin Alonso Basas Requena**
* **Juan José Rodríguez Velásquez**
* **Cesar Joaquin Alvarado Osorio**

---

## Resumen y Continuidad Hito 1 (TP) → Hito 2 (TF)

Este repositorio consolida los entregables finales del **Trabajo Parcial (Hito 1 – EA1)** en `hito1_tp/` y desarrolla el pipeline completo, reproducible y auditado del **Trabajo Final (Hito 2 – EB1)**:

* **Redescarga documentada desde OpenStreetMap:** En el TP (`2026-10-01`) se descargaron tres grafos separados con `ox.graph_from_place(..., simplify=True)` (`6,599` nodos / `15,375` aristas en la red conjunta y `29` POIs). Para el TF (`2026-11-28T14:57:53-05:00`) se realizó una **única extracción común** sobre la unión de Santiago de Surco y La Molina con un **buffer métrico de 1,000 m**, `retain_all=True` y descarga inicial `simplify=False` (`51,421` nodos / `91,858` aristas antes de simplificar → `13,339` nodos / `31,550` aristas tras simplificar, `-74.06%` vértices de geometría), induciendo luego las subredes exactas sobre `EPSG:32718` (`conjunta`: `6,696` nodos / `15,500` aristas; `surco`: `3,992` / `9,254`; `molina`: `2,704` / `6,209`) y asociando `30` equipamientos (`4` hospitales y `26` establecimientos de policía/seguridad).
* **Por qué no se reutilizan directamente los GraphML del TP para simular el TF:** La sensibilidad de borde (`buffer_1000m`), el conteo pre/post `simplify=True` y la consistencia topológica exacta entre `conjunta`, `surco` y `molina` exigen partir de una misma instantánea espacial con margen de 1 km y `retain_all=True`. Los archivos originales del TP se conservan íntegros en `hito1_tp/` para trazabilidad.

---

## Principales Hallazgos del TF (Datos Reproducibles)

| Área | $N$ | $M$ (dir.) | Área ($\text{km}^2$) | Inter./$\text{km}^2$ | km/$\text{km}^2$ | Extremos | Articulaciones | Puentes | $S_s(0)$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Surco y La Molina** | 6,696 | 15,500 | 83.33 | 69.95 | 10.46 | 12.95% | 948 | 1,056 | 97.85% |
| **Santiago de Surco** | 3,992 | 9,254 | 34.52 | 103.78 | 15.02 | 10.27% | 459 | 501 | 96.74% |
| **La Molina** | 2,704 | 6,209 | 48.82 | 46.03 | 7.10 | 16.90% | 498 | 568 | 96.71% |

* **Robustez integrada ($q_{\max}=0.50$, panel OD $48\times 32$):**
  * **Surco y La Molina:** $R_E = 0.2063$ (IC empírico P2.5–P97.5: `[0.1695; 0.2463]`) en fallas aleatorias vs. `0.1821` en retiro por intermediación y `0.1437` en retiro por grado.
  * **Santiago de Surco:** $R_E = 0.2468$ (`[0.2026; 0.2963]`) aleatorio vs. `0.1791` intermediación y `0.1340` grado.
  * **La Molina:** $R_E = 0.2404$ (`[0.2018; 0.2756]`) aleatorio vs. `0.2543` intermediación y `0.2007` grado.
* **Hallazgo crítico:** Aunque La Molina presenta menor densidad vial y más calles sin salida, en el panel principal la estrategia estática de intermediación ($R_E=0.2543$) conserva más eficiencia integrada que en Surco ($R_E=0.1791$). Sin embargo, en los **4 paneles exploratorios $96\times 64$ (semillas 2026–2029)** el orden relativo se invierte en 1 de los 4 paneles, mostrando dependencia de la estrategia, escala e indicador antes que un único distrito universalmente más robusto.
* **Continuidad con el TP:** El nodo `421229419` (*Jr. Alonso de Molina / Las Palmas*) se mantiene dentro del Top-10 de intermediación (puesto 10, `BC=0.283592`) siendo el **único nodo de articulación** del Top-10; además, **2 de los 30 equipamientos** siguen asociados directamente a puntos de articulación. Los cierres individuales más severos corresponden al eje **Cristobal de Peralta Sur / Panamericana Sur / Av. De los Ingenieros** (`472558144` y `4497467906`), que reducen $\widetilde{E}_P$ a `0.8404` y $S_s$ a `54.35%`.

---

## Estructura del Repositorio

```text
robustez-vial-surco-lamolina/
├── README.md
├── requirements.txt
├── .gitignore
├── src/
│   ├── 01_descarga_y_preprocesamiento.py   # Descarga OSM con buffer 1 km, simplify y hashes SHA-256
│   ├── 02_analisis_robustez_tf.py          # Pipeline 100% offline: métricas, simulaciones y sensibilidad
│   ├── 03_generar_figuras.py               # 9 figuras y mapas cartográficos (300 DPI)
│   └── 04_construir_notebook.py            # Constructor y ejecutor del notebook TF
├── notebooks/
│   └── TF_robustez_vial_surco_lamolina.ipynb
├── data/
│   ├── metadata_descarga.json              # Fechas, consultas, versiones, pre/post simplify y SHA-256
│   ├── grafos/                             # conjunta.graphml, context.graphml, surco.graphml, molina.graphml
│   ├── capas/                              # poligonos_distritos.geojson, pois_equipamientos.geojson
│   └── resultados/                         # Tablas CSV, paneles_od.json, metricas_robustez_tf.json, reporte_metricas_tf.txt
├── figures/                                # fig01..fig09 en PNG 300 DPI
├── tests/
│   └── test_robustez.py                    # Pruebas automatizadas de integridad e invariantes (pytest)
├── docs/
│   ├── enunciado_op2_openstreetmap.md
│   └── DOCUMENTACION_TEORICA_Y_PROYECTO_TF.md
└── hito1_tp/                               # Respaldo consolidado del Trabajo Parcial (EA1)
```

---

## Reproducción Rápida (Offline)

Los grafos y capas espaciales ya están congelados en `data/` con sus hashes `SHA-256` en [data/metadata_descarga.json](data/metadata_descarga.json). Para reproducir todo el análisis sin consultar nuevamente Overpass:

```bash
pip install -r requirements.txt
python src/02_analisis_robustez_tf.py
python src/03_generar_figuras.py
pytest -v
```

Si se desea generar una nueva instantánea desde OpenStreetMap (no requerido para reproducir los resultados congelados):

```bash
python src/01_descarga_y_preprocesamiento.py
```

---

## Atribución de Datos
Datos geográficos obtenidos de **OpenStreetMap** (`© OpenStreetMap contributors`, licencia **ODbL**: https://www.openstreetmap.org/copyright) mediante `osmnx`.
