"""
Generación de cartografía y figuras científicas (300 DPI) para el Hito 2 (TF).

Lee exclusivamente los archivos congelados en `data/` y produce las 9 figuras
en `figures/` con barra de escala, flecha de norte, leyenda, CRS y atribución OSM.
"""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import osmnx as ox
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
GRAFOS_DIR = DATA_DIR / "grafos"
CAPAS_DIR = DATA_DIR / "capas"
RESULTS_DIR = DATA_DIR / "resultados"
FIGURES_DIR = BASE_DIR / "figures"

CRS_METRICO = "EPSG:32718"
ATTRIBUTION = "UTM 18S · EPSG:32718 | © OpenStreetMap contributors | elaboración propia"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.titlesize": 11,
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 8.5,
        "figure.dpi": 300,
    }
)


def agregar_elementos_mapa(
    ax: plt.Axes,
    bounds: tuple[float, float, float, float],
    scale_km: float = 2.0,
) -> None:
    """Agrega barra de escala métrica, flecha de norte y atribución cartográfica."""
    minx, miny, maxx, maxy = bounds
    dx = maxx - minx
    dy = maxy - miny
    pad_x = dx * 0.04
    pad_y = dy * 0.04
    ax.set_xlim(minx - pad_x, maxx + pad_x)
    ax.set_ylim(miny - pad_y * 1.6, maxy + pad_y)
    ax.set_aspect("equal")
    ax.set_axis_off()

    # Barra de escala (2 km = 2000 m)
    bar_len = scale_km * 1000.0
    x0 = minx + dx * 0.02
    y0 = miny - dy * 0.015
    ax.plot([x0, x0 + bar_len], [y0, y0], color="#1f2937", linewidth=2.5, solid_capstyle="butt")
    ax.text(
        x0 + bar_len / 2.0,
        y0 + dy * 0.012,
        f"{int(scale_km)} km",
        ha="center",
        va="bottom",
        fontsize=8.5,
        fontweight="bold",
        color="#1f2937",
    )

    # Flecha de norte
    nx_pos = maxx - dx * 0.04
    ny_top = maxy - dy * 0.02
    ny_bot = maxy - dy * 0.09
    ax.annotate(
        "N",
        xy=(nx_pos, ny_top),
        xytext=(nx_pos, ny_bot),
        arrowprops={"arrowstyle": "-|>", "color": "#1f2937", "lw": 1.6},
        ha="center",
        va="top",
        fontsize=9,
        fontweight="bold",
        color="#1f2937",
    )

    # Pie cartográfico
    ax.text(
        0.01,
        -0.02,
        ATTRIBUTION,
        transform=ax.transAxes,
        fontsize=7.5,
        color="#4b5563",
        ha="left",
        va="top",
    )


