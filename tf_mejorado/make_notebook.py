"""Genera el entregable académico; el análisis vive en módulos Python compartidos."""
from pathlib import Path
import nbformat as nbf

root=Path(__file__).resolve().parent
nb=nbf.v4.new_notebook()
md=nbf.v4.new_markdown_cell
code=nbf.v4.new_code_cell
nb.cells=[
md('''# Robustez vial de Surco y La Molina — Hito 2

Este notebook reproduce los experimentos del artículo sobre los datos OSM congelados.
El software principal está en `src/vial`; la aplicación Streamlit consume la misma evidencia.
Los GraphML originales del TP fueron recuperados desde el repositorio del equipo y se conservan en `data/tp_original/`, con commit y hashes. La red principal del TF usa una extracción común con buffer para controlar los bordes.
No se consulta Internet durante la reproducción. La instantánea es nueva y no corresponde al GraphML del parcial.

**Pregunta:** ¿cómo difieren conectividad, eficiencia por distancia y acceso a equipamientos ante fallas aleatorias y retiros dirigidos?

**Convenciones:** grafo dirigido, EPSG:32718, longitud en metros, panel OD fijo, 30 trayectorias aleatorias por área y ranking estático. Los pares que pierden conexión contribuyen cero a la eficiencia.'''),
code('''from pathlib import Path
import sys, json
ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / 'src' / 'vial').is_dir())
sys.path.insert(0, str(ROOT / 'src'))
from vial.common import RAW, RESULTS, AREAS, sha256
from vial import research, figures, report
from vial.validate import validate
import pandas as pd
manifest=json.loads((RAW/'manifest.json').read_text(encoding='utf-8'))
for name,digest in manifest['files'].items():
    assert sha256(RAW/name)==digest, f'Instantánea alterada: {name}'
print('Extracción:', manifest['completed_utc'])
print('Versiones originales:', manifest['versions'])'''),
md('''## Continuidad verificable con el TP

GraphML guarda nodos, aristas y atributos para recalcular sin consultar OSM. Se conservan los tres archivos originales del TP, sin reemplazarlos por los cuatro grafos del TF. Las diferencias mezclan instantánea y protocolo de construcción; no son evidencia aislada de evolución temporal.'''),
code('''tp_manifest=json.loads((ROOT/'data'/'tp_original'/'manifest.json').read_text(encoding='utf-8'))
for name,info in tp_manifest['files'].items():
    assert sha256(ROOT/'data'/'tp_original'/name)==info['sha256']
print('Repositorio:',tp_manifest['source_repository'])
print('Commit:',tp_manifest['commit'])
display(pd.read_csv(RESULTS/'continuity_tp_tf.csv'))
display(pd.read_csv(RESULTS/'comparison_repository_tf.csv'))'''),
md('''## 1. Auditoría de datos y representación

Se conservan todas las componentes. Las densidades usan área distrital total. El diámetro ponderado y la distancia media se calculan solo sobre la mayor componente fuertemente conexa. Los puntos de equipamientos representan una asociación de proximidad, no entradas verificadas.'''),
code('''research.audit()
display(pd.read_csv(RESULTS/'morphology.csv'))
display(pd.read_csv(RESULTS/'attribute_quality.csv'))'''),
md('''## 2. Centralidades y estabilidad

Betweenness aproximada por longitud: k=150 con semillas 42 y 73, comparada con k=300 y semilla 42. Se preservan los resultados intermedios cuando ya existen. Para recalcularlos desde cero, mover los CSV `centrality_*` fuera de `results/` antes de ejecutar esta sección. La cercanía exacta se obtiene mediante caminos dirigidos; PageRank usa transiciones no ponderadas.'''),
code('''research.centralities()
display(pd.read_csv(RESULTS/'centrality_sensitivity.csv'))'''),
md(r'''## 3. Simulaciones de daño

Para el panel fijo de pares inicialmente alcanzables:

$$\widehat E_P(q)=\frac1{|P|}\sum_{(u,v)\in P}\frac1{d_q(u,v)},\qquad \widetilde E_P(q)=\widehat E_P(q)/\widehat E_P(0).$$

Si un extremo desaparece o no existe ruta, $d_q=\infty$ y su contribución es cero. El denominador permanece fijo. Cada trayectoria elimina conjuntos anidados; eficiencia y conectividad no pueden aumentar. El muestreo OD no representa demanda observada.

Esta celda recalcula las 96 trayectorias de los tres dominios. Puede tardar varios minutos.'''),
code('''for area in AREAS:
    research.trajectories(area, repetitions=30)
research.summarize()
display(pd.read_csv(RESULTS/'robustness_auc.csv').groupby(['area','strategy']).mean(numeric_only=True))'''),
md('''## 4. Sensibilidad y cierres individuales

Mismos nodos y pares interiores con rutas permitidas por buffer de 1 km; panel OD independiente; retiro de los diez nodos de mayor intermediación y cierres de tramos físicos incidentes. El daño experimental no es una predicción de accidentes ni de huaicos.'''),
code('''for area in AREAS:
    research.sensitivity_and_cases(area)
research.attack_sensitivity()
research.od_robustness()
display(pd.read_csv(RESULTS/'sensitivity_conjunta.csv'))
display(pd.read_csv(RESULTS/'node_cases_conjunta.csv'))'''),
md('''## 5. Validación, cartografía y exportación al artículo

Los hashes se verifican antes de usar datos. Se comprueba integridad de 30 realizaciones por área, rangos y monotonía. Las bandas de las figuras representan dispersión entre realizaciones, no intervalos de confianza de la media. Los mapas incluyen CRS, norte, escala, leyendas y atribución.'''),
code('''validate()
figures.main()
report.generate()
from IPython.display import Image, display
display(Image(filename=str(RESULTS/'figures'/'curva_efficiency_ratio.png')))
display(Image(filename=str(RESULTS/'figures'/'mapa_impacto.png')))
print('LaTeX actualizado en:', ROOT/'paper')'''),
md('''## 6. Interpretación y límites

Consultar `paper/main.tex` y sus secciones generadas: las conclusiones se derivan de resultados calculados. No se infiere congestión, flujo observado, capacidad de instalaciones o población atendida. Los resultados dependen del borde, del muestreo y de la completitud de OSM. Las diferencias respecto al parcial no prueban evolución temporal.

Referencias IEEE, ACM, SciELO y literatura reciente: `REFERENCIAS_VERIFICADAS.md`. Datos © OpenStreetMap contributors, ODbL.''')]
nb.metadata={'kernelspec':{'display_name':'Python 3 (entorno del proyecto)','language':'python','name':'python3'},
             'language_info':{'name':'python','version':'3.11'}}
nbf.write(nb,root/'Proyecto_Final_Reproducible.ipynb')
print('Notebook generado.')
