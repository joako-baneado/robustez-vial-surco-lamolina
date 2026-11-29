"""Pipeline científico; cada fase deja artefactos reutilizables y verificables."""
import argparse
import json
import time
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
import networkx as nx
import osmnx as ox
from scipy.stats import spearmanr
from scipy.sparse.csgraph import dijkstra
from .common import RAW, RESULTS, AREAS, SEED, FRACTIONS, write_json, sha256, utc_now
from .metrics import RoadNetwork, ODPanel, facility_metrics, physical_segments, directed_closeness


def load(area):
    return ox.load_graphml(RAW / f'{area}.graphml')


def audit():
    RESULTS.mkdir(parents=True, exist_ok=True)
    boundaries = gpd.read_file(RAW / 'boundaries.geojson').to_crs(32718)
    pois = gpd.read_file(RAW / 'pois.geojson').to_crs(32718)
    # representative_point stays within the footprint, but is still not a verified entrance.
    poi_points = pois.geometry.representative_point()
    rows, quality = [], []
    for area in AREAS:
        graph = load(area)
        net = RoadNetwork(graph)
        poly = boundaries.geometry.union_all() if area == 'conjunta' else boundaries.loc[boundaries.area_key == area].geometry.iloc[0]
        area_km2 = poly.area / 1e6
        nodes, edges = ox.graph_to_gdfs(graph)
        for attr in ['name', 'highway', 'maxspeed', 'lanes', 'oneway', 'length']:
            missing = int(edges[attr].isna().sum()) if attr in edges else len(edges)
            quality.append({'area': area, 'attribute': attr, 'missing': missing, 'total': len(edges), 'missing_pct': 100*missing/len(edges)})
        # OSMnx's physical street conversion keeps distinct parallel streets.
        physical = ox.convert.to_undirected(graph)
        simple = nx.Graph(physical)
        stats = ox.basic_stats(graph, area=poly.area)
        # The SCC ensures diameter refers to finite directed distances.
        scc = max(nx.strongly_connected_components(graph), key=len)
        scc_indices = np.array([net.index[n] for n in sorted(scc)])
        matrix, _ = net.matrix()
        diameter = 0.
        total_distance, count = 0., 0
        for begin in range(0, len(scc_indices), 128):
            distances = dijkstra(matrix, indices=scc_indices[begin:begin+128], directed=True)[:, scc_indices]
            diameter = max(diameter, float(distances.max()))
            total_distance += float(distances.sum())
            count += int((distances > 0).sum())
        row = {'area': area, 'name': AREAS[area], 'nodes': len(graph), 'arcs': graph.number_of_edges(),
               'area_km2': area_km2, 'physical_length_km': stats['street_length_total']/1000,
               'intersection_density_km2': stats['intersection_count']/area_km2,
               'street_density_km_km2': stats['street_length_total']/1000/area_km2,
               'mean_directed_total_degree': stats['k_avg'],
               'dead_end_fraction': stats['streets_per_node_proportions'].get(1, 0),
               'circuity': stats['circuity_avg'], 'articulations': len(list(nx.articulation_points(simple))),
               'bridges_simple': len(list(nx.bridges(simple))),
               'mean_clustering_undirected_simple': nx.average_clustering(simple),
               'weighted_diameter_largest_scc_m': diameter,
               'mean_distance_largest_scc_m': total_distance/count if count else 0,
               'diameter_scc_nodes': len(scc), **net.components()}
        rows.append(row)
        # Every selected POI is spatially retained in its area's polygon.
        selected = pois[poi_points.map(poly.covers)].copy()
        points = selected.geometry.representative_point()
        if len(selected):
            nearest, distances = ox.distance.nearest_nodes(graph, points.x, points.y, return_dist=True)
            selected['nearest_node'] = nearest
            selected['snap_distance_m'] = distances
            selected['snap_over_100m'] = np.array(distances) > 100
            selected['point_x'], selected['point_y'] = points.x, points.y
            selected['classification'] = selected['amenity'].map({'hospital': 'hospital_OSM', 'police': 'seguridad_OSM_revisar'})
            selected.drop(columns='geometry').to_csv(RESULTS / f'pois_{area}.csv', index=False)
        nx_degree = dict(simple.degree())
        pagerank = nx.pagerank(graph, weight=None)  # Unweighted transitions, never treat length as affinity.
        pd.DataFrame([{'node': n, 'physical_degree': nx_degree[n], 'pagerank_unweighted': pagerank[n],
                       'clustering_undirected': nx.clustering(simple, n),
                       'x': graph.nodes[n]['x'], 'y': graph.nodes[n]['y']} for n in graph]).to_csv(RESULTS / f'nodes_{area}.csv', index=False)
        print('Auditoría:', area, row['nodes'], row['arcs'], flush=True)
    pd.DataFrame(rows).to_csv(RESULTS / 'morphology.csv', index=False)
    pd.DataFrame(quality).to_csv(RESULTS / 'attribute_quality.csv', index=False)


