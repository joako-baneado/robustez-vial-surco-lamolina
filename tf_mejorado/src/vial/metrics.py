"""Métricas dirigidas con denominadores fijos y tratamiento explícito de desconexiones."""
from dataclasses import dataclass
import numpy as np
import networkx as nx
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra, connected_components


@dataclass
class RoadNetwork:
    graph: nx.MultiDiGraph

    def __post_init__(self):
        self.nodes = sorted(self.graph.nodes)
        self.index = {n: i for i, n in enumerate(self.nodes)}
        self.n = len(self.nodes)
        # Sparse constructors SUM duplicates. Routing must instead use MIN among parallel arcs.
        best = {}
        for u, v, data in self.graph.edges(data=True):
            w = float(data['length'])
            if not np.isfinite(w) or w <= 0:
                raise ValueError(f'Longitud inválida: {u}, {v}, {w}')
            key = (self.index[u], self.index[v])
            best[key] = min(w, best.get(key, np.inf))
        self.rows = np.array([key[0] for key in best], dtype=np.int32)
        self.cols = np.array([key[1] for key in best], dtype=np.int32)
        self.weights = np.array(list(best.values()), dtype=float)

    def matrix(self, removed=(), closed_arcs=()):
        alive = np.ones(self.n, dtype=bool)
        for n in removed:
            alive[self.index[n]] = False
        keep = alive[self.rows] & alive[self.cols]
        if closed_arcs:
            # Rebuild to preserve alternatives when only one parallel physical segment closes.
            graph = self.graph.copy()
            graph.remove_edges_from(closed_arcs)
            alternate = RoadNetwork(graph)
            return alternate.matrix(removed)
        return csr_matrix((self.weights[keep], (self.rows[keep], self.cols[keep])), shape=(self.n, self.n)), alive

    def distances(self, origins, destinations, removed=(), closed_arcs=()):
        matrix, alive = self.matrix(removed, closed_arcs)
        oi = np.array([self.index[n] for n in origins], dtype=np.int32)
        di = np.array([self.index[n] for n in destinations], dtype=np.int32)
        dist = dijkstra(matrix, directed=True, indices=oi)[:, di]
        dist[~alive[oi], :] = np.inf
        dist[:, ~alive[di]] = np.inf
        return dist

    def components(self, removed=(), closed_arcs=()):
        matrix, alive = self.matrix(removed, closed_arcs)
        out = {}
        for connection, label in [('strong', 'scc'), ('weak', 'wcc')]:
            _, labels = connected_components(matrix, directed=True, connection=connection)
            sizes = np.bincount(labels[alive]) if alive.any() else np.array([], dtype=int)
            out[f'{label}_fraction'] = float(sizes.max() / self.n) if sizes.size else 0.0
            out[f'{label}_count'] = int(np.count_nonzero(sizes))
        return out


@dataclass
class ODPanel:
    origins: list
    destinations: list
    baseline: np.ndarray

    def __post_init__(self):
        self.valid = np.isfinite(self.baseline) & (self.baseline > 0)
        if not self.valid.any():
            raise ValueError('No existen pares OD inicialmente alcanzables en la muestra.')
        self.e0 = float(np.mean(1 / self.baseline[self.valid]))

    @classmethod
    def sample(cls, network, seed=42, n_origins=48, n_destinations=32):
        rng = np.random.default_rng(seed)
        origins = [int(n) for n in rng.choice(network.nodes, min(n_origins, network.n), replace=False)]
        destinations = [int(n) for n in rng.choice(network.nodes, min(n_destinations, network.n), replace=False)]
        return cls(origins, destinations, network.distances(origins, destinations))

    def evaluate(self, distances):
        d0 = self.baseline[self.valid]
        d = distances[self.valid]
        reachable = np.isfinite(d)
        inv = np.zeros_like(d)
        inv[reachable] = 1 / d[reachable]
        detours = d[reachable] / d0[reachable] - 1
        return {'efficiency_ratio': float(inv.mean() / self.e0),
                'od_reachable': float(reachable.mean()),
                'detour_median': float(np.median(detours)) if detours.size else np.nan,
                'detour_p90': float(np.quantile(detours, .9)) if detours.size else np.nan,
                'od_count': int(len(d)), 'od_surviving': int(reachable.sum())}

    def serialize(self):
        return {'origins': self.origins, 'destinations': self.destinations,
                'baseline': [[float(v) if np.isfinite(v) else None for v in row] for row in self.baseline],
                'initially_reachable_pairs': int(self.valid.sum()),
                'candidate_nonself_pairs': sum(u != v for u in self.origins for v in self.destinations)}


def facility_metrics(network, origins, facility_nodes, removed=(), closed_arcs=()):
    if not facility_nodes:
        return {'facility_reachable': np.nan, 'facility_distance_median_m': np.nan}
    distances = network.distances(origins, sorted(set(facility_nodes)), removed, closed_arcs)
    best = distances.min(axis=1)
    valid = np.isfinite(best)
    return {'facility_reachable': float(valid.mean()),
            'facility_distance_median_m': float(np.median(best[valid])) if valid.any() else np.nan}


def directed_closeness(network, batch_size=128):
    """Exact inward/outward closeness, with Wasserman–Faust disconnected correction."""
    matrix, _ = network.matrix()
    in_sum = np.zeros(network.n)
    in_count = np.zeros(network.n)
    out_sum = np.zeros(network.n)
    out_count = np.zeros(network.n)
    for begin in range(0, network.n, batch_size):
        indices = np.arange(begin, min(begin+batch_size, network.n), dtype=np.int32)
        distances = dijkstra(matrix, directed=True, indices=indices)
        finite = np.isfinite(distances) & (distances > 0)
        distances[~finite] = 0
        out_sum[indices] = distances.sum(axis=1)
        out_count[indices] = finite.sum(axis=1)
        in_sum += distances.sum(axis=0)
        in_count += finite.sum(axis=0)
    inward = np.divide(in_count**2, in_sum*max(1,network.n-1), out=np.zeros(network.n), where=in_sum>0)
    outward = np.divide(out_count**2, out_sum*max(1,network.n-1), out=np.zeros(network.n), where=out_sum>0)
    return dict(zip(network.nodes,inward)), dict(zip(network.nodes,outward))


def physical_segments(graph):
    """Group reciprocal arcs iff endpoints, OSM IDs and geometry agree.

    A divided road stays separate. Removing a segment removes both directions if present.
    Geometry comparison is invariant to direction; parallel geometries remain distinct.
    """
    from shapely.geometry import LineString
    groups = {}
    for u, v, key, data in graph.edges(keys=True, data=True):
        geom = data.get('geometry')
        if geom is None:
            geom = LineString([(graph.nodes[u]['x'], graph.nodes[u]['y']),
                               (graph.nodes[v]['x'], graph.nodes[v]['y'])])
        osm = data.get('osmid', [])
        if not isinstance(osm, list):
            osm = [osm]
        identity = (min(u, v), max(u, v), tuple(sorted(str(i) for i in osm)), geom.normalize().wkb_hex)
        groups.setdefault(identity, []).append((u, v, key))
    return list(groups.values())
