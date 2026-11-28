"""
Pruebas automatizadas de integridad de datos, invariantes de grafos espaciales
y consistencia numérica de resultados para el proyecto TF (Hito 2).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import networkx as nx
import numpy as np
import osmnx as ox
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RESULTS_DIR = DATA_DIR / "resultados"
FIGURES_DIR = BASE_DIR / "figures"

# Cargar función helper to_simple_min_digraph desde src/02_analisis_robustez_tf.py
_spec = importlib.util.spec_from_file_location(
    "analisis_tf", BASE_DIR / "src" / "02_analisis_robustez_tf.py"
)
analisis_tf = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
_spec.loader.exec_module(analisis_tf)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def test_integridad_hashes_y_archivos_congelados() -> None:
    meta_path = DATA_DIR / "metadata_descarga.json"
    assert meta_path.exists(), "Falta metadata_descarga.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    for rel_path, expected in meta["hashes_sha256"].items():
        fpath = BASE_DIR / rel_path
        assert fpath.exists(), f"Falta archivo congelado: {rel_path}"
        assert sha256_file(fpath) == expected, f"Hash distinto para {rel_path}"


def test_longitudes_finitas_positivas_y_tamano_minimo() -> None:
    G = ox.load_graphml(DATA_DIR / "grafos" / "conjunta.graphml")
    assert G.number_of_nodes() >= 3000
    assert G.number_of_edges() >= 6000
    for _, _, d in G.edges(data=True):
        val = float(d["length"])
        assert np.isfinite(val) and val > 0.0


def test_minimo_entre_aristas_paralelas_y_direccion() -> None:
    G_m = nx.MultiDiGraph()
    G_m.add_edge(1, 2, length=250.0)
    G_m.add_edge(1, 2, length=120.0)
    G_m.add_edge(2, 1, length=300.0)
    G_s = analisis_tf.to_simple_min_digraph(G_m)
    assert G_s.is_directed()
    assert G_s[1][2]["length"] == 120.0
    assert G_s[2][1]["length"] == 300.0


def test_denominador_od_constante_y_desconexion() -> None:
    G = nx.DiGraph()
    G.add_edge(1, 2, length=100.0)
    G.add_edge(2, 3, length=100.0)
    G.add_edge(1, 3, length=500.0)
    G.add_edge(4, 5, length=100.0)
    panel = {
        "origins": [1],
        "dests": [3],
        "pairs": {(1, 3): 200.0},
        "n_reachable_0": 1,
        "e_hat_0": 1.0 / 200.0,
    }
    res_cut = analisis_tf.evaluar_estado_red(G.subgraph([1, 3, 4, 5]), 5, panel, compute_detours=True)
    assert np.isclose(res_cut["e_rel"], 200.0 / 500.0)
    assert np.isclose(res_cut["a_p"], 1.0)
    assert np.isclose(res_cut["detour_median_pct"], 150.0)

    # Si se desconecta el destino, contribuye 0 sin cambiar denominador
    res_disc = analisis_tf.evaluar_estado_red(G.subgraph([1, 4, 5]), 5, panel, compute_detours=False)
    assert res_disc["e_rel"] == 0.0
    assert res_disc["a_p"] == 0.0


def test_monotonicidad_curvas_degradacion() -> None:
    df = pd.read_csv(RESULTS_DIR / "curvas_degradacion.csv")
    tol = 1e-9
    for (area_id, est), grp in df.groupby(["area_id", "estrategia"]):
        g = grp.sort_values("q_solicitado")
        for col in ["Ss", "Sw", "E_rel", "A_P"]:
            diffs = np.diff(g[col].to_numpy(dtype=float))
            assert np.all(diffs <= tol), f"Violación de monotonicidad en {area_id}/{est}/{col}: {diffs}"


def test_robustez_integrada_y_entregables_generados() -> None:
    df_rob = pd.read_csv(RESULTS_DIR / "tabla_robustez_integrada.csv")
    assert len(df_rob) == 9
    assert (df_rob["R_E"] >= 0.0).all() and (df_rob["R_E"] <= 1.0).all()
    assert (df_rob["R_Ss"] >= 0.0).all() and (df_rob["R_Ss"] <= 1.0).all()

    expected_figs = [
        "fig01_area_estudio_equipamientos.png",
        "fig02_betweenness_corredores.png",
        "fig03_degradacion_scc.png",
        "fig04_eficiencia_od.png",
        "fig05_conexiones_od.png",
        "fig06_fragmentacion_5pct.png",
        "fig07_acceso_equipamientos.png",
        "fig08_degradacion_wcc.png",
        "fig09_distribucion_grado.png",
    ]
    for fn in expected_figs:
        fpath = FIGURES_DIR / fn
        assert fpath.exists() and fpath.stat().st_size > 10_000, f"Figura faltante o vacía: {fn}"
