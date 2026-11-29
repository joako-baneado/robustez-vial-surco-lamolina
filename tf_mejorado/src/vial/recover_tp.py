"""Recuperación verificable del TP desde un commit, sin ejecutar sus scripts."""
from pathlib import Path
import json,subprocess,hashlib
import networkx as nx
import osmnx as ox
import pandas as pd
from .common import ROOT,RAW,RESULTS,AREAS,utc_now,sha256,write_json

SOURCE='https://github.com/joako-baneado/robustez-vial-surco-lamolina'
FILES={'conjunta':'grafo_surco_lamolina_proyectado.graphml',
       'surco':'grafo_surco_proyectado.graphml','molina':'grafo_lamolina_proyectado.graphml'}

def recover(repo=None):
    repo=Path(repo or ROOT.parent/'TP_recuperado').resolve()
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip()
    dest=ROOT/'data'/'tp_original';dest.mkdir(parents=True,exist_ok=True)
    exports={}
    for area,name in FILES.items():
        rel='hito1_tp/grafos/'+name
        content=subprocess.check_output(['git','show',f'{commit}:{rel}'],cwd=repo)
        (dest/name).write_bytes(content)
        exports[name]={'sha256':sha256(dest/name),'git_path':rel,'bytes':len(content)}
    for name in ['metricas_robustez.json','TP_complexnetworks.ipynb']:
        content=subprocess.check_output(['git','show',f'{commit}:hito1_tp/{name}'],cwd=repo)
        (dest/name).write_bytes(content)
        exports[name]={'sha256':sha256(dest/name),'git_path':'hito1_tp/'+name,'bytes':len(content)}
    reported=json.loads((dest/'metricas_robustez.json').read_text(encoding='utf-8'))
    comparison=[]
    for area,name in FILES.items():
        old=ox.load_graphml(dest/name);new=ox.load_graphml(RAW/f'{area}.graphml')
        simple=nx.Graph(old)
        common=set(old)&set(new)
        comparison.append({'area':area,'name':AREAS[area],'tp_nodes':len(old),'tf_nodes':len(new),
                           'tp_arcs':old.number_of_edges(),'tf_arcs':new.number_of_edges(),
                           'shared_node_ids':len(common),'tp_nodes_retained_fraction':len(common)/len(old),
                           'tp_articulations_simple':len(list(nx.articulation_points(simple))),
                           'tp_bridges_simple':len(list(nx.bridges(simple))),
                           'tp_scc_fraction':len(max(nx.strongly_connected_components(old),key=len))/len(old),
                           'tp_created_date':str(old.graph.get('created_date','No consignada')),
                           'tp_crs':str(old.graph.get('crs'))})
    pd.DataFrame(comparison).to_csv(RESULTS/'continuity_tp_tf.csv',index=False)
    # Compare independently prepared TF variants by structure and metric attributes.
    semantic=[]
    for area in ['conjunta','surco','molina','context']:
        ours=ox.load_graphml(RAW/f'{area}.graphml')
        theirs=ox.load_graphml(repo/'data'/'grafos'/f'{area}.graphml')
        same_nodes=set(ours)==set(theirs)
        same_edges=set(ours.edges(keys=True))==set(theirs.edges(keys=True))
        max_length_diff=max(abs(float(d['length'])-float(theirs[u][v][k]['length']))
                            for u,v,k,d in ours.edges(keys=True,data=True)) if same_edges else None
        max_xy_diff=max(abs(float(ours.nodes[n][key])-float(theirs.nodes[n][key]))
                        for n in ours for key in ['x','y']) if same_nodes else None
        semantic.append({'area':area,'same_node_ids':same_nodes,'same_directed_edge_ids':same_edges,
                         'max_length_difference_m':max_length_diff,'max_coordinate_difference_m':max_xy_diff,
                         'byte_identical':sha256(RAW/f'{area}.graphml')==sha256(repo/'data'/'grafos'/f'{area}.graphml')})
    pd.DataFrame(semantic).to_csv(RESULTS/'comparison_repository_tf.csv',index=False)
    manifest={'source_repository':SOURCE,'commit':commit,'recovered_utc':utc_now(),'files':exports,
              'tp_metadata_as_reported':reported.get('metadata'),
              'methodological_choice':'TF mantiene la extracción común con buffer de 1 km y retain_all=True; TP se conserva como antecedente verificable. No se atribuyen diferencias únicamente al tiempo.',
              'graphml_explanation':'Archivo de nodos, aristas y atributos del grafo; permite recalcular sin consultar OSM.'}
    write_json(dest/'manifest.json',manifest)
    source_manifest=json.loads((RAW/'manifest.json').read_text(encoding='utf-8'))
    source_manifest['tp_snapshot_available']=True
    source_manifest['tp_recovered_reference']={'repository':SOURCE,'commit':commit,'manifest_sha256':sha256(dest/'manifest.json')}
    write_json(RAW/'manifest.json',source_manifest)
    joint=comparison[0]
    assert joint['tp_nodes']==6599 and joint['tp_arcs']==15375
    assert joint['tp_articulations_simple']==935 and joint['tp_bridges_simple']==1016
    print('TP recuperado:',commit,flush=True)
    print(pd.DataFrame(comparison)[['area','tp_nodes','tf_nodes','tp_arcs','tf_arcs','shared_node_ids']].to_string(index=False),flush=True)
    print(pd.DataFrame(semantic).to_string(index=False),flush=True)

if __name__=='__main__':recover()
