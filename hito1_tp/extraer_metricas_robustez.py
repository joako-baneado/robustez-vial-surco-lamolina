import os
import sys
import json
import datetime
import random
import numpy as np
import pandas as pd
import geopandas as gpd
import networkx as nx
import osmnx as ox

# Fijar semillas para reproducibilidad
random.seed(42)
np.random.seed(42)

print("=" * 70)
print("EXTRACTOR DE MÉTRICAS Y ANÁLISIS DE ROBUSTEZ VIAL (HITO 1 - EA1)")
print("Curso: Complex Networks | Tema 3: Robustez y Vulnerabilidad")
print("=" * 70)

# Configuración de OSMnx
ox.settings.use_cache = True
ox.settings.log_console = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LUGAR_SURCO = "Santiago de Surco, Lima, Peru"
LUGAR_MOLINA = "La Molina, Lima, Peru"
LUGARES_CONJUNTO = [LUGAR_SURCO, LUGAR_MOLINA]
CRS_METRICO = "EPSG:32718"  # UTM 18S para Lima

timestamp_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
print(f"Timestamp: {timestamp_str}")
print(f"OSMnx versión: {ox.__version__}")
print(f"NetworkX versión: {nx.__version__}")

# -------------------------------------------------------------
# 1. DESCARGA, SIMPLIFICACIÓN Y PROYECCIÓN
# -------------------------------------------------------------
print("\n[1/5] Descargando y proyectando redes viales...")

print("  -> Descargando red conjunta (Surco + La Molina)...")
G_conjunto = ox.graph_from_place(LUGARES_CONJUNTO, network_type='drive', simplify=True)
G_conjunto_proj = ox.project_graph(G_conjunto, to_crs=CRS_METRICO)

path_conjunto_graphml = os.path.join(BASE_DIR, "grafo_surco_lamolina_proyectado.graphml")
ox.save_graphml(G_conjunto_proj, filepath=path_conjunto_graphml)
print(f"  -> Guardado: {path_conjunto_graphml}")

print("  -> Descargando red individual Santiago de Surco...")
G_surco = ox.graph_from_place(LUGAR_SURCO, network_type='drive', simplify=True)
G_surco_proj = ox.project_graph(G_surco, to_crs=CRS_METRICO)

print("  -> Descargando red individual La Molina...")
G_molina = ox.graph_from_place(LUGAR_MOLINA, network_type='drive', simplify=True)
G_molina_proj = ox.project_graph(G_molina, to_crs=CRS_METRICO)

# Polígonos de límites distritales
gdf_surco_poly = ox.geocode_to_gdf(LUGAR_SURCO).to_crs(CRS_METRICO)
gdf_molina_poly = ox.geocode_to_gdf(LUGAR_MOLINA).to_crs(CRS_METRICO)
gdf_conjunto_poly = ox.geocode_to_gdf(LUGARES_CONJUNTO).to_crs(CRS_METRICO)

area_surco_km2 = gdf_surco_poly.geometry.area.sum() / 1e6
area_molina_km2 = gdf_molina_poly.geometry.area.sum() / 1e6
area_conjunto_km2 = gdf_conjunto_poly.geometry.area.sum() / 1e6

# -------------------------------------------------------------
# 2. EVALUACIÓN DE CALIDAD Y COMPLETITUD DE OSM
# -------------------------------------------------------------
print("\n[2/5] Evaluando completitud y atributos de OpenStreetMap...")
gdf_nodes, gdf_edges = ox.graph_to_gdfs(G_conjunto_proj)

total_edges = len(gdf_edges)
attrs_evaluar = ['name', 'highway', 'maxspeed', 'lanes', 'oneway']
completitud_stats = {}

