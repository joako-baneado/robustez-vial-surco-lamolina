"""
Descarga reproducible y preprocesamiento espacial de la red vial urbana
(Santiago de Surco y La Molina, Lima Metropolitana) desde OpenStreetMap.

Este script genera los datos congelados del Hito 2 (TF):
- Polígonos distritales y unión metropolitana (GeoJSON).
- Red de contexto con buffer de 1,000 m (`context.graphml`).
- Redes inducidas sin buffer (`conjunta.graphml`, `surco.graphml`, `molina.graphml`).
- Capa de equipamientos críticos (`hospital`, `police`) asociada al nodo vial más cercano.
- Metadatos de procedencia, hashes SHA-256, impacto cuantitativo de `simplify=True`
  y comparación explícita respecto de la instantánea previa del Trabajo Parcial (TP).
"""

from __future__ import annotations

import datetime
import hashlib
import json
from pathlib import Path
from typing import Any

import geopandas as gpd
import networkx as nx
import numpy as np
import osmnx as ox
import pandas as pd
import shapely

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
GRAFOS_DIR = DATA_DIR / "grafos"
CAPAS_DIR = DATA_DIR / "capas"
TP_METRICS_PATH = BASE_DIR / "hito1_tp" / "metricas_robustez.json"

LUGAR_SURCO = "Santiago de Surco, Lima, Peru"
LUGAR_MOLINA = "La Molina, Lima, Peru"
CRS_GEOGRAFICO = "EPSG:4326"
CRS_METRICO = "EPSG:32718"
BUFFER_METROS = 1000.0
AMENITY_TAGS = {"amenity": ["hospital", "police"]}