def centralities():
    sensitivity = []
    for area in AREAS:
        graph = load(area)
        output = RESULTS / f'centrality_{area}.csv'
        if output.exists():
            print('Centralidad conservada:', area, flush=True)
            frame = pd.read_csv(output)
            for name in ['bc_k150_seed42', 'bc_k150_seed73']:
                a = frame.nlargest(20, name)['node']
                b = frame.nlargest(20, 'bc_k300_seed42')['node']
                sensitivity.append({'area': area, 'comparison': name, 'reference': 'bc_k300_seed42',
                                    'spearman': float(spearmanr(frame[name], frame['bc_k300_seed42']).statistic),
                                    'top20_overlap': len(set(a)&set(b))/20})
            continue
        nodes = sorted(graph.nodes)
        values = {}
        for k, seed in [(150, 42), (150, 73), (300, 42)]:
            start = time.perf_counter()
            name = f'bc_k{k}_seed{seed}'
            print('Betweenness:', area, k, seed, flush=True)
            bc = nx.betweenness_centrality(graph, k=min(k, len(graph)), weight='length', seed=seed)
            values[name] = [bc[n] for n in nodes]
            print('Segundos:', round(time.perf_counter()-start, 1), flush=True)
        # Exact directed closeness with inward paths; outward is calculated on the reversed graph.
        close_in, close_out = directed_closeness(RoadNetwork(graph))
        frame = pd.DataFrame({'node': nodes, **values,
                              'closeness_in': [close_in[n] for n in nodes],
                              'closeness_out': [close_out[n] for n in nodes]})
        frame.to_csv(output, index=False)
        for name in ['bc_k150_seed42', 'bc_k150_seed73']:
            a = frame.nlargest(20, name)['node']
            b = frame.nlargest(20, 'bc_k300_seed42')['node']
            sensitivity.append({'area': area, 'comparison': name, 'reference': 'bc_k300_seed42',
                                'spearman': float(spearmanr(frame[name], frame['bc_k300_seed42']).statistic),
                                'top20_overlap': len(set(a)&set(b))/20})
    if sensitivity:
        pd.DataFrame(sensitivity).to_csv(RESULTS / 'centrality_sensitivity.csv', index=False)


def ranks(graph, area):
    frame = pd.read_csv(RESULTS / f'centrality_{area}.csv')
    bc_order = frame.sort_values(['bc_k300_seed42', 'node'], ascending=[False, True])['node'].tolist()
    degree = dict(nx.Graph(ox.convert.to_undirected(graph)).degree())
    degree_order = sorted(graph, key=lambda n: (-degree[n], n))
    return {'betweenness': bc_order, 'degree': degree_order}


def trajectories(area, repetitions=30):
    graph = load(area)
    net = RoadNetwork(graph)
    panel = ODPanel.sample(net)
    write_json(RESULTS / f'od_{area}.json', panel.serialize())
    pois = pd.read_csv(RESULTS / f'pois_{area}.csv')
    facilities = {kind: pois.loc[pois.amenity == kind, 'nearest_node'].astype(int).tolist() for kind in ['hospital', 'police']}
    all_targets = sorted(set(panel.destinations + [n for ids in facilities.values() for n in ids]))
    target_index = {n:i for i,n in enumerate(all_targets)}
    od_columns = [target_index[n] for n in panel.destinations]
    orders = [(s, 0, order) for s, order in ranks(graph, area).items()]
    # SeedSequence generates independent per-area streams and records actual seeds.
    rng = np.random.default_rng(SEED + list(AREAS).index(area)*10000)
    for rep in range(repetitions):
        seed = int(rng.integers(0, 2**32-1))
        order = np.random.default_rng(seed).permutation(net.nodes).tolist()
        orders.append(('random', seed, order))
    rows = []
    for strategy, seed, order in orders:
        for q in FRACTIONS:
            count = int(np.floor(q*net.n))
            removed = order[:count]
            distances = net.distances(panel.origins, all_targets, removed)
            result = {'area': area, 'strategy': strategy, 'seed': seed, 'q_requested': q,
                      'q': count/net.n, 'removed': count, **net.components(removed),
                      **panel.evaluate(distances[:, od_columns])}
            for kind, ids in facilities.items():
                best = distances[:, [target_index[n] for n in sorted(set(ids))]].min(axis=1) if ids else None
                reachable = np.isfinite(best) if ids else None
                result[f'{kind}_facility_reachable'] = float(reachable.mean()) if ids else np.nan
                result[f'{kind}_facility_distance_median_m'] = float(np.median(best[reachable])) if ids and reachable.any() else np.nan
            rows.append(result)
        # Save checkpoints after complete nested trajectories.
        pd.DataFrame(rows).to_csv(RESULTS / f'curves_{area}.csv', index=False)
        print('Trayectoria:', area, strategy, seed, flush=True)