for col in attrs_evaluar:
    if col in gdf_edges.columns:
        # Algunos atributos pueden tener listas o strings
        missing_count = int(gdf_edges[col].isna().sum())
        missing_pct = float((missing_count / total_edges) * 100)
    else:
        missing_count = total_edges
        missing_pct = 100.0
    completitud_stats[col] = {
        'total': total_edges,
        'faltantes': missing_count,
        'presentes': total_edges - missing_count,
        'pct_faltantes': round(missing_pct, 2),
        'pct_presentes': round(100.0 - missing_pct, 2)
    }

# Frecuencia de tipos de vía (highway)
highway_series = gdf_edges['highway'].explode()
highway_counts = highway_series.value_counts().head(8).to_dict()

# -------------------------------------------------------------
# 3. CARACTERIZACIÓN MORFOLÓGICA COMPARADA (SURCO vs LA MOLINA)
# -------------------------------------------------------------
print("\n[3/5] Calculando morfología comparativa...")

def obtener_metricas_distrito(nombre, g_proj, area_km2):
    st = ox.basic_stats(g_proj)
    n = st['n']
    m = st['m']
    intersec = st['intersection_count']
    length_km = st['street_length_total'] / 1000.0
    k_avg = st['k_avg']
    circuity = st['circuity_avg']
    dead_ends_pct = st['streets_per_node_proportions'].get(1, 0.0) * 100.0
    
    return {
        'distrito': nombre,
        'area_km2': round(area_km2, 2),
        'nodos': n,
        'aristas': m,
        'intersecciones': intersec,
        'densidad_intersecciones_km2': round(intersec / area_km2, 2),
        'longitud_total_km': round(length_km, 2),
        'densidad_vial_km_km2': round(length_km / area_km2, 2),
        'grado_medio_k': round(k_avg, 2),
        'pct_dead_ends': round(dead_ends_pct, 2),
        'circuity_promedio': round(circuity, 2)
    }

metrics_surco = obtener_metricas_distrito("Santiago de Surco", G_surco_proj, area_surco_km2)
metrics_molina = obtener_metricas_distrito("La Molina", G_molina_proj, area_molina_km2)
metrics_conjunto = obtener_metricas_distrito("Red Conjunta (Surco + La Molina)", G_conjunto_proj, area_conjunto_km2)

# -------------------------------------------------------------
# 4. ANÁLISIS DE ROBUSTEZ Y VULNERABILIDAD (TEMA 3)
# -------------------------------------------------------------
print("\n[4/5] Analizando conectividad, puntos de articulación y betweenness...")

# Componentes fuertemente y débilmente conexas
wcc = list(nx.weakly_connected_components(G_conjunto_proj))
scc = list(nx.strongly_connected_components(G_conjunto_proj))
wcc_sizes = sorted([len(c) for c in wcc], reverse=True)
scc_sizes = sorted([len(c) for c in scc], reverse=True)

gcc_wcc_size = wcc_sizes[0]
gcc_scc_size = scc_sizes[0]
pct_gcc_wcc = round((gcc_wcc_size / len(G_conjunto_proj)) * 100.0, 2)
pct_gcc_scc = round((gcc_scc_size / len(G_conjunto_proj)) * 100.0, 2)

# Grafo no dirigido para detectar puentes y puntos de corte topológicos
G_undir = nx.Graph(G_conjunto_proj)
articulaciones = list(nx.articulation_points(G_undir))
puentes = list(nx.bridges(G_undir))

# Centralidad de intermediación ponderada por longitud (muestra k=150 para rigor)
print("  -> Calculando Betweenness Centrality muestreada (k=150, weight='length')...")
betweenness = nx.betweenness_centrality(G_conjunto_proj, k=150, weight='length', seed=42)
nx.set_node_attributes(G_conjunto_proj, betweenness, 'betweenness')

# Ranking de los top 10 nodos más críticos
top_nodes = sorted(betweenness.items(), key=lambda x: x[1], reverse=True)[:10]

