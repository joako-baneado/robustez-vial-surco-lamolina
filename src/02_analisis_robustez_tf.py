"""
Pipeline offline de análisis estructural, simulaciones de robustez,
análisis de sensibilidad y cierres individuales para el Hito 2 (TF).

Lee exclusivamente los archivos congelados en `data/grafos/`, `data/capas/`
y `data/metadata_descarga.json`, verifica su integridad SHA-256 y exporta
todas las tablas CSV, JSON y reportes de texto en `data/resultados/`.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import geopandas as gpd
import networkx as nx
import numpy as np
import osmnx as ox
import pandas as pd
from scipy.stats import spearmanr

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
GRAFOS_DIR = DATA_DIR / "grafos"
CAPAS_DIR = DATA_DIR / "capas"
RESULTS_DIR = DATA_DIR / "resultados"
META_PATH = DATA_DIR / "metadata_descarga.json"

AREAS = [
    ("conjunta", "Surco y La Molina", "conjunta.graphml"),
    ("surco", "Santiago de Surco", "surco.graphml"),
    ("molina", "La Molina", "molina.graphml"),
]

Q_GRID = [0.0, 0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50]
Q_MAX = 0.50
N_RANDOM_RUNS = 30
RANDOM_SEED_BASES = {"conjunta": 1000, "surco": 2000, "molina": 3000}
MAIN_OD_SEED = 42
INDEP_OD_SEED = 100
EXPLORATORY_OD_SEEDS = [2026, 2027, 2028, 2029]


def sha256_file(path: Path) -> str:
    """Calcula el hash SHA-256 de un archivo."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verificar_integridad(meta: dict[str, Any]) -> None:
    """Verifica que los archivos congelados existan y coincidan con sus SHA-256."""
    for rel_path, expected_hash in meta["hashes_sha256"].items():
        fpath = BASE_DIR / rel_path
        if not fpath.exists():
            raise FileNotFoundError(f"Falta archivo congelado requerido: {fpath}")
        actual = sha256_file(fpath)
        if actual != expected_hash:
            raise ValueError(f"Hash SHA-256 inconsistente en {rel_path}: {actual} != {expected_hash}")


def to_simple_min_digraph(G_multi: nx.MultiDiGraph) -> nx.DiGraph:
    """
    Convierte un MultiDiGraph dirigido ponderado por `length` en un DiGraph simple,
    conservando la arista de menor longitud positiva entre cada par (u, v).
    """
    G_simple = nx.DiGraph()
    for n, ndata in G_multi.nodes(data=True):
        G_simple.add_node(int(n), **ndata)

    for u, v, data in G_multi.edges(data=True):
        u_i, v_i = int(u), int(v)
        length = float(data["length"])
        if not np.isfinite(length) or length <= 0.0:
            raise ValueError(f"Longitud invalida en arista ({u_i}, {v_i}): {length}")
        if G_simple.has_edge(u_i, v_i):
            if length < G_simple[u_i][v_i]["length"]:
                G_simple[u_i][v_i].update(data)
                G_simple[u_i][v_i]["length"] = length
        else:
            attrs = dict(data)
            attrs["length"] = length
            G_simple.add_edge(u_i, v_i, **attrs)
    return G_simple


