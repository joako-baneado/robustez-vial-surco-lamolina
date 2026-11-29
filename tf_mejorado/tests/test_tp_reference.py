import json
from pathlib import Path
import pandas as pd
from vial.common import sha256

ROOT=Path(__file__).resolve().parents[1]

def test_original_tp_bytes_and_commit_are_preserved():
    path=ROOT/'data'/'tp_original'/'manifest.json'
    manifest=json.loads(path.read_text(encoding='utf-8'))
    assert manifest['commit']=='0a1cfb55d61c175b5e62f868e1e7cbb1f82b58de'
    for name,info in manifest['files'].items():
        assert sha256(path.parent/name)==info['sha256']

def test_tp_continuity_and_independent_tf_graph_equivalence():
    continuity=pd.read_csv(ROOT/'results'/'continuity_tp_tf.csv').set_index('area')
    assert continuity.loc['conjunta','tp_nodes']==6599
    assert continuity.loc['conjunta','tp_arcs']==15375
    assert continuity.loc['conjunta','tp_articulations_simple']==935
    assert continuity.loc['conjunta','tp_bridges_simple']==1016
    comparison=pd.read_csv(ROOT/'results'/'comparison_repository_tf.csv')
    assert comparison.same_node_ids.all() and comparison.same_directed_edge_ids.all()
    assert (comparison.max_length_difference_m==0).all()
    assert (comparison.max_coordinate_difference_m<2e-9).all()