def sensitivity_and_cases(area):
    graph = load(area)
    net = RoadNetwork(graph)
    context = RoadNetwork(ox.load_graphml(RAW / 'context.graphml'))
    panel = ODPanel.sample(net)
    alternate = ODPanel.sample(net, seed=2026, n_origins=96, n_destinations=64)
    order = ranks(graph, area)['betweenness']
    rows = []
    context_baseline = context.distances(panel.origins, panel.destinations)
    context_panel = ODPanel(panel.origins, panel.destinations, context_baseline)
    # Border comparison conditions on EXACTLY the core's initial OD mask.
    context_panel.valid = panel.valid.copy()
    context_panel.e0 = float(np.mean(1/context_baseline[panel.valid]))
    for q in [0, .05, .10]:
        removed = order[:int(q*net.n)]
        for name, network, od in [('core', net, panel), ('buffer_1000m', context, context_panel),
                                   ('od_independent', net, alternate)]:
            rows.append({'area': area, 'q': len(removed)/net.n, 'variant': name,
                         **od.evaluate(network.distances(od.origins, od.destinations, removed))})
    pd.DataFrame(rows).to_csv(RESULTS / f'sensitivity_{area}.csv', index=False)
    # Individual cuts separate articulation status from actual impact.
    articulations = set(nx.articulation_points(nx.Graph(graph)))
    cases = []
    for node in order[:10]:
        names = set()
        for _, _, d in list(graph.in_edges(node, data=True))+list(graph.out_edges(node, data=True)):
            name = d.get('name', 'Sin nombre')
            names.update(name if isinstance(name, list) else [name])
        cases.append({'area': area, 'node': node, 'streets': ' / '.join(sorted(str(n) for n in names)),
                      'articulation_simple': node in articulations, **net.components([node]),
                      **panel.evaluate(net.distances(panel.origins, panel.destinations, [node]))})
    pd.DataFrame(cases).to_csv(RESULTS / f'node_cases_{area}.csv', index=False)
    # Road segments incident to the top 10 intersections; complement, not global edge ranking.
    segments = physical_segments(graph)
    candidate = [s for s in segments if any(u in order[:10] or v in order[:10] for u,v,k in s)]
    edge_cases = []
    for i, segment in enumerate(candidate):
        u, v, key = segment[0]
        data = graph[u][v][key]
        edge_cases.append({'area': area, 'case': i, 'u': u, 'v': v, 'key': key,
                           'arcs_removed': len(segment), 'name': str(data.get('name', 'Sin nombre')),
                           'length_m': data['length'], 'arcs_json': json.dumps(segment),
                           **net.components(closed_arcs=segment),
                           **panel.evaluate(net.distances(panel.origins, panel.destinations, closed_arcs=segment))})
    pd.DataFrame(edge_cases).to_csv(RESULTS / f'edge_cases_{area}.csv', index=False)