def auditar_atributos_osm(G: nx.MultiDiGraph, area_id: str, nombre: str) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Calcula porcentajes de valores ausentes por atributo y conteo de highway."""
    _, gdf_edges = ox.graph_to_gdfs(G)
    total = len(gdf_edges)
    rows = []
    for col in ["name", "highway", "maxspeed", "lanes", "oneway", "length"]:
        if col in gdf_edges.columns:
            missing = int(gdf_edges[col].isna().sum())
        else:
            missing = total
        pct = round((missing / total) * 100.0, 2) if total > 0 else 0.0
        rows.append(
            {
                "area_id": area_id,
                "area": nombre,
                "atributo": col,
                "total_aristas": total,
                "presentes": total - missing,
                "faltantes": missing,
                "pct_faltantes": pct,
            }
        )
    hw_counts = {str(k): int(v) for k, v in gdf_edges["highway"].explode().value_counts().head(10).items()}
    return rows, hw_counts


def construir_panel_od(
    G_simple: nx.DiGraph,
    n_origins: int,
    n_dests: int,
    seed: int,
) -> dict[str, Any]:
    """
    Muestrea orígenes y destinos sin reemplazo, excluye autopares y calcula
    distancias base d0(u, v) sobre la red inicial.
    """
    nodes = sorted(G_simple.nodes())
    rng = np.random.default_rng(seed)
    n_o = min(n_origins, len(nodes))
    n_d = min(n_dests, len(nodes))
    origins = [int(x) for x in rng.choice(nodes, size=n_o, replace=False)]
    dests = [int(x) for x in rng.choice(nodes, size=n_d, replace=False)]

    dest_set = set(dests)
    pairs: dict[tuple[int, int], float] = {}
    total_non_trivial = 0
    for u in origins:
        dists = nx.single_source_dijkstra_path_length(G_simple, u, weight="length")
        for v in dests:
            if u == v:
                continue
            total_non_trivial += 1
            d0 = dists.get(v)
            if d0 is not None and np.isfinite(d0) and d0 > 0.0:
                pairs[(u, v)] = float(d0)

    e_hat_0 = float(np.mean([1.0 / d0 for d0 in pairs.values()])) if pairs else 0.0
    return {
        "seed": seed,
        "origins": origins,
        "dests": dests,
        "dest_set": dest_set,
        "pairs": pairs,
        "n_non_trivial": total_non_trivial,
        "n_reachable_0": len(pairs),
        "e_hat_0": e_hat_0,
    }


def evaluar_estado_red(
    G_sub: nx.DiGraph,
    n0: int,
    panel: dict[str, Any],
    compute_detours: bool = True,
) -> dict[str, Any]:
    """Evalúa componentes fuerte/débil y eficiencia OD sobre un subgrafo G_q."""
    if G_sub.number_of_nodes() == 0:
        return {
            "ss": 0.0,
            "sw": 0.0,
            "e_hat": 0.0,
            "e_rel": 0.0,
            "a_p": 0.0,
            "detour_median_pct": np.nan,
            "detour_p90_pct": np.nan,
        }

    max_scc = max((len(c) for c in nx.strongly_connected_components(G_sub)), default=0)
    max_wcc = max((len(c) for c in nx.weakly_connected_components(G_sub)), default=0)
    ss = max_scc / n0
    sw = max_wcc / n0

    active_nodes = set(G_sub.nodes())
    pairs = panel["pairs"]
    n_p = panel["n_reachable_0"]
    e_hat_0 = panel["e_hat_0"]

    origins_with_pairs: dict[int, list[tuple[int, float]]] = {}
    for (u, v), d0 in pairs.items():
        if u in active_nodes and v in active_nodes:
            origins_with_pairs.setdefault(u, []).append((v, d0))

    inv_sum = 0.0
    reachable = 0
    detours: list[float] = []

    for u, targets in origins_with_pairs.items():
        dists = nx.single_source_dijkstra_path_length(G_sub, u, weight="length")
        for v, d0 in targets:
            dq = dists.get(v)
            if dq is not None and np.isfinite(dq) and dq > 0.0:
                inv_sum += 1.0 / float(dq)
                reachable += 1
                if compute_detours:
                    detours.append((float(dq) / d0) - 1.0)

    e_hat = inv_sum / n_p if n_p > 0 else 0.0
    e_rel = e_hat / e_hat_0 if e_hat_0 > 0.0 else 0.0
    a_p = reachable / n_p if n_p > 0 else 0.0

    detour_med = float(np.median(detours) * 100.0) if (compute_detours and detours) else np.nan
    detour_p90 = float(np.percentile(detours, 90) * 100.0) if (compute_detours and detours) else np.nan

    return {
        "ss": ss,
        "sw": sw,
        "e_hat": e_hat,
        "e_rel": e_rel,
        "a_p": a_p,
        "detour_median_pct": detour_med,
        "detour_p90_pct": detour_p90,
    }


def evaluar_acceso_equipamientos(
    G_sub: nx.DiGraph,
    origins: list[int],
    amenity_nodes: dict[str, set[int]],
) -> dict[str, dict[str, float]]:
    """Calcula Fc(q) y mediana de distancia mínima finita por tipo de equipamiento."""
    active_nodes = set(G_sub.nodes())
    active_origins = [u for u in origins if u in active_nodes]
    dists_by_origin = {
        u: nx.single_source_dijkstra_path_length(G_sub, u, weight="length")
        for u in active_origins
    }

    res: dict[str, dict[str, float]] = {}
    n_o = len(origins)
    for amenity, h_set in amenity_nodes.items():
        if not h_set:
            res[amenity] = {"fc": np.nan, "dist_mediana_m": np.nan, "n_instalaciones_activas": 0}
            continue
        h_active = [h for h in h_set if h in active_nodes]
        if not h_active:
            res[amenity] = {"fc": 0.0, "dist_mediana_m": np.nan, "n_instalaciones_activas": 0}
            continue
        min_dists = []
        for u in active_origins:
            dmap = dists_by_origin[u]
            cand = [float(dmap[h]) for h in h_active if h in dmap]
            if cand:
                min_dists.append(min(cand))
        fc = len(min_dists) / n_o if n_o > 0 else np.nan
        med = float(np.median(min_dists)) if min_dists else np.nan
        res[amenity] = {
            "fc": fc,
            "dist_mediana_m": med,
            "n_instalaciones_activas": len(h_active),
        }
    return res


def indice_integrado(q_values: list[float], y_values: list[float]) -> float:
    """Calcula R_M = (1 / q_max) * integral(M(q)/M(0) dq) mediante trapecios."""
    y0 = y_values[0]
    if y0 <= 0.0:
        return 0.0
    norm_y = np.asarray(y_values, dtype=float) / float(y0)
    x = np.asarray(q_values, dtype=float)
    return float(np.trapezoid(norm_y, x) / Q_MAX)


def extraer_calles_nodo(G: nx.MultiDiGraph, node_id: int) -> str:
    """Obtiene los nombres únicos de vías entrantes y salientes a un nodo."""
    nombres: set[str] = set()
    for _, _, d in G.edges(node_id, data=True):
        nom = d.get("name")
        if isinstance(nom, list):
            nombres.update(str(x) for x in nom if x)
        elif pd.notna(nom) and nom:
            nombres.add(str(nom))
    for _, _, d in G.in_edges(node_id, data=True):
        nom = d.get("name")
        if isinstance(nom, list):
            nombres.update(str(x) for x in nom if x)
        elif pd.notna(nom) and nom:
            nombres.add(str(nom))
    return " / ".join(sorted(nombres)[:3]) if nombres else "Sin nombre registrado"


def main() -> None:
    """Orquesta todo el cálculo offline de métricas, simulaciones y sensibilidad."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with META_PATH.open("r", encoding="utf-8") as f:
        meta = json.load(f)
    verificar_integridad(meta)

    print("=" * 72)
    print("ANALISIS OFFLINE DE ROBUSTEZ VIAL Y SENSIBILIDAD (HITO 2 - TF)")
    print("=" * 72)

    gdf_polys = gpd.read_file(CAPAS_DIR / "poligonos_distritos.geojson").to_crs("EPSG:32718")
    area_lookup = dict(zip(gdf_polys["area_id"], gdf_polys["area_km2"]))

    gdf_pois = gpd.read_file(CAPAS_DIR / "pois_equipamientos.geojson")
    G_context_multi = ox.load_graphml(GRAFOS_DIR / "context.graphml")
    G_context_simple = to_simple_min_digraph(G_context_multi)

    audit_rows: list[dict[str, Any]] = []
    highway_summary: dict[str, dict[str, int]] = {}
    morfologia_rows: list[dict[str, Any]] = []
    betweenness_sens_rows: list[dict[str, Any]] = []
    centralidad_local_rows: list[dict[str, Any]] = []
    grado_dist_rows: list[dict[str, Any]] = []
    curvas_rows: list[dict[str, Any]] = []
    robustez_rows: list[dict[str, Any]] = []
    desvios_rows: list[dict[str, Any]] = []
    sens_borde_od_rows: list[dict[str, Any]] = []
    sens_ranking_rows: list[dict[str, Any]] = []
    paneles_expl_rows: list[dict[str, Any]] = []
    acceso_pois_rows: list[dict[str, Any]] = []
    paneles_guardados: dict[str, Any] = {}

    grafos_multi: dict[str, nx.MultiDiGraph] = {}
    grafos_simple: dict[str, nx.DiGraph] = {}
    grafos_undir: dict[str, nx.Graph] = {}
    articulaciones_map: dict[str, set[int]] = {}
    bc_rankings: dict[str, dict[str, list[int]]] = {}
    bc_scores_main: dict[str, dict[int, float]] = {}
    paneles_principales: dict[str, dict[str, Any]] = {}

    # ------------------------------------------------------------------
    # 1. AUDITORIA, MORFOLOGIA, CENTRALIDADES Y CONECTIVIDAD INICIAL
    # ------------------------------------------------------------------
    for area_id, area_nombre, fname in AREAS:
        print(f"\n[AREA: {area_nombre}] Cargando grafo y calculando métricas estructurales...")
        G_m = ox.load_graphml(GRAFOS_DIR / fname)
        G_s = to_simple_min_digraph(G_m)
        G_u = nx.Graph(G_m)
        grafos_multi[area_id] = G_m
        grafos_simple[area_id] = G_s
        grafos_undir[area_id] = G_u

        # Auditoría OSM
        a_rows, hw_counts = auditar_atributos_osm(G_m, area_id, area_nombre)
        audit_rows.extend(a_rows)
        highway_summary[area_id] = hw_counts

        # Morfología normalizada (ox.basic_stats usa geometría de aristas y área m2)
        area_km2 = float(area_lookup[area_id])
        area_m2 = area_km2 * 1e6
        st = ox.basic_stats(G_m, area=area_m2)

        n0 = G_s.number_of_nodes()
        m0 = G_m.number_of_edges()
        intersec = int(st["intersection_count"])
        long_fisica_km = round(float(st["street_length_total"]) / 1000.0, 2)
        k_avg_dir = round(float(st["k_avg"]), 2)
        dead_ends_pct = round(float(st["streets_per_node_proportions"].get(1, 0.0)) * 100.0, 2)
        circuity = round(float(st["circuity_avg"]), 3)

        # Distribución de grado físico simple
        deg_vals = [d for _, d in G_u.degree()]
        deg_series = pd.Series(deg_vals).value_counts().sort_index()
        for deg, cnt in deg_series.items():
            grado_dist_rows.append(
                {
                    "area_id": area_id,
                    "area": area_nombre,
                    "grado_fisico": int(deg),
                    "conteo_nodos": int(cnt),
                    "proporcion": round(float(cnt / n0), 6),
                }
            )

        # Agrupamiento, articulaciones y puentes sobre grafo físico simple no dirigido
        clustering_u = round(float(nx.average_clustering(G_u)), 4)
        artic_set = {int(x) for x in nx.articulation_points(G_u)}
        puentes_list = list(nx.bridges(G_u))
        articulaciones_map[area_id] = artic_set

        # Componentes iniciales (WCC / SCC)
        wcc_list = list(nx.weakly_connected_components(G_s))
        scc_list = list(nx.strongly_connected_components(G_s))
        max_wcc_nodes = max(wcc_list, key=len)
        max_scc_nodes = max(scc_list, key=len)
        sw0 = round((len(max_wcc_nodes) / n0) * 100.0, 2)
        ss0 = round((len(max_scc_nodes) / n0) * 100.0, 2)

        # Diámetro, distancia media y cercanía (closeness) exacta sobre la mayor SCC
        G_scc = G_s.subgraph(max_scc_nodes).copy()
        n_scc = G_scc.number_of_nodes()
        max_dist_m = 0.0
        sum_dist_m = 0.0
        sum_dist_in = {int(v): 0.0 for v in G_scc.nodes()}
        closeness_out: dict[int, float] = {}
        for u, dmap in nx.all_pairs_dijkstra_path_length(G_scc, weight="length"):
            vals = [float(d) for v, d in dmap.items() if v != u]
            if vals:
                s_u = sum(vals)
                sum_dist_m += s_u
                max_dist_m = max(max_dist_m, max(vals))
                closeness_out[int(u)] = (n_scc - 1) / s_u if s_u > 0 else 0.0
            for v, d in dmap.items():
                if v != u:
                    sum_dist_in[int(v)] += float(d)

        closeness_in = {
            v: ((n_scc - 1) / s_v if s_v > 0 else 0.0) for v, s_v in sum_dist_in.items()
        }
        diametro_km = round(max_dist_m / 1000.0, 2)
        dist_media_km = round((sum_dist_m / (n_scc * (n_scc - 1))) / 1000.0, 2) if n_scc > 1 else 0.0

        # PageRank no ponderado (la longitud es costo, no afinidad)
        pr_dict = nx.pagerank(G_s, weight=None)

        for metrica_nombre, vals_dict in [
            ("closeness_out_scc_inv_m", closeness_out),
            ("closeness_in_scc_inv_m", closeness_in),
            ("pagerank_unweighted", pr_dict),
        ]:
            arr = np.asarray(list(vals_dict.values()), dtype=float)
            centralidad_local_rows.append(
                {
                    "area_id": area_id,
                    "area": area_nombre,
                    "metrica": metrica_nombre,
                    "media": float(np.mean(arr)),
                    "mediana": float(np.median(arr)),
                    "p90": float(np.percentile(arr, 90)),
                    "maximo": float(np.max(arr)),
                }
            )

        # Betweenness ponderada por longitud: principal (k=300, seed=42) y sensibilidad (k=150)
        print(f"  -> Calculando betweenness (k=300 seed=42 y sensibilidad k=150)...")
        bc_k300 = nx.betweenness_centrality(G_s, k=min(300, n0), weight="length", seed=42)
        bc_k150_42 = nx.betweenness_centrality(G_s, k=min(150, n0), weight="length", seed=42)
        bc_k150_73 = nx.betweenness_centrality(G_s, k=min(150, n0), weight="length", seed=73)
        bc_scores_main[area_id] = {int(k): float(v) for k, v in bc_k300.items()}

        nodes_sorted = sorted(G_s.nodes())
        ref_vec = [bc_k300[n] for n in nodes_sorted]
        top20_ref = {n for n, _ in sorted(bc_k300.items(), key=lambda x: (-x[1], x[0]))[:20]}

        for label, bc_cmp in [("k150_seed42", bc_k150_42), ("k150_seed73", bc_k150_73)]:
            cmp_vec = [bc_cmp[n] for n in nodes_sorted]
            rho, _ = spearmanr(ref_vec, cmp_vec)
            top20_cmp = {n for n, _ in sorted(bc_cmp.items(), key=lambda x: (-x[1], x[0]))[:20]}
            overlap_pct = round((len(top20_ref & top20_cmp) / 20.0) * 100.0, 2)
            betweenness_sens_rows.append(
                {
                    "area_id": area_id,
                    "area": area_nombre,
                    "muestra_comparada": label,
                    "spearman_vs_k300": round(float(rho), 4),
                    "top20_comun_pct": overlap_pct,
                }
            )

        # Rankings estáticos de retiro (desempate determinístico por ID)
        rank_bc_300 = [n for n, _ in sorted(bc_k300.items(), key=lambda x: (-x[1], x[0]))]
        rank_bc_150_42 = [n for n, _ in sorted(bc_k150_42.items(), key=lambda x: (-x[1], x[0]))]
        rank_bc_150_73 = [n for n, _ in sorted(bc_k150_73.items(), key=lambda x: (-x[1], x[0]))]
        rank_deg = [n for n, _ in sorted(G_u.degree(), key=lambda x: (-x[1], x[0]))]

        bc_rankings[area_id] = {
            "k300_seed42": rank_bc_300,
            "k150_seed42": rank_bc_150_42,
            "k150_seed73": rank_bc_150_73,
            "grado": rank_deg,
        }

        morfologia_rows.append(
            {
                "area_id": area_id,
                "area": area_nombre,
                "N": n0,
                "M_dirigidas": m0,
                "area_km2": round(area_km2, 2),
                "intersecciones": intersec,
                "densidad_intersecciones_km2": round(intersec / area_km2, 2),
                "longitud_total_fisica_km": long_fisica_km,
                "densidad_vial_km_km2": round(long_fisica_km / area_km2, 2),
                "grado_medio_dir": k_avg_dir,
                "grado_medio_fisico": round(float(np.mean(deg_vals)), 2),
                "pct_extremos": dead_ends_pct,
                "circuity": circuity,
                "agrupamiento_no_dir": clustering_u,
                "articulaciones": len(artic_set),
                "puentes": len(puentes_list),
                "wcc_count": len(wcc_list),
                "scc_count": len(scc_list),
                "Sw_0_pct": sw0,
                "Ss_0_pct": ss0,
                "diametro_scc_km": diametro_km,
                "distancia_media_scc_km": dist_media_km,
            }
        )

        # Panel OD fijo principal (48 orígenes x 32 destinos)
        panel_main = construir_panel_od(G_s, 48, 32, MAIN_OD_SEED)
        paneles_principales[area_id] = panel_main
        paneles_guardados[area_id] = {
            "seed": MAIN_OD_SEED,
            "origins": panel_main["origins"],
            "dests": panel_main["dests"],
            "n_non_trivial": panel_main["n_non_trivial"],
            "n_reachable_0": panel_main["n_reachable_0"],
            "e_hat_0": panel_main["e_hat_0"],
        }

    # ------------------------------------------------------------------
    # 2. SIMULACIONES DE DEGRADACION (ALEATORIO x30, GRADO, INTERMEDIACION)
    # ------------------------------------------------------------------
    for area_id, area_nombre, _ in AREAS:
        print(f"\n[SIMULACION: {area_nombre}] Ejecutando 30 aleatorias + grado + intermediación...")
        G_s = grafos_simple[area_id]
        n0 = G_s.number_of_nodes()
        all_nodes = sorted(G_s.nodes())
        panel = paneles_principales[area_id]

        # Equipamientos por área (solo distritos y conjunta)
        if area_id == "conjunta":
            pois_area = gdf_pois
        else:
            pois_area = gdf_pois[gdf_pois["distrito"] == area_nombre]
        amenity_nodes = {
            am: {int(n) for n in pois_area[pois_area["amenity"] == am]["nearest_node"].tolist()}
            for am in ["hospital", "police"]
        }

        # Estrategias deterministas
        for est_key, est_label, order in [
            ("grado", "Grado", bc_rankings[area_id]["grado"]),
            ("intermediacion", "Intermediacion", bc_rankings[area_id]["k300_seed42"]),
        ]:
            q_effs, ss_list, sw_list, erel_list, ap_list = [], [], [], [], []
            for q in Q_GRID:
                r = int(np.floor(q * n0))
                q_eff = r / n0
                removed = set(order[:r])
                keep = [n for n in all_nodes if n not in removed]
                G_q = G_s.subgraph(keep)
                res = evaluar_estado_red(G_q, n0, panel, compute_detours=(q in (0.05, 0.10)))
                q_effs.append(q_eff)
                ss_list.append(res["ss"])
                sw_list.append(res["sw"])
                erel_list.append(res["e_rel"])
                ap_list.append(res["a_p"])

                curvas_rows.append(
                    {
                        "area_id": area_id,
                        "area": area_nombre,
                        "estrategia": est_key,
                        "estrategia_label": est_label,
                        "q_solicitado": q,
                        "q_efectivo": round(q_eff, 6),
                        "r_nodos": r,
                        "Ss": res["ss"],
                        "Ss_p025": np.nan,
                        "Ss_p975": np.nan,
                        "Sw": res["sw"],
                        "Sw_p025": np.nan,
                        "Sw_p975": np.nan,
                        "E_rel": res["e_rel"],
                        "E_rel_p025": np.nan,
                        "E_rel_p975": np.nan,
                        "A_P": res["a_p"],
                        "A_P_p025": np.nan,
                        "A_P_p975": np.nan,
                    }
                )
                if est_key == "intermediacion" and q in (0.05, 0.10):
                    desvios_rows.append(
                        {
                            "area_id": area_id,
                            "area": area_nombre,
                            "q_solicitado": q,
                            "q_efectivo_pct": round(q_eff * 100.0, 2),
                            "desvio_mediano_pct": round(res["detour_median_pct"], 2)
                            if np.isfinite(res["detour_median_pct"])
                            else np.nan,
                            "desvio_p90_pct": round(res["detour_p90_pct"], 2)
                            if np.isfinite(res["detour_p90_pct"])
                            else np.nan,
                            "pares_conservados_pct": round(res["a_p"] * 100.0, 2),
                        }
                    )
                if est_key == "intermediacion":
                    acc = evaluar_acceso_equipamientos(G_q, panel["origins"], amenity_nodes)
                    for am, vals in acc.items():
                        acceso_pois_rows.append(
                            {
                                "area_id": area_id,
                                "area": area_nombre,
                                "amenity": am,
                                "q_solicitado": q,
                                "q_efectivo": round(q_eff, 6),
                                "Fc": vals["fc"],
                                "dist_mediana_m": vals["dist_mediana_m"],
                                "n_instalaciones_activas": vals["n_instalaciones_activas"],
                            }
                        )

            robustez_rows.append(
                {
                    "area_id": area_id,
                    "area": area_nombre,
                    "retiro": est_label,
                    "R_E": round(indice_integrado(Q_GRID, erel_list), 4),
                    "R_E_p025": np.nan,
                    "R_E_p975": np.nan,
                    "R_Ss": round(indice_integrado(Q_GRID, ss_list), 4),
                    "R_Sw": round(indice_integrado(Q_GRID, sw_list), 4),
                }
            )

        # 30 realizaciones aleatorias anidadas
        seed_base = RANDOM_SEED_BASES[area_id]
        run_ss = np.zeros((N_RANDOM_RUNS, len(Q_GRID)))
        run_sw = np.zeros((N_RANDOM_RUNS, len(Q_GRID)))
        run_erel = np.zeros((N_RANDOM_RUNS, len(Q_GRID)))
        run_ap = np.zeros((N_RANDOM_RUNS, len(Q_GRID)))
        run_re = []
        run_rss = []
        run_rsw = []

        for run_idx in range(N_RANDOM_RUNS):
            rng = np.random.default_rng(seed_base + run_idx)
            perm = [int(x) for x in rng.permutation(all_nodes)]
            for q_idx, q in enumerate(Q_GRID):
                r = int(np.floor(q * n0))
                removed = set(perm[:r])
                keep = [n for n in all_nodes if n not in removed]
                G_q = G_s.subgraph(keep)
                res = evaluar_estado_red(G_q, n0, panel, compute_detours=False)
                run_ss[run_idx, q_idx] = res["ss"]
                run_sw[run_idx, q_idx] = res["sw"]
                run_erel[run_idx, q_idx] = res["e_rel"]
                run_ap[run_idx, q_idx] = res["a_p"]

            run_re.append(indice_integrado(Q_GRID, run_erel[run_idx].tolist()))
            run_rss.append(indice_integrado(Q_GRID, run_ss[run_idx].tolist()))
            run_rsw.append(indice_integrado(Q_GRID, run_sw[run_idx].tolist()))

        for q_idx, q in enumerate(Q_GRID):
            r = int(np.floor(q * n0))
            curvas_rows.append(
                {
                    "area_id": area_id,
                    "area": area_nombre,
                    "estrategia": "aleatorio",
                    "estrategia_label": "Aleatorio",
                    "q_solicitado": q,
                    "q_efectivo": round(r / n0, 6),
                    "r_nodos": r,
                    "Ss": float(np.mean(run_ss[:, q_idx])),
                    "Ss_p025": float(np.percentile(run_ss[:, q_idx], 2.5)),
                    "Ss_p975": float(np.percentile(run_ss[:, q_idx], 97.5)),
                    "Sw": float(np.mean(run_sw[:, q_idx])),
                    "Sw_p025": float(np.percentile(run_sw[:, q_idx], 2.5)),
                    "Sw_p975": float(np.percentile(run_sw[:, q_idx], 97.5)),
                    "E_rel": float(np.mean(run_erel[:, q_idx])),
                    "E_rel_p025": float(np.percentile(run_erel[:, q_idx], 2.5)),
                    "E_rel_p975": float(np.percentile(run_erel[:, q_idx], 97.5)),
                    "A_P": float(np.mean(run_ap[:, q_idx])),
                    "A_P_p025": float(np.percentile(run_ap[:, q_idx], 2.5)),
                    "A_P_p975": float(np.percentile(run_ap[:, q_idx], 97.5)),
                }
            )

        robustez_rows.append(
            {
                "area_id": area_id,
                "area": area_nombre,
                "retiro": "Aleatorio",
                "R_E": round(float(np.mean(run_re)), 4),
                "R_E_p025": round(float(np.percentile(run_re, 2.5)), 4),
                "R_E_p975": round(float(np.percentile(run_re, 97.5)), 4),
                "R_Ss": round(float(np.mean(run_rss)), 4),
                "R_Sw": round(float(np.mean(run_rsw)), 4),
            }
        )

    # ------------------------------------------------------------------
    # 3. ANALISIS DE SENSIBILIDAD (BORDE, PANEL OD, PANELES x4, RANKING)
    # ------------------------------------------------------------------
    print("\n[SENSIBILIDAD] Evaluando borde (buffer 1000m), panel independiente y ranking...")
    ctx_nodes = set(G_context_simple.nodes())
    for area_id, area_nombre, _ in AREAS:
        G_s = grafos_simple[area_id]
        n0 = G_s.number_of_nodes()
        all_nodes = sorted(G_s.nodes())
        order_bc = bc_rankings[area_id]["k300_seed42"]
        panel_main = paneles_principales[area_id]
        panel_indep = construir_panel_od(G_s, 96, 64, INDEP_OD_SEED)

        # Panel con rutas permitidas por buffer (mismos pares iniciales de panel_main)
        pairs_buf: dict[tuple[int, int], float] = {}
        for u in panel_main["origins"]:
            dists = nx.single_source_dijkstra_path_length(G_context_simple, u, weight="length")
            for v in panel_main["dests"]:
                if (u, v) in panel_main["pairs"]:
                    d_buf = dists.get(v)
                    if d_buf is not None and np.isfinite(d_buf) and d_buf > 0.0:
                        pairs_buf[(u, v)] = float(d_buf)
        panel_buffer = {
            "origins": panel_main["origins"],
            "dests": panel_main["dests"],
            "pairs": pairs_buf,
            "n_reachable_0": len(pairs_buf),
            "e_hat_0": float(np.mean([1.0 / d for d in pairs_buf.values()])) if pairs_buf else 0.0,
        }

        for q in [0.0, 0.05, 0.10]:
            r = int(np.floor(q * n0))
            removed = set(order_bc[:r])
            keep_core = [n for n in all_nodes if n not in removed]
            G_core_q = G_s.subgraph(keep_core)
            res_core = evaluar_estado_red(G_core_q, n0, panel_main, compute_detours=False)
            res_ind = evaluar_estado_red(G_core_q, n0, panel_indep, compute_detours=False)

            keep_ctx = [n for n in ctx_nodes if n not in removed]
            G_buf_q = G_context_simple.subgraph(keep_ctx)
            res_buf = evaluar_estado_red(G_buf_q, len(ctx_nodes), panel_buffer, compute_detours=False)

            for var_name, r_dict in [
                ("core", res_core),
                ("buffer_1000m", res_buf),
                ("od_independent", res_ind),
            ]:
                sens_borde_od_rows.append(
                    {
                        "area_id": area_id,
                        "area": area_nombre,
                        "variante": var_name,
                        "q_solicitado": q,
                        "q_efectivo_pct": round((r / n0) * 100.0, 2),
                        "E_rel": round(r_dict["e_rel"], 4),
                        "A_P_pct": round(r_dict["a_p"] * 100.0, 2),
                    }
                )

        # Incertidumbre del ranking a q=0.05
        r5 = int(np.floor(0.05 * n0))
        for rlabel in ["k150_seed42", "k150_seed73", "k300_seed42"]:
            removed = set(bc_rankings[area_id][rlabel][:r5])
            keep = [n for n in all_nodes if n not in removed]
            res_r = evaluar_estado_red(G_s.subgraph(keep), n0, panel_main, compute_detours=False)
            sens_ranking_rows.append(
                {
                    "area_id": area_id,
                    "area": area_nombre,
                    "ranking": rlabel,
                    "q_solicitado": 0.05,
                    "E_rel": round(res_r["e_rel"], 4),
                    "Ss_pct": round(res_r["ss"] * 100.0, 2),
                }
            )

        # 4 paneles independientes exploratorios completos (96x64, semillas 2026..2029)
        paneles_4 = [construir_panel_od(G_s, 96, 64, s) for s in EXPLORATORY_OD_SEEDS]
        for est_label, order in [
            ("Intermediacion", bc_rankings[area_id]["k300_seed42"]),
            ("Grado", bc_rankings[area_id]["grado"]),
        ]:
            re_vals = []
            for p_exp in paneles_4:
                e_curve = []
                for q in Q_GRID:
                    r = int(np.floor(q * n0))
                    removed = set(order[:r])
                    keep = [n for n in all_nodes if n not in removed]
                    res_e = evaluar_estado_red(G_s.subgraph(keep), n0, p_exp, compute_detours=False)
                    e_curve.append(res_e["e_rel"])
                re_vals.append(indice_integrado(Q_GRID, e_curve))
            paneles_expl_rows.append(
                {
                    "area_id": area_id,
                    "area": area_nombre,
                    "retiro": est_label,
                    "media_R_E": round(float(np.mean(re_vals)), 4),
                    "min_R_E": round(float(np.min(re_vals)), 4),
                    "max_R_E": round(float(np.max(re_vals)), 4),
                    "valores_por_semilla": "; ".join(
                        f"{s}:{v:.4f}" for s, v in zip(EXPLORATORY_OD_SEEDS, re_vals)
                    ),
                }
            )

    # ------------------------------------------------------------------
    # 4. CIERRES INDIVIDUALES (TOP-10 NODOS Y TOP-10 TRAMOS FISICOS)
    # ------------------------------------------------------------------
    print("\n[CIERRES INDIVIDUALES] Simulando cierre individual de Top-10 nodos y tramos en red conjunta...")
    G_conj_m = grafos_multi["conjunta"]
    G_conj_s = grafos_simple["conjunta"]
    n0_conj = G_conj_s.number_of_nodes()
    panel_conj = paneles_principales["conjunta"]
    artic_conj = articulaciones_map["conjunta"]
    top10_nodos = bc_rankings["conjunta"]["k300_seed42"][:10]
    bc_conj = bc_scores_main["conjunta"]

    cierres_nodos_rows: list[dict[str, Any]] = []
    for rank_idx, nid in enumerate(top10_nodos, 1):
        keep = [n for n in G_conj_s.nodes() if n != nid]
        res = evaluar_estado_red(G_conj_s.subgraph(keep), n0_conj, panel_conj, compute_detours=False)
        cierres_nodos_rows.append(
            {
                "ranking_bc": rank_idx,
                "node_id": nid,
                "betweenness_k300": round(bc_conj[nid], 6),
                "vias_asociadas": extraer_calles_nodo(G_conj_m, nid),
                "es_articulacion": nid in artic_conj,
                "E_rel": round(res["e_rel"], 4),
                "A_P_pct": round(res["a_p"] * 100.0, 2),
                "Ss_pct": round(res["ss"] * 100.0, 2),
            }
        )

    # Tramos físicos incidentes a los Top-10 nodos (agrupando recíprocos entre mismos extremos)
    tramos_candidatos: dict[tuple[int, int], dict[str, Any]] = {}
    G_conj_u = grafos_undir["conjunta"]
    puentes_conj_set = {tuple(sorted((int(u), int(v)))) for u, v in nx.bridges(G_conj_u)}

    for nid in top10_nodos:
        for u, v, d in list(G_conj_m.edges(nid, data=True)) + list(G_conj_m.in_edges(nid, data=True)):
            u_i, v_i = int(u), int(v)
            if u_i == v_i:
                continue
            par = (min(u_i, v_i), max(u_i, v_i))
            if par not in tramos_candidatos:
                nom = d.get("name")
                if isinstance(nom, list):
                    nom_str = ", ".join(map(str, nom))
                elif pd.notna(nom) and nom:
                    nom_str = str(nom)
                else:
                    nom_str = "Sin nombre registrado"
                tramos_candidatos[par] = {
                    "u": par[0],
                    "v": par[1],
                    "nombre_via": nom_str,
                    "longitud_m": round(float(d["length"]), 2),
                    "es_puente": par in puentes_conj_set,
                    "score_incidente": bc_conj[par[0]] + bc_conj[par[1]],
                }

    top_tramos = sorted(
        tramos_candidatos.values(),
        key=lambda item: (-item["score_incidente"], item["u"], item["v"]),
    )[:10]

    cierres_tramos_rows: list[dict[str, Any]] = []
    for idx_t, tramo in enumerate(top_tramos, 1):
        G_tramo = G_conj_s.copy()
        if G_tramo.has_edge(tramo["u"], tramo["v"]):
            G_tramo.remove_edge(tramo["u"], tramo["v"])
        if G_tramo.has_edge(tramo["v"], tramo["u"]):
            G_tramo.remove_edge(tramo["v"], tramo["u"])
        res_t = evaluar_estado_red(G_tramo, n0_conj, panel_conj, compute_detours=False)
        cierres_tramos_rows.append(
            {
                "orden": idx_t,
                "u": tramo["u"],
                "v": tramo["v"],
                "nombre_via": tramo["nombre_via"],
                "longitud_m": tramo["longitud_m"],
                "es_puente": tramo["es_puente"],
                "E_rel": round(res_t["e_rel"], 4),
                "A_P_pct": round(res_t["a_p"] * 100.0, 2),
                "Ss_pct": round(res_t["ss"] * 100.0, 2),
            }
        )

    # Continuidad con POIs en articulaciones (comparación directa con TP)
    pois_en_artic = int(gdf_pois["nearest_node"].astype(int).isin(artic_conj).sum())

    # ------------------------------------------------------------------
    # 5. EXPORTACION DE CSVs, JSON INTEGRAL Y REPORTE DE TEXTO
    # ------------------------------------------------------------------
    pd.DataFrame(audit_rows).to_csv(RESULTS_DIR / "tabla_completitud_osm.csv", index=False)
    pd.DataFrame(morfologia_rows).to_csv(RESULTS_DIR / "tabla_morfologia.csv", index=False)
    pd.DataFrame(betweenness_sens_rows).to_csv(RESULTS_DIR / "tabla_sensibilidad_betweenness.csv", index=False)
    pd.DataFrame(centralidad_local_rows).to_csv(RESULTS_DIR / "tabla_centralidades_locales.csv", index=False)
    pd.DataFrame(grado_dist_rows).to_csv(RESULTS_DIR / "distribucion_grado_fisico.csv", index=False)
    pd.DataFrame(robustez_rows).to_csv(RESULTS_DIR / "tabla_robustez_integrada.csv", index=False)
    pd.DataFrame(curvas_rows).to_csv(RESULTS_DIR / "curvas_degradacion.csv", index=False)
    pd.DataFrame(desvios_rows).to_csv(RESULTS_DIR / "tabla_desvios_od.csv", index=False)
    pd.DataFrame(sens_borde_od_rows).to_csv(RESULTS_DIR / "tabla_sensibilidad_borde_od.csv", index=False)
    pd.DataFrame(sens_ranking_rows).to_csv(RESULTS_DIR / "tabla_sensibilidad_ranking.csv", index=False)
    pd.DataFrame(paneles_expl_rows).to_csv(RESULTS_DIR / "tabla_paneles_exploratorios.csv", index=False)
    pd.DataFrame(cierres_nodos_rows).to_csv(RESULTS_DIR / "tabla_cierres_individuales_nodos.csv", index=False)
    pd.DataFrame(cierres_tramos_rows).to_csv(RESULTS_DIR / "tabla_cierres_individuales_tramos.csv", index=False)
    pd.DataFrame(acceso_pois_rows).to_csv(RESULTS_DIR / "tabla_acceso_pois.csv", index=False)

    bc_conj_rows = [
        {
            "node_id": int(nid),
            "betweenness_k300": float(bc_conj[int(nid)]),
            "es_articulacion": int(nid) in artic_conj,
            "ranking_bc": idx_r,
        }
        for idx_r, nid in enumerate(bc_rankings["conjunta"]["k300_seed42"], 1)
    ]
    pd.DataFrame(bc_conj_rows).to_csv(RESULTS_DIR / "nodos_betweenness_conjunta.csv", index=False)

    with (RESULTS_DIR / "paneles_od.json").open("w", encoding="utf-8") as f:
        json.dump(paneles_guardados, f, indent=2, ensure_ascii=False)

    resumen_json = {
        "metadata_descarga": meta,
        "morfologia": morfologia_rows,
        "completitud_osm": audit_rows,
        "top_highways_conjunta": highway_summary["conjunta"],
        "sensibilidad_betweenness": betweenness_sens_rows,
        "centralidades_locales": centralidad_local_rows,
        "robustez_integrada": robustez_rows,
        "desvios_od": desvios_rows,
        "sensibilidad_borde_od": sens_borde_od_rows,
        "sensibilidad_ranking": sens_ranking_rows,
        "paneles_exploratorios_96x64": paneles_expl_rows,
        "cierres_individuales_nodos_top10": cierres_nodos_rows,
        "cierres_individuales_tramos_top10": cierres_tramos_rows,
        "pois_resumen": {
            "total": int(len(gdf_pois)),
            "por_amenity": {str(k): int(v) for k, v in gdf_pois["amenity"].value_counts().items()},
            "dist_mediana_m": round(float(gdf_pois["dist_to_node_m"].median()), 2),
            "dist_media_m": round(float(gdf_pois["dist_to_node_m"].mean()), 2),
            "dist_max_m": round(float(gdf_pois["dist_to_node_m"].max()), 2),
            "pois_en_articulaciones_conjunta": pois_en_artic,
        },
    }
    with (RESULTS_DIR / "metricas_robustez_tf.json").open("w", encoding="utf-8") as f:
        json.dump(resumen_json, f, indent=2, ensure_ascii=False)

    # Reporte legible de texto
    rep_path = RESULTS_DIR / "reporte_metricas_tf.txt"
    with rep_path.open("w", encoding="utf-8") as f:
        f.write("=" * 84 + "\n")
        f.write("REPORTE TECNICO COMPLETO - TRABAJO FINAL (HITO 2 - EB1)\n")
        f.write(f"Extraccion OSM: {meta['fecha_extraccion_lima']} | CRS: {meta['crs_metrico']}\n")
        f.write("=" * 84 + "\n\n")
        f.write("1. SIMPLIFICACION Y REDESCARGA RESPECTO AL TP\n")
        simp = meta["simplificacion_contexto"]
        f.write(
            f"  Contexto con buffer 1 km: {simp['nodos_pre_simplify']} -> {simp['nodos_post_simplify']} nodos "
            f"(-{simp['pct_reduccion_nodos']}% nodos de geometria)\n"
        )
        f.write("\n2. MORFOLOGIA Y CONECTIVIDAD INICIAL\n")
        f.write(pd.DataFrame(morfologia_rows).to_string(index=False) + "\n")
        f.write("\n3. ROBUSTEZ INTEGRADA (q_max = 0.50)\n")
        f.write(pd.DataFrame(robustez_rows).to_string(index=False) + "\n")
        f.write("\n4. SENSIBILIDAD BORDE Y PANEL OD INDEPENDIENTE\n")
        f.write(pd.DataFrame(sens_borde_od_rows).to_string(index=False) + "\n")
        f.write("\n5. PANELES EXPLORATORIOS 96x64 (SEMILLAS 2026-2029)\n")
        f.write(pd.DataFrame(paneles_expl_rows).to_string(index=False) + "\n")
        f.write("\n6. CIERRES INDIVIDUALES TOP-10 NODOS (CONJUNTA)\n")
        f.write(pd.DataFrame(cierres_nodos_rows).to_string(index=False) + "\n")
        f.write("\n7. CIERRES INDIVIDUALES TOP-10 TRAMOS FISICOS (CONJUNTA)\n")
        f.write(pd.DataFrame(cierres_tramos_rows).to_string(index=False) + "\n")
        f.write("\n8. EQUIPAMIENTOS CRITICOS (POIs)\n")
        f.write(json.dumps(resumen_json["pois_resumen"], indent=2, ensure_ascii=False) + "\n")

    print("\n[OK] Todos los resultados del TF fueron exportados en:", RESULTS_DIR)


if __name__ == "__main__":
    main()
