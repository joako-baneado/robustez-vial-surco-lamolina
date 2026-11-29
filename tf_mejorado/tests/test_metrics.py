import networkx as nx
import numpy as np
import pytest
from vial.metrics import RoadNetwork, ODPanel, facility_metrics, physical_segments, directed_closeness


def line():
    g = nx.MultiDiGraph()
    for i in range(3):
        g.add_node(i, x=float(i), y=0.)
    for a, b in [(0, 1), (1, 2)]:
        g.add_edge(a, b, length=10., osmid=100+a)
        g.add_edge(b, a, length=10., osmid=100+a)
    return g


def test_parallel_edges_use_minimum_not_sum():
    g = line()
    g.add_edge(0, 1, length=100., osmid=999)
    assert RoadNetwork(g).distances([0], [2])[0, 0] == 20


def test_removed_endpoint_is_not_dropped_from_denominator():
    net = RoadNetwork(line())
    panel = ODPanel([0, 1], [2], net.distances([0, 1], [2]))
    result = panel.evaluate(net.distances([0, 1], [2], removed=[0]))
    assert result['od_reachable'] == .5
    assert result['efficiency_ratio'] == pytest.approx(2/3)


def test_cut_articulation_disconnects_and_preserves_original_n():
    net = RoadNetwork(line())
    assert net.components([1])['scc_fraction'] == pytest.approx(1/3)
    assert np.isinf(net.distances([0], [2], [1])[0, 0])
    assert net.components([0, 1, 2])['wcc_fraction'] == 0


def test_direction_is_respected():
    g = nx.MultiDiGraph()
    g.add_edge(0, 1, length=5)
    net = RoadNetwork(g)
    assert net.distances([0], [1])[0, 0] == 5
    assert np.isinf(net.distances([1], [0])[0, 0])
    assert net.components()['scc_fraction'] == .5


def test_nonpositive_lengths_rejected():
    g = line()
    g.add_edge(0, 2, length=0)
    with pytest.raises(ValueError):
        RoadNetwork(g)


def test_closed_physical_segment_preserves_parallel_alternative():
    g = line()
    g.add_edge(0, 1, length=30, osmid=999)
    groups = physical_segments(g)
    segment = next(s for s in groups if (0, 1, 0) in s)
    assert len(segment) == 2
    assert RoadNetwork(g).distances([0], [2], closed_arcs=segment)[0, 0] == 40


def test_facility_access_retains_removed_origins():
    net = RoadNetwork(line())
    result = facility_metrics(net, [0, 1], [2], removed=[0])
    assert result['facility_reachable'] == .5


def test_empty_facility_set_is_unknown_not_zero():
    assert np.isnan(facility_metrics(RoadNetwork(line()), [0], [])['facility_reachable'])


def test_exact_closeness_matches_networkx_on_disconnected_directed_graph():
    g = line()
    g.remove_edge(1,0)
    g.add_node(9,x=9.,y=0.)
    inward,outward = directed_closeness(RoadNetwork(g),batch_size=2)
    for node,value in nx.closeness_centrality(g,distance='length').items():
        assert inward[node] == pytest.approx(value)
    for node,value in nx.closeness_centrality(g.reverse(),distance='length').items():
        assert outward[node] == pytest.approx(value)


def test_nested_damage_cannot_improve_fixed_panel_efficiency():
    g=nx.MultiDiGraph()
    for i in range(8):
        g.add_edge(i,(i+1)%8,length=1.)
        g.add_edge((i+1)%8,i,length=1.)
    net=RoadNetwork(g)
    panel=ODPanel.sample(net,n_origins=8,n_destinations=8)
    efficiencies=[panel.evaluate(net.distances(panel.origins,panel.destinations,list(range(k))))['efficiency_ratio'] for k in range(9)]
    assert np.all(np.diff(efficiencies)<=1e-12)
    assert efficiencies[-1]==0