def sha256_file(path: Path) -> str:
    """Calcula el hash SHA-256 de un archivo en bloques."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validar_longitudes_aristas(G: nx.MultiDiGraph, nombre: str) -> None:
    """Verifica que todas las aristas tengan longitud finita y estrictamente positiva."""
    invalidas = []
    for u, v, k, data in G.edges(keys=True, data=True):
        length = data.get("length")
        if length is None or not np.isfinite(float(length)) or float(length) <= 0.0:
            invalidas.append((u, v, k, length))
    if invalidas:
        raise ValueError(
            f"El grafo '{nombre}' contiene {len(invalidas)} aristas con longitud "
            f"no finita o <= 0. Ejemplo: {invalidas[0]}"
        )


def inducir_subgrafo_por_poligono(
    G_context: nx.MultiDiGraph,
    gdf_nodes_proj: gpd.GeoDataFrame,
    poligono_proj: shapely.Geometry,
) -> nx.MultiDiGraph:
    """Induce un subgrafo dirigido por los nodos cubiertos por el polígono métrico."""
    mask = gdf_nodes_proj.geometry.apply(lambda geom: bool(poligono_proj.covers(geom)))
    nodos_incluidos = gdf_nodes_proj.index[mask].tolist()
    return G_context.subgraph(nodos_incluidos).copy()


def limpiar_columnas_para_geojson(gdf: gpd.GeoDataFrame, columnas: list[str]) -> gpd.GeoDataFrame:
    """Conserva únicamente columnas serializables en GeoJSON y convierte tipos complejos."""
    cols_existentes = [c for c in columnas if c in gdf.columns]
    out = gdf[cols_existentes + ["geometry"]].copy()
    for col in cols_existentes:
        out[col] = out[col].apply(
            lambda v: ", ".join(map(str, v)) if isinstance(v, (list, tuple, set)) else v
        )
    return out


def construir_comparacion_tp(
    tp_path: Path,
    G_conjunta: nx.MultiDiGraph,
    G_surco: nx.MultiDiGraph,
    G_molina: nx.MultiDiGraph,
    poi_counts: dict[str, int],
    total_pois: int,
    fecha_tf_utc: str,
) -> dict[str, Any]:
    """Documenta diferencias entre la nueva descarga del TF y la instantánea del TP."""
    comparacion: dict[str, Any] = {
        "motivo_redescarga": (
            "En el Hito 1 (TP) se descargaron tres grafos independientes mediante "
            "ox.graph_from_place(..., simplify=True) sin margen territorial. Para el Hito 2 (TF) "
            "se requiere una única instantánea común con buffer de 1,000 m, retain_all=True y "
            "descarga inicial sin simplificar (simplify=False) para auditar el efecto de la "
            "simplificación, garantizar consistencia topológica exacta entre la red conjunta y "
            "los subgrafos distritales, y ejecutar el análisis de sensibilidad de borde."
        ),
        "tf_snapshot_utc": fecha_tf_utc,
        "tf_conteos": {
            "conjunta": {"nodos": G_conjunta.number_of_nodes(), "aristas": G_conjunta.number_of_edges()},
            "surco": {"nodos": G_surco.number_of_nodes(), "aristas": G_surco.number_of_edges()},
            "molina": {"nodos": G_molina.number_of_nodes(), "aristas": G_molina.number_of_edges()},
            "pois_total": total_pois,
            "pois_por_amenity": poi_counts,
        },
    }
    if tp_path.exists():
        with tp_path.open("r", encoding="utf-8") as f:
            tp_data = json.load(f)
        tp_morf = tp_data.get("comparativa_morfologica", {})
        comparacion["tp_snapshot_fecha"] = tp_data.get("metadata", {}).get("fecha_extraccion")
        comparacion["tp_conteos"] = {
            "conjunta": {
                "nodos": tp_morf.get("red_conjunta", {}).get("nodos"),
                "aristas": tp_morf.get("red_conjunta", {}).get("aristas"),
            },
            "surco": {
                "nodos": tp_morf.get("surco", {}).get("nodos"),
                "aristas": tp_morf.get("surco", {}).get("aristas"),
            },
            "molina": {
                "nodos": tp_morf.get("la_molina", {}).get("nodos"),
                "aristas": tp_morf.get("la_molina", {}).get("aristas"),
            },
            "pois_total": tp_data.get("infraestructura_critica_poi", {}).get("total_pois"),
            "pois_por_amenity": tp_data.get("infraestructura_critica_poi", {}).get("por_amenity"),
        }
    return comparacion


def main() -> None:
    """Ejecuta la descarga desde OSM, proyección, inducción de subgrafos y exportación."""
    GRAFOS_DIR.mkdir(parents=True, exist_ok=True)
    CAPAS_DIR.mkdir(parents=True, exist_ok=True)

    ox.settings.use_cache = True
    ox.settings.cache_folder = str(BASE_DIR / "cache")
    ox.settings.log_console = True
    ox.settings.requests_timeout = 60

    print("=" * 72)
    print("DESCARGA Y PREPROCESAMIENTO REPRODUCIBLE OSM (TF - HITO 2)")
    print("=" * 72)

    # 1. Polígonos administrativos en Nominatim y proyección métrica UTM 18S
    print("[1/5] Descargando polígonos de Santiago de Surco y La Molina...")
    gdf_surco_wgs = ox.geocode_to_gdf(LUGAR_SURCO)
    gdf_molina_wgs = ox.geocode_to_gdf(LUGAR_MOLINA)

    gdf_surco_proj = gdf_surco_wgs.to_crs(CRS_METRICO)
    gdf_molina_proj = gdf_molina_wgs.to_crs(CRS_METRICO)

    poly_surco_proj = gdf_surco_proj.geometry.union_all()
    poly_molina_proj = gdf_molina_proj.geometry.union_all()
    poly_union_proj = shapely.union_all([poly_surco_proj, poly_molina_proj])
    poly_buffer_proj = poly_union_proj.buffer(BUFFER_METROS)

    poly_union_wgs = (
        gpd.GeoSeries([poly_union_proj], crs=CRS_METRICO).to_crs(CRS_GEOGRAFICO).iloc[0]
    )
    poly_buffer_wgs = (
        gpd.GeoSeries([poly_buffer_proj], crs=CRS_METRICO).to_crs(CRS_GEOGRAFICO).iloc[0]
    )

    gdf_poligonos_proj = gpd.GeoDataFrame(
        [
            {
                "area_id": "surco",
                "nombre": "Santiago de Surco",
                "area_km2": round(float(poly_surco_proj.area / 1e6), 4),
                "geometry": poly_surco_proj,
            },
            {
                "area_id": "molina",
                "nombre": "La Molina",
                "area_km2": round(float(poly_molina_proj.area / 1e6), 4),
                "geometry": poly_molina_proj,
            },
            {
                "area_id": "conjunta",
                "nombre": "Surco y La Molina",
                "area_km2": round(float(poly_union_proj.area / 1e6), 4),
                "geometry": poly_union_proj,
            },
            {
                "area_id": "context_buffer_1000m",
                "nombre": "Dominio con buffer 1000 m",
                "area_km2": round(float(poly_buffer_proj.area / 1e6), 4),
                "geometry": poly_buffer_proj,
            },
        ],
        crs=CRS_METRICO,
    )

    # 2. Descarga inicial sin simplificar y con retain_all=True
    print("[2/5] Descargando red vial 'drive' (simplify=False, retain_all=True) sobre buffer 1 km...")
    G_raw = ox.graph_from_polygon(
        poly_buffer_wgs,
        network_type="drive",
        simplify=False,
        retain_all=True,
    )
    n_pre_simplify = G_raw.number_of_nodes()
    m_pre_simplify = G_raw.number_of_edges()
    print(f"  -> Pre-simplificación (contexto): N={n_pre_simplify}, M={m_pre_simplify}")

    # Simplificar una sola vez y proyectar a EPSG:32718
    G_simp = ox.simplify_graph(G_raw)
    G_context = ox.project_graph(G_simp, to_crs=CRS_METRICO)
    n_post_simplify = G_context.number_of_nodes()
    m_post_simplify = G_context.number_of_edges()
    print(f"  -> Post-simplificación (contexto): N={n_post_simplify}, M={m_post_simplify}")
    validar_longitudes_aristas(G_context, "context")

    # 3. Inducción de subgrafos sobre una misma instantánea
    print("[3/5] Induciendo subgrafos (conjunta, surco, molina)...")
    gdf_nodes_ctx = ox.graph_to_gdfs(G_context, edges=False)
    G_conjunta = inducir_subgrafo_por_poligono(G_context, gdf_nodes_ctx, poly_union_proj)
    G_surco = inducir_subgrafo_por_poligono(G_context, gdf_nodes_ctx, poly_surco_proj)
    G_molina = inducir_subgrafo_por_poligono(G_context, gdf_nodes_ctx, poly_molina_proj)

    for nombre, g in [("conjunta", G_conjunta), ("surco", G_surco), ("molina", G_molina)]:
        validar_longitudes_aristas(g, nombre)
        print(f"  -> {nombre}: N={g.number_of_nodes()}, M={g.number_of_edges()}")

    # 4. Descarga y asociación espacial de equipamientos (POI)
    print("[4/5] Descargando y asociando equipamientos críticos (hospital, police)...")
    pois_raw = ox.features_from_polygon(poly_union_wgs, tags=AMENITY_TAGS)
    pois_proj = pois_raw.to_crs(CRS_METRICO).copy()
    pois_proj = pois_proj[pois_proj["amenity"].isin(["hospital", "police"])].copy()

    # Punto representativo interior para polígonos y multipolígonos
    pois_proj["rep_point"] = pois_proj.geometry.apply(
        lambda geom: geom if geom.geom_type == "Point" else geom.representative_point()
    )
    # Filtrar estrictamente puntos representativos dentro de la unión distrital
    dentro_union = pois_proj["rep_point"].apply(lambda pt: bool(poly_union_proj.covers(pt)))
    pois_proj = pois_proj[dentro_union].copy()

    nearest_nodes = ox.distance.nearest_nodes(
        G_conjunta,
        X=pois_proj["rep_point"].x.to_numpy(),
        Y=pois_proj["rep_point"].y.to_numpy(),
    )
    pois_proj["nearest_node"] = [int(n) for n in nearest_nodes]
    pois_proj["utm_x"] = [round(float(pt.x), 3) for pt in pois_proj["rep_point"]]
    pois_proj["utm_y"] = [round(float(pt.y), 3) for pt in pois_proj["rep_point"]]

    distancias = []
    distritos = []
    for _, row in pois_proj.iterrows():
        nid = row["nearest_node"]
        nx_utm = float(G_conjunta.nodes[nid]["x"])
        ny_utm = float(G_conjunta.nodes[nid]["y"])
        pt = row["rep_point"]
        dist = float(np.hypot(pt.x - nx_utm, pt.y - ny_utm))
        distancias.append(round(dist, 3))
        if poly_surco_proj.covers(pt):
            distritos.append("Santiago de Surco")
        elif poly_molina_proj.covers(pt):
            distritos.append("La Molina")
        else:
            distritos.append("Limitrofe")

    pois_proj["dist_to_node_m"] = distancias
    pois_proj["distrito"] = distritos
    pois_proj["osm_id"] = [str(idx) for idx in pois_proj.index]
    if "name" not in pois_proj.columns:
        pois_proj["name"] = None
    pois_proj["name"] = pois_proj["name"].fillna("Sin nombre registrado")
    pois_proj = pois_proj.set_geometry("rep_point")

    poi_counts = {str(k): int(v) for k, v in pois_proj["amenity"].value_counts().items()}
    print(f"  -> Total POIs asociados: {len(pois_proj)} {poi_counts}")

    # 5. Guardar GraphML, GeoJSON y metadatos SHA-256
    print("[5/5] Guardando artefactos congelados y metadatos...")
    grafos_map = {
        "conjunta.graphml": G_conjunta,
        "context.graphml": G_context,
        "surco.graphml": G_surco,
        "molina.graphml": G_molina,
    }
    hashes: dict[str, str] = {}
    for fname, grafo in grafos_map.items():
        fpath = GRAFOS_DIR / fname
        ox.save_graphml(grafo, filepath=fpath)
        hashes[f"data/grafos/{fname}"] = sha256_file(fpath)

    poly_geojson_path = CAPAS_DIR / "poligonos_distritos.geojson"
    gdf_poligonos_wgs = limpiar_columnas_para_geojson(
        gdf_poligonos_proj.to_crs(CRS_GEOGRAFICO),
        ["area_id", "nombre", "area_km2"],
    )
    gdf_poligonos_wgs.to_file(poly_geojson_path, driver="GeoJSON")
    hashes["data/capas/poligonos_distritos.geojson"] = sha256_file(poly_geojson_path)

    pois_geojson_path = CAPAS_DIR / "pois_equipamientos.geojson"
    gdf_pois_wgs = limpiar_columnas_para_geojson(
        pois_proj.to_crs(CRS_GEOGRAFICO),
        ["osm_id", "amenity", "name", "distrito", "nearest_node", "dist_to_node_m", "utm_x", "utm_y"],
    )
    gdf_pois_wgs.to_file(pois_geojson_path, driver="GeoJSON")
    hashes["data/capas/pois_equipamientos.geojson"] = sha256_file(pois_geojson_path)

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    now_lima = now_utc.astimezone(datetime.timezone(datetime.timedelta(hours=-5)))

    nodos_reducidos = n_pre_simplify - n_post_simplify
    pct_reduccion_nodos = round((nodos_reducidos / n_pre_simplify) * 100.0, 2)

    metadata = {
        "fecha_extraccion_utc": now_utc.isoformat(),
        "fecha_extraccion_lima": now_lima.isoformat(),
        "crs_geografico": CRS_GEOGRAFICO,
        "crs_metrico": CRS_METRICO,
        "consultas_osm": {
            "distritos": [LUGAR_SURCO, LUGAR_MOLINA],
            "network_type": "drive",
            "retain_all": True,
            "buffer_metros": BUFFER_METROS,
            "poi_tags": AMENITY_TAGS,
            "fuente": "OpenStreetMap / Overpass API / Nominatim (ODbL)",
        },
        "simplificacion_contexto": {
            "nodos_pre_simplify": n_pre_simplify,
            "aristas_pre_simplify": m_pre_simplify,
            "nodos_post_simplify": n_post_simplify,
            "aristas_post_simplify": m_post_simplify,
            "nodos_eliminados_geometria": nodos_reducidos,
            "pct_reduccion_nodos": pct_reduccion_nodos,
        },
        "versiones_entorno": {
            "osmnx": ox.__version__,
            "networkx": nx.__version__,
            "geopandas": gpd.__version__,
            "shapely": shapely.__version__,
            "numpy": np.__version__,
            "pandas": pd.__version__,
        },
        "hashes_sha256": hashes,
        "comparacion_con_tp": construir_comparacion_tp(
            TP_METRICS_PATH,
            G_conjunta,
            G_surco,
            G_molina,
            poi_counts,
            len(pois_proj),
            now_utc.isoformat(),
        ),
    }

    meta_path = DATA_DIR / "metadata_descarga.json"
    with meta_path.open("w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    print("  -> Metadatos y hashes guardados en:", meta_path)
    print("=" * 72)


if __name__ == "__main__":
    main()
