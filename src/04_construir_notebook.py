"""
Construye y ejecuta de principio a fin el notebook reproducible del TF
(`notebooks/TF_robustez_vial_surco_lamolina.ipynb`) usando `nbformat` y `nbclient`.
"""

from __future__ import annotations

from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient

BASE_DIR = Path(__file__).resolve().parent.parent
NB_PATH = BASE_DIR / "notebooks" / "TF_robustez_vial_surco_lamolina.ipynb"


def build_notebook() -> nbf.NotebookNode:
    """Crea la estructura de celdas Markdown y Código del notebook del TF."""
    nb = nbf.v4.new_notebook()
    cells = [
        nbf.v4.new_markdown_cell(
            "# Robustez y Vulnerabilidad Estructural de la Red Vial de Santiago de Surco y La Molina (Hito 2 – TF)\n\n"
            "**Curso:** Complex Networks (`1ACC0202`) — Periodo 2026-2  \n"
            "**Universidad:** Universidad Peruana de Ciencias Aplicadas (UPC)  \n"
            "**Equipo:** Joaquin Alonso Basas Requena · Juan José Rodríguez Velásquez · Cesar Joaquin Alvarado Osorio  \n\n"
            "Este cuaderno consolida y reproduce de forma **100% offline** el análisis del Trabajo Final (Hito 2 – EB1) "
            "sobre los grafos congelados en `data/grafos/`, las capas espaciales en `data/capas/` y las tablas exportadas "
            "por `src/02_analisis_robustez_tf.py`, documentando además la comparación con la instantánea previa del Trabajo Parcial (Hito 1 – EA1)."
        ),
        nbf.v4.new_code_cell(
            "import hashlib\n"
            "import json\n"
            "from pathlib import Path\n\n"
            "import geopandas as gpd\n"
            "import networkx as nx\n"
            "import numpy as np\n"
            "import osmnx as ox\n"
            "import pandas as pd\n"
            "from IPython.display import Image, display\n\n"
            "BASE_DIR = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\n"
            "DATA_DIR = BASE_DIR / 'data'\n"
            "RES_DIR = DATA_DIR / 'resultados'\n"
            "FIG_DIR = BASE_DIR / 'figures'\n\n"
            "meta = json.loads((DATA_DIR / 'metadata_descarga.json').read_text(encoding='utf-8'))\n"
            "print('Extracción OSM (Lima UTC-5):', meta['fecha_extraccion_lima'])\n"
            "print('CRS métrico:', meta['crs_metrico'])\n"
            "print('Versiones registradas:', meta['versiones_entorno'])\n\n"
            "for rel_path, expected in meta['hashes_sha256'].items():\n"
            "    h = hashlib.sha256((BASE_DIR / rel_path).read_bytes()).hexdigest()\n"
            "    assert h == expected, f'Hash inválido en {rel_path}'\n"
            "print(f'Integridad verificada: {len(meta[\"hashes_sha256\"])} archivos congelados coinciden con SHA-256.')"
        ),
        nbf.v4.new_markdown_cell(
            "## 1. Redescarga respecto al TP (Hito 1) y efecto de `simplify=True`\n\n"
            "A diferencia del Hito 1 (donde se descargaron tres grafos independientes mediante `ox.graph_from_place` sin margen territorial), "
            "para el Hito 2 se realizó una nueva extracción única con **buffer de 1,000 m**, `retain_all=True` y `simplify=False` inicial "
            "antes de simplificar una sola vez e inducir los subgrafos distritales."
        ),
        nbf.v4.new_code_cell(
            "simp = meta['simplificacion_contexto']\n"
            "print('Efecto de simplify=True en el dominio contexto (buffer 1 km):')\n"
            "print(f\"  Pre-simplificación : {simp['nodos_pre_simplify']:,} nodos, {simp['aristas_pre_simplify']:,} aristas\")\n"
            "print(f\"  Post-simplificación: {simp['nodos_post_simplify']:,} nodos, {simp['aristas_post_simplify']:,} aristas\")\n"
            "print(f\"  Reducción de nodos : {simp['nodos_eliminados_geometria']:,} ({simp['pct_reduccion_nodos']}%)\")\n\n"
            "cmp_tp = meta['comparacion_con_tp']\n"
            "df_cmp = pd.DataFrame([\n"
            "    {'Hito': 'TP (2026-10-01)', 'Conjunta_N': cmp_tp['tp_conteos']['conjunta']['nodos'], 'Conjunta_M': cmp_tp['tp_conteos']['conjunta']['aristas'],\n"
            "     'Surco_N': cmp_tp['tp_conteos']['surco']['nodos'], 'Molina_N': cmp_tp['tp_conteos']['molina']['nodos'], 'POIs': cmp_tp['tp_conteos']['pois_total']},\n"
            "    {'Hito': 'TF (2026-11-28)', 'Conjunta_N': cmp_tp['tf_conteos']['conjunta']['nodos'], 'Conjunta_M': cmp_tp['tf_conteos']['conjunta']['aristas'],\n"
            "     'Surco_N': cmp_tp['tf_conteos']['surco']['nodos'], 'Molina_N': cmp_tp['tf_conteos']['molina']['nodos'], 'POIs': cmp_tp['tf_conteos']['pois_total']},\n"
            "])\n"
            "display(df_cmp)"
        ),
        nbf.v4.new_markdown_cell("## 2. Auditoría de atributos OSM y morfología comparada"),
        nbf.v4.new_code_cell(
            "df_audit = pd.read_csv(RES_DIR / 'tabla_completitud_osm.csv')\n"
            "display(df_audit.pivot(index='atributo', columns='area', values='pct_faltantes'))\n\n"
            "df_morf = pd.read_csv(RES_DIR / 'tabla_morfologia.csv')\n"
            "display(df_morf)"
        ),
        nbf.v4.new_markdown_cell("## 3. Centralidades locales y sensibilidad de intermediación"),
        nbf.v4.new_code_cell(
            "df_cent = pd.read_csv(RES_DIR / 'tabla_centralidades_locales.csv')\n"
            "display(df_cent)\n\n"
            "df_bc_sens = pd.read_csv(RES_DIR / 'tabla_sensibilidad_betweenness.csv')\n"
            "display(df_bc_sens)"
        ),
        nbf.v4.new_markdown_cell("## 4. Robustez integrada, desvíos OD y acceso a equipamientos"),
        nbf.v4.new_code_cell(
            "df_rob = pd.read_csv(RES_DIR / 'tabla_robustez_integrada.csv')\n"
            "display(df_rob)\n\n"
            "df_desv = pd.read_csv(RES_DIR / 'tabla_desvios_od.csv')\n"
            "display(df_desv)\n\n"
            "resumen = json.loads((RES_DIR / 'metricas_robustez_tf.json').read_text(encoding='utf-8'))\n"
            "print('Resumen POIs:', resumen['pois_resumen'])"
        ),
        nbf.v4.new_markdown_cell("## 5. Sensibilidad de borde, paneles independientes y cierres individuales"),
        nbf.v4.new_code_cell(
            "display(pd.read_csv(RES_DIR / 'tabla_sensibilidad_borde_od.csv'))\n"
            "display(pd.read_csv(RES_DIR / 'tabla_paneles_exploratorios.csv'))\n"
            "display(pd.read_csv(RES_DIR / 'tabla_sensibilidad_ranking.csv'))\n"
            "display(pd.read_csv(RES_DIR / 'tabla_cierres_individuales_nodos.csv'))\n"
            "display(pd.read_csv(RES_DIR / 'tabla_cierres_individuales_tramos.csv'))"
        ),
        nbf.v4.new_markdown_cell("## 6. Cartografía y visualizaciones generadas (300 DPI)"),
        nbf.v4.new_code_cell(
            "for fig_path in sorted(FIG_DIR.glob('fig*.png')):\n"
            "    print(fig_path.name)\n"
            "    display(Image(filename=str(fig_path), width=750))"
        ),
    ]
    nb["cells"] = cells
    nb["metadata"] = {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {"name": "python", "version": "3.12"},
    }
    return nb


def main() -> None:
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    nb = build_notebook()
    with NB_PATH.open("w", encoding="utf-8") as f:
        nbf.write(nb, f)

    client = NotebookClient(nb, timeout=180, kernel_name="python3", resources={"metadata": {"path": str(NB_PATH.parent)}})
    client.execute()
    with NB_PATH.open("w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"[OK] Notebook construido y ejecutado sin errores: {NB_PATH}")


if __name__ == "__main__":
    main()