top_nodes_info = []
for node_id, bc_val in top_nodes:
    node_data = G_conjunto_proj.nodes[node_id]
    x_utm, y_utm = node_data['x'], node_data['y']
    # Identificar vías conectadas a este nodo
    calles_asociadas = set()
    for _, _, edge_data in G_conjunto_proj.edges(node_id, data=True):
        nom = edge_data.get('name')
        if isinstance(nom, list):
            calles_asociadas.update([str(x) for x in nom])
        elif nom:
            calles_asociadas.add(str(nom))
    
    es_articulacion = (node_id in articulaciones)
    top_nodes_info.append({
        'node_id': int(node_id),
        'betweenness': float(round(bc_val, 6)),
        'utm_x': float(round(x_utm, 2)),
        'utm_y': float(round(y_utm, 2)),
        'calles': list(calles_asociadas) if calles_asociadas else ["Sin nombre"],
        'es_punto_articulacion': bool(es_articulacion)
    })

# -------------------------------------------------------------
# 5. INTEGRACIÓN ESPACIAL DE POI Y SIMULACIÓN PRELIMINAR DE CORTE
# -------------------------------------------------------------
print("\n[5/5] Integrando infraestructura crítica (POI) y prueba de corte...")

etiquetas_poi = {'amenity': ['hospital', 'police']}
pois = ox.features_from_place(LUGARES_CONJUNTO, tags=etiquetas_poi)
pois_proj = pois.to_crs(CRS_METRICO).copy()

# Mapeo al nodo más cercano
pois_proj['centroid'] = pois_proj.geometry.centroid
pois_proj['nearest_node'] = ox.distance.nearest_nodes(
    G_conjunto_proj, X=pois_proj['centroid'].x, Y=pois_proj['centroid'].y
)

# Medir distancia al nodo más cercano
pois_proj['dist_to_node_m'] = [
    float(pois_proj['centroid'].iloc[i].distance(
        shapely_point := gpd.points_from_xy([G_conjunto_proj.nodes[pois_proj['nearest_node'].iloc[i]]['x']],
                                            [G_conjunto_proj.nodes[pois_proj['nearest_node'].iloc[i]]['y']])[0]
    ))
    for i in range(len(pois_proj))
]

# Verificar si están asignados a nodos de articulación
pois_proj['en_nodo_articulacion'] = pois_proj['nearest_node'].isin(articulaciones)
pois_en_articulacion = int(pois_proj['en_nodo_articulacion'].sum())

# Desglose de POI por tipo
poi_counts = pois_proj['amenity'].value_counts().to_dict()

# Simulación preliminar de ataque dirigido (remover top 1, top 3, top 5 nodos)
sim_resultados = []
top_nodes_ids = [n[0] for n in top_nodes]

for num_remociones in [0, 1, 3, 5, 10]:
    if num_remociones == 0:
        sim_resultados.append({
            'nodos_removidos': 0,
            'wcc_size': gcc_wcc_size,
            'pct_gcc': pct_gcc_wcc,
            'total_componentes': len(wcc)
        })
    else:
        nodos_a_borrar = top_nodes_ids[:num_remociones]
        G_sim = G_conjunto_proj.copy()
        G_sim.remove_nodes_from(nodos_a_borrar)
        sim_wcc = list(nx.weakly_connected_components(G_sim))
        sim_gcc_size = max(len(c) for c in sim_wcc)
        sim_resultados.append({
            'nodos_removidos': num_remociones,
            'wcc_size': sim_gcc_size,
            'pct_gcc': round((sim_gcc_size / len(G_conjunto_proj)) * 100.0, 2),
            'total_componentes': len(sim_wcc)
        })

# -------------------------------------------------------------
# 6. EXPORTAR REPORTE EN TEXTO Y JSON
# -------------------------------------------------------------
print("\nExportando reporte y métricas estructuradas...")