def summarize():
    curves = pd.concat([pd.read_csv(RESULTS / f'curves_{area}.csv') for area in AREAS], ignore_index=True)
    metrics = ['scc_fraction', 'wcc_fraction', 'efficiency_ratio', 'od_reachable']
    auc = []
    for (area, strategy, seed), frame in curves.groupby(['area', 'strategy', 'seed']):
        frame = frame.sort_values('q')
        result = {'area': area, 'strategy': strategy, 'seed': seed}
        for metric in metrics:
            baseline = frame[metric].iloc[0]
            # Shared requested budget grid gives exactly the same integration interval across areas.
            result[f'R_{metric}'] = float(np.trapezoid(frame[metric]/baseline, frame.q_requested)/frame.q_requested.max())
        auc.append(result)
    auc = pd.DataFrame(auc)
    auc.to_csv(RESULTS / 'robustness_auc.csv', index=False)
    agg = []
    for (area, strategy, q), frame in curves.groupby(['area', 'strategy', 'q']):
        row = {'area': area, 'strategy': strategy, 'q': q, 'repetitions': len(frame)}
        for metric in metrics + ['detour_median', 'detour_p90', 'hospital_facility_reachable', 'police_facility_reachable']:
            row[f'{metric}_mean'] = frame[metric].mean()
            row[f'{metric}_lo'] = frame[metric].quantile(.025)
            row[f'{metric}_hi'] = frame[metric].quantile(.975)
        agg.append(row)
    pd.DataFrame(agg).to_csv(RESULTS / 'curves_summary.csv', index=False)
    write_json(RESULTS / 'run_manifest.json', {'completed_utc': utc_now(), 'seed': SEED,
               'fractions': FRACTIONS, 'data_manifest_sha256': sha256(RAW / 'manifest.json'),
               'files': {p.name: sha256(p) for p in RESULTS.glob('*.csv')}})


def attack_sensitivity():
    """Ranking uncertainty is tested on outcomes, not merely correlations of scores."""
    rows=[]
    for area in AREAS:
        net=RoadNetwork(load(area))
        panel=ODPanel.sample(net)
        scores=pd.read_csv(RESULTS/f'centrality_{area}.csv')
        for column in ['bc_k150_seed42','bc_k150_seed73','bc_k300_seed42']:
            order=scores.sort_values([column,'node'],ascending=[False,True]).node.tolist()
            for q in [.05,.10,.20]:
                removed=order[:int(q*net.n)]
                rows.append({'area':area,'ranking':column,'q_requested':q,'q':len(removed)/net.n,
                             **net.components(removed),
                             **panel.evaluate(net.distances(panel.origins,panel.destinations,removed))})
    pd.DataFrame(rows).to_csv(RESULTS/'attack_sensitivity.csv',index=False)


def od_robustness():
    """Four independent larger panels; keep the original panel as primary.

    All four seeds are reported; no panel is selected to favor the hypothesis.
    """
    rows=[]
    for area in AREAS:
        graph=load(area)
        net=RoadNetwork(graph)
        orders=ranks(graph,area)
        for seed in [2026,2027,2028,2029]:
            panel=ODPanel.sample(net,seed=seed,n_origins=96,n_destinations=64)
            for strategy,order in orders.items():
                values=[]
                for q in FRACTIONS:
                    removed=order[:int(q*net.n)]
                    values.append(panel.evaluate(net.distances(panel.origins,panel.destinations,removed)))
                rows.append({'area':area,'seed':seed,'strategy':strategy,'od_pairs':int(panel.valid.sum()),
                             'R_efficiency_ratio':float(np.trapezoid([v['efficiency_ratio'] for v in values],FRACTIONS)/.5),
                             'efficiency_5pct':values[FRACTIONS.index(.05)]['efficiency_ratio'],
                             'efficiency_10pct':values[FRACTIONS.index(.10)]['efficiency_ratio']})
                pd.DataFrame(rows).to_csv(RESULTS/'od_panel_sensitivity.csv',index=False)
                print('Panel independiente:',area,seed,strategy,flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['audit', 'centrality', 'simulate', 'cases', 'sensitivity', 'od-sensitivity', 'summarize', 'all'])
    parser.add_argument('--repetitions', type=int, default=30)
    args = parser.parse_args()
    if args.stage in ['audit', 'all']: audit()
    if args.stage in ['centrality', 'all']: centralities()
    if args.stage in ['simulate', 'all']:
        for area in AREAS: trajectories(area, args.repetitions)
    if args.stage in ['cases', 'all']:
        for area in AREAS: sensitivity_and_cases(area)
    if args.stage in ['sensitivity','all']: attack_sensitivity()
    if args.stage in ['od-sensitivity','all']: od_robustness()
    if args.stage in ['summarize', 'all']: summarize()
    if args.stage == 'all':
        from .validate import validate
        validate()

if __name__ == '__main__':
    main()