def fig01_mapa_area_estudio(
    gdf_polys: gpd.GeoDataFrame,
    gdf_edges: gpd.GeoDataFrame,
    gdf_pois: gpd.GeoDataFrame,
) -> None:
    """Mapa 1: Área de estudio, red vial y equipamientos OSM."""
    fig, ax = plt.subplots(figsize=(7.2, 6.8))
    surco = gdf_polys[gdf_polys["area_id"] == "surco"]
    molina = gdf_polys[gdf_polys["area_id"] == "molina"]
    union = gdf_polys[gdf_polys["area_id"] == "conjunta"]

    surco.plot(ax=ax, color="#dbeafe", edgecolor="#475569", linewidth=0.9, zorder=1)
    molina.plot(ax=ax, color="#f5e6dc", edgecolor="#475569", linewidth=0.9, zorder=1)
    gdf_edges.plot(ax=ax, color="#64748b", linewidth=0.35, alpha=0.8, zorder=2)

    hosp = gdf_pois[gdf_pois["amenity"] == "hospital"]
    sec = gdf_pois[gdf_pois["amenity"] == "police"]
    if not hosp.empty:
        ax.scatter(hosp["utm_x"], hosp["utm_y"], marker="+", color="#dc2626", s=65, linewidths=2.0, zorder=5)
    if not sec.empty:
        ax.scatter(sec["utm_x"], sec["utm_y"], marker="^", color="#1d4ed8", s=34, edgecolors="white", linewidths=0.45, zorder=4)

    handles = [
        Line2D([0], [0], marker="+", color="w", markeredgecolor="#dc2626", markersize=8, markeredgewidth=1.8, label=f"Hospital OSM (n={len(hosp)})"),
        Line2D([0], [0], marker="^", color="w", markerfacecolor="#1d4ed8", markersize=7, label=f"Seguridad OSM (n={len(sec)})"),
        Patch(facecolor="#dbeafe", edgecolor="#475569", label="Santiago de Surco"),
        Patch(facecolor="#f5e6dc", edgecolor="#475569", label="La Molina"),
    ]
    ax.legend(handles=handles, loc="lower right", frameon=True, facecolor="white", framealpha=0.92)
    ax.set_title("Área de estudio y equipamientos registrados", fontweight="bold", pad=10)
    agregar_elementos_mapa(ax, tuple(union.total_bounds))
    fig.savefig(FIGURES_DIR / "fig01_area_estudio_equipamientos.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig02_mapa_betweenness(
    gdf_polys: gpd.GeoDataFrame,
    gdf_nodes: gpd.GeoDataFrame,
    gdf_edges: gpd.GeoDataFrame,
    df_bc: pd.DataFrame,
) -> None:
    """Mapa 2: Concentración de rutas mínimas potenciales (betweenness k=300)."""
    fig, ax = plt.subplots(figsize=(7.5, 6.8))
    union = gdf_polys[gdf_polys["area_id"] == "conjunta"]
    union.plot(ax=ax, color="#f8fafc", edgecolor="#64748b", linewidth=0.8, zorder=1)
    gdf_edges.plot(ax=ax, color="#cbd5e1", linewidth=0.3, zorder=2)

    nodes_bc = gdf_nodes.merge(df_bc, left_index=True, right_on="node_id", how="left")
    nodes_bc = nodes_bc.sort_values("betweenness_k300")
    sc = ax.scatter(
        nodes_bc.geometry.x,
        nodes_bc.geometry.y,
        c=nodes_bc["betweenness_k300"],
        cmap="inferno",
        s=np.where(nodes_bc["betweenness_k300"] > 0.08, 12, 3.5),
        alpha=0.85,
        zorder=3,
    )
    cbar = fig.colorbar(sc, ax=ax, fraction=0.03, pad=0.02, shrink=0.7)
    cbar.set_label("Intermediación normalizada · k=300")

    ax.set_title("Concentración de rutas mínimas potenciales", fontweight="bold", pad=10)
    agregar_elementos_mapa(ax, tuple(union.total_bounds))
    fig.savefig(FIGURES_DIR / "fig02_betweenness_corredores.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig06_mapa_fragmentacion_5pct(
    gdf_polys: gpd.GeoDataFrame,
    G_conj: nx.MultiDiGraph,
    gdf_nodes: gpd.GeoDataFrame,
    gdf_edges: gpd.GeoDataFrame,
    df_bc: pd.DataFrame,
) -> None:
    """Mapa 3: Fragmentación espacial ante 5% de retiros por intermediación."""
    n0 = G_conj.number_of_nodes()
    r5 = int(np.floor(0.05 * n0))
    removed_ids = set(df_bc.sort_values("ranking_bc").head(r5)["node_id"].astype(int).tolist())
    keep_ids = [int(n) for n in G_conj.nodes() if int(n) not in removed_ids]
    G_rem = G_conj.subgraph(keep_ids)
    sccs = sorted(nx.strongly_connected_components(G_rem), key=len, reverse=True)
    max_scc = set(int(x) for x in sccs[0]) if sccs else set()

    fig, ax = plt.subplots(figsize=(7.2, 6.8))
    union = gdf_polys[gdf_polys["area_id"] == "conjunta"]
    union.plot(ax=ax, color="#f8fafc", edgecolor="#64748b", linewidth=0.8, zorder=1)
    gdf_edges.plot(ax=ax, color="#cbd5e1", linewidth=0.28, zorder=2)

    pts_scc = gdf_nodes.loc[gdf_nodes.index.isin(max_scc)]
    pts_other = gdf_nodes.loc[gdf_nodes.index.isin(set(keep_ids) - max_scc)]
    pts_rem = gdf_nodes.loc[gdf_nodes.index.isin(removed_ids)]

    pts_scc.plot(ax=ax, color="#64748b", markersize=1.4, alpha=0.65, zorder=3)
    pts_other.plot(ax=ax, color="#2563eb", markersize=2.6, alpha=0.85, zorder=4)
    pts_rem.plot(ax=ax, marker="x", color="#dc2626", markersize=11, linewidths=0.95, zorder=5)

    handles = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#64748b", markersize=5, label=f"Mayor componente fuerte (n={len(pts_scc)})"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#2563eb", markersize=5, label=f"Otros componentes (n={len(pts_other)})"),
        Line2D([0], [0], marker="x", color="#dc2626", linestyle="None", markersize=6, label=f"Intersecciones retiradas (n={len(pts_rem)})"),
    ]
    ax.legend(handles=handles, loc="lower right", frameon=True, facecolor="white", framealpha=0.92)
    ax.set_title("Fragmentación ante 5% de retiros por intermediación", fontweight="bold", pad=10)
    agregar_elementos_mapa(ax, tuple(union.total_bounds))
    fig.savefig(FIGURES_DIR / "fig06_fragmentacion_5pct.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def graficar_curvas_3_paneles(
    df_curvas: pd.DataFrame,
    metric_col: str,
    p025_col: str,
    p975_col: str,
    ylabel: str,
    out_name: str,
) -> None:
    """Genera una figura de 3 subgráficos (Conjunta, Surco, La Molina) para una métrica."""
    areas = [
        ("conjunta", "Surco y La Molina"),
        ("surco", "Santiago de Surco"),
        ("molina", "La Molina"),
    ]
    colors = {
        "aleatorio": "#2f4f4f",
        "grado": "#1f6feb",
        "intermediacion": "#d95f02",
    }
    labels = {
        "aleatorio": "Fallas aleatorias",
        "grado": "Retiro por grado",
        "intermediacion": "Retiro por intermediación",
    }

    fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.6), sharey=True)
    for idx, (area_id, titulo) in enumerate(areas):
        ax = axes[idx]
        sub = df_curvas[df_curvas["area_id"] == area_id]
        for est in ["aleatorio", "grado", "intermediacion"]:
            d = sub[sub["estrategia"] == est].sort_values("q_solicitado")
            x = d["q_solicitado"] * 100.0
            y = d[metric_col]
            ax.plot(x, y, color=colors[est], linewidth=1.7, label=labels[est])
            if est == "aleatorio" and d[p025_col].notna().any():
                ax.fill_between(x, d[p025_col], d[p975_col], color=colors[est], alpha=0.16)
        ax.set_title(titulo, fontweight="bold")
        ax.set_xlabel("Nodos retirados (%)")
        ax.set_xlim(0, 50)
        ax.set_ylim(-0.02, 1.04)
        ax.grid(True, linestyle=":", alpha=0.5)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        if idx == 0:
            ax.set_ylabel(ylabel)

    handles, leg_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, leg_labels, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / out_name, dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig07_acceso_equipamientos(df_acc: pd.DataFrame) -> None:
    """Gráfico de acceso potencial Fc(q) a hospitales y seguridad."""
    fig, axes = plt.subplots(1, 2, figsize=(8.8, 3.6), sharey=True)
    panels = [("hospital", "Hospitales OSM"), ("police", "Seguridad OSM")]
    styles = [("surco", "Santiago de Surco", "#1f6feb"), ("molina", "La Molina", "#d95f02")]

    for idx, (am, titulo) in enumerate(panels):
        ax = axes[idx]
        for area_id, label, color in styles:
            d = df_acc[(df_acc["area_id"] == area_id) & (df_acc["amenity"] == am)].sort_values("q_solicitado")
            ax.plot(d["q_solicitado"] * 100.0, d["Fc"], color=color, linewidth=1.8, label=label)
        ax.set_title(titulo, fontweight="bold")
        ax.set_xlabel("Nodos retirados (%)")
        ax.set_xlim(0, 50)
        ax.set_ylim(-0.02, 1.04)
        ax.grid(True, linestyle=":", alpha=0.5)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        if idx == 0:
            ax.set_ylabel("Orígenes con equipamiento alcanzable ($F_c$)")
        if idx == 1:
            ax.legend(loc="upper right", frameon=True, facecolor="white")

    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig07_acceso_equipamientos.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def fig09_distribucion_grado(df_deg: pd.DataFrame) -> None:
    """Gráfico de distribución del grado del grafo físico simple."""
    fig, ax = plt.subplots(figsize=(6.2, 4.0))
    for area_id, label, color in [("surco", "Santiago de Surco", "#1f6feb"), ("molina", "La Molina", "#d95f02")]:
        d = df_deg[df_deg["area_id"] == area_id].sort_values("grado_fisico")
        ax.plot(d["grado_fisico"], d["proporcion"], marker="o", linewidth=1.8, color=color, label=label)

    ax.set_xlabel("Grado del grafo físico simple")
    ax.set_ylabel("Proporción de nodos")
    ax.set_title("Distribución del grado físico simple", fontweight="bold")
    ax.grid(True, linestyle=":", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "fig09_distribucion_grado.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    """Genera todas las figuras del TF a partir de los datos congelados."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    print("Cargando capas y resultados congelados para generar figuras...")

    gdf_polys = gpd.read_file(CAPAS_DIR / "poligonos_distritos.geojson").to_crs(CRS_METRICO)
    gdf_pois = gpd.read_file(CAPAS_DIR / "pois_equipamientos.geojson").to_crs(CRS_METRICO)
    G_conj = ox.load_graphml(GRAFOS_DIR / "conjunta.graphml")
    gdf_nodes, gdf_edges = ox.graph_to_gdfs(G_conj)

    df_bc = pd.read_csv(RESULTS_DIR / "nodos_betweenness_conjunta.csv")
    df_curvas = pd.read_csv(RESULTS_DIR / "curvas_degradacion.csv")
    df_acc = pd.read_csv(RESULTS_DIR / "tabla_acceso_pois.csv")
    df_deg = pd.read_csv(RESULTS_DIR / "distribucion_grado_fisico.csv")

    fig01_mapa_area_estudio(gdf_polys, gdf_edges, gdf_pois)
    fig02_mapa_betweenness(gdf_polys, gdf_nodes, gdf_edges, df_bc)
    graficar_curvas_3_paneles(
        df_curvas, "Ss", "Ss_p025", "Ss_p975", "Componente fuerte / $N_0$", "fig03_degradacion_scc.png"
    )
    graficar_curvas_3_paneles(
        df_curvas, "E_rel", "E_rel_p025", "E_rel_p975", "Eficiencia relativa ($\\widetilde{E}_P$)", "fig04_eficiencia_od.png"
    )
    graficar_curvas_3_paneles(
        df_curvas, "A_P", "A_P_p025", "A_P_p975", "Conexiones OD conservadas ($A_P$)", "fig05_conexiones_od.png"
    )
    fig06_mapa_fragmentacion_5pct(gdf_polys, G_conj, gdf_nodes, gdf_edges, df_bc)
    fig07_acceso_equipamientos(df_acc)
    graficar_curvas_3_paneles(
        df_curvas, "Sw", "Sw_p025", "Sw_p975", "Componente débil / $N_0$", "fig08_degradacion_wcc.png"
    )
    fig09_distribucion_grado(df_deg)

    print("[OK] 9 figuras generadas en 300 DPI dentro de:", FIGURES_DIR)


if __name__ == "__main__":
    main()