output_data = {
    'metadata': {
        'fecha_extraccion': timestamp_str,
        'osmnx_version': ox.__version__,
        'networkx_version': nx.__version__,
        'crs_metrico': CRS_METRICO,
        'area_estudio': LUGARES_CONJUNTO
    },
    'completitud_osm': completitud_stats,
    'top_highways': highway_counts,
    'comparativa_morfologica': {
        'surco': metrics_surco,
        'la_molina': metrics_molina,
        'red_conjunta': metrics_conjunto
    },
    'conectividad_y_robustez': {
        'nodos_totales': len(G_conjunto_proj),
        'aristas_totales': len(G_conjunto_proj.edges),
        'total_wcc': len(wcc),
        'tamano_gcc_wcc': gcc_wcc_size,
        'pct_gcc_wcc': pct_gcc_wcc,
        'total_scc': len(scc),
        'tamano_gcc_scc': gcc_scc_size,
        'pct_gcc_scc': pct_gcc_scc,
        'puntos_articulacion': len(articulaciones),
        'puentes_topologicos': len(puentes),
        'top_10_cuellos_botella': top_nodes_info,
        'simulacion_ataque_dirigido': sim_resultados
    },
    'infraestructura_critica_poi': {
        'total_pois': len(pois_proj),
        'por_amenity': poi_counts,
        'distancia_promedio_al_nodo_m': round(float(pois_proj['dist_to_node_m'].mean()), 2),
        'distancia_max_al_nodo_m': round(float(pois_proj['dist_to_node_m'].max()), 2),
        'pois_en_puntos_articulacion': pois_en_articulacion
    }
}

# Guardar JSON
json_path = os.path.join(BASE_DIR, "metricas_robustez.json")
with open(json_path, 'w', encoding='utf-8') as f:
    json.dump(output_data, f, indent=4, ensure_ascii=False)

# Guardar Texto Formateado
txt_path = os.path.join(BASE_DIR, "reporte_metricas_robustez.txt")
with open(txt_path, 'w', encoding='utf-8') as f:
    f.write("=" * 80 + "\n")
    f.write("REPORTE TÉCNICO DE EXTRACCIÓN Y ROBUSTEZ VIAL - HITO 1 (EA1)\n")
    f.write(f"Fecha: {timestamp_str} | CRS: {CRS_METRICO}\n")
    f.write("=" * 80 + "\n\n")

    f.write("1. EVALUACIÓN DE COMPLETITUD Y CALIDAD EN OPENSTREETMAP\n")
    f.write("-" * 80 + "\n")
    f.write(f"{'Atributo':<15} | {'Presentes':<10} | {'Faltantes':<10} | {'% Faltante':<12}\n")
    f.write("-" * 80 + "\n")
    for k, v in completitud_stats.items():
        f.write(f"{k:<15} | {v['presentes']:<10} | {v['faltantes']:<10} | {v['pct_faltantes']}% \n")
    f.write("\nPrincipales tipos de vía (highway):\n")
    for hw, count in highway_counts.items():
        f.write(f"  - {hw}: {count} aristas\n")

    f.write("\n\n2. COMPARACIÓN MORFOLÓGICA URBANA: SANTIAGO DE SURCO vs LA MOLINA\n")
    f.write("-" * 80 + "\n")
    cols = ['Métrica', 'Santiago de Surco', 'La Molina', 'Red Conjunta']
    f.write(f"{'Métrica':<35} | {'Surco':<18} | {'La Molina':<18} | {'Conjunta':<18}\n")
    f.write("-" * 95 + "\n")
    f.write(f"{'Área Territorial (km²)':<35} | {metrics_surco['area_km2']:<18} | {metrics_molina['area_km2']:<18} | {metrics_conjunto['area_km2']:<18}\n")
    f.write(f"{'Nodos de Intersección (N)':<35} | {metrics_surco['nodos']:<18} | {metrics_molina['nodos']:<18} | {metrics_conjunto['nodos']:<18}\n")
    f.write(f"{'Segmentos de Vía (M)':<35} | {metrics_surco['aristas']:<18} | {metrics_molina['aristas']:<18} | {metrics_conjunto['aristas']:<18}\n")
    f.write(f"{'Densidad de Intersecciones (n/km²)':<35} | {metrics_surco['densidad_intersecciones_km2']:<18} | {metrics_molina['densidad_intersecciones_km2']:<18} | {metrics_conjunto['densidad_intersecciones_km2']:<18}\n")
    f.write(f"{'Longitud Total de Red (km)':<35} | {metrics_surco['longitud_total_km']:<18} | {metrics_molina['longitud_total_km']:<18} | {metrics_conjunto['longitud_total_km']:<18}\n")
    f.write(f"{'Densidad Vial (km de vía / km²)':<35} | {metrics_surco['densidad_vial_km_km2']:<18} | {metrics_molina['densidad_vial_km_km2']:<18} | {metrics_conjunto['densidad_vial_km_km2']:<18}\n")
    f.write(f"{'Grado Promedio <k>':<35} | {metrics_surco['grado_medio_k']:<18} | {metrics_molina['grado_medio_k']:<18} | {metrics_conjunto['grado_medio_k']:<18}\n")
    f.write(f"{'% Calles sin Salida (Dead-Ends)':<35} | {metrics_surco['pct_dead_ends']}%{'':<11} | {metrics_molina['pct_dead_ends']}%{'':<11} | {metrics_conjunto['pct_dead_ends']}%{'':<11}\n")
    f.write(f"{'Circuity Promedio':<35} | {metrics_surco['circuity_promedio']:<18} | {metrics_molina['circuity_promedio']:<18} | {metrics_conjunto['circuity_promedio']:<18}\n")

    f.write("\n\n3. MÉTRICAS CLAVE DE ROBUSTEZ Y VULNERABILIDAD (TEMA 3)\n")
    f.write("-" * 80 + "\n")
    f.write(f"Componentes Débilmente Conexas (WCC): {len(wcc)} (GCC contiene {gcc_wcc_size} nodos, {pct_gcc_wcc}% del total)\n")
    f.write(f"Componentes Fuertemente Conexas (SCC): {len(scc)} (GCC contiene {gcc_scc_size} nodos, {pct_gcc_scc}% del total)\n")
    f.write(f"Puntos de Articulación (Nodos de corte cuya falla fragmenta la red): {len(articulaciones)}\n")
    f.write(f"Puentes Topológicos (Vías críticas sin rutas redundantes alternativas): {len(puentes)}\n\n")

    f.write("Top 10 Nodos con Mayor Centralidad de Intermediación (Betweenness):\n")
    for idx, tn in enumerate(top_nodes_info, 1):
        f.write(f"  {idx}. Nodo {tn['node_id']} | Betweenness: {tn['betweenness']} | Articulación: {tn['es_punto_articulacion']}\n")
        f.write(f"     Calles: {', '.join(tn['calles'][:3])} | UTM: ({tn['utm_x']}, {tn['utm_y']})\n")

    f.write("\nSimulación Preliminar de Ataque Dirigido (Remoción de Nodos Críticos):\n")
    for sim in sim_resultados:
        f.write(f"  - Nodos removidos: {sim['nodos_removidos']} | Tamaño GCC: {sim['wcc_size']} ({sim['pct_gcc']}%) | Total Componentes: {sim['total_componentes']}\n")

    f.write("\n\n4. INTEGRACIÓN DE INFRAESTRUCTURA CRÍTICA (HOSPITALES Y POLICÍA)\n")
    f.write("-" * 80 + "\n")
    f.write(f"Total POIs encontrados: {len(pois_proj)} ({poi_counts})\n")
    f.write(f"Distancia promedio al nodo vial más cercano: {output_data['infraestructura_critica_poi']['distancia_promedio_al_nodo_m']} metros\n")
    f.write(f"Distancia máxima al nodo vial más cercano: {output_data['infraestructura_critica_poi']['distancia_max_al_nodo_m']} metros\n")
    f.write(f"POIs asignados directamente a Puntos de Articulación: {pois_en_articulacion}\n")
    f.write("=" * 80 + "\n")

print(f"\n[ÉXITO] Archivos generados:")
print(f"  - {json_path}")
print(f"  - {txt_path}")
print("=" * 70)
