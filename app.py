"""Explorador de la investigación: mismos datos y métricas que el artículo."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
import networkx as nx
import osmnx as ox
import pydeck as pdk
import altair as alt
import streamlit as st
from pyproj import Transformer

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from vial.common import RAW,RESULTS,AREAS
from vial.metrics import RoadNetwork,ODPanel,physical_segments,facility_metrics

st.set_page_config(page_title='Robustez vial · Surco y La Molina',page_icon='◈',layout='wide')
st.markdown('''<style>
.block-container{max-width:1400px;padding-top:4.5rem;padding-bottom:3rem}
[data-testid="stHeading"] h1{font-family:Cambria,Georgia,serif!important;font-size:2.9rem!important;font-weight:500!important;letter-spacing:-.035em}
h2,h3{letter-spacing:-.02em}
[data-testid="stMetricValue"]{font-variant-numeric:tabular-nums}
[data-testid="stSidebar"]{border-right:1px solid #d6e1ea}
button:focus-visible,a:focus-visible{outline:3px solid #b75832!important;outline-offset:3px}
.study-label{font-size:.75rem;font-weight:700;letter-spacing:.12em;color:#52775e;text-transform:uppercase}
@media(max-width:600px){[data-testid="stHeading"] h1{font-size:2rem!important}.block-container{padding-top:4rem}}
</style>''',unsafe_allow_html=True)

if not (RESULTS/'validation.json').exists():
    st.info('Los resultados científicos todavía no están listos. Completa la investigación antes de abrir el explorador.')
    st.stop()


@st.cache_resource
def resources(area):
    graph=ox.load_graphml(RAW/f'{area}.graphml')
    net=RoadNetwork(graph)
    panel_data=json.loads((RESULTS/f'od_{area}.json').read_text(encoding='utf-8'))
    baseline=np.array([[np.inf if v is None else v for v in row] for row in panel_data['baseline']])
    panel=ODPanel(panel_data['origins'],panel_data['destinations'],baseline)
    bc=pd.read_csv(RESULTS/f'centrality_{area}.csv').set_index('node')['bc_k300_seed42']
    transform=Transformer.from_crs(32718,4326,always_xy=True)
    positions={n:transform.transform(d['x'],d['y']) for n,d in graph.nodes(data=True)}
    labels={}
    for n in graph:
        names=set()
        for _,_,d in list(graph.in_edges(n,data=True))+list(graph.out_edges(n,data=True)):
            name=d.get('name')
            if name:names.update(name if isinstance(name,list) else [name])
        labels[n]=' / '.join(sorted(str(v) for v in names)) or 'Vía sin nombre en OSM'
    nodes=[{'node':int(n),'position':list(positions[n]),'street':labels[n],
            'bc':float(bc[n]),'radius':12+180*np.sqrt(float(bc[n]))} for n in graph]
    edges=[]
    for u,v,k,d in graph.edges(keys=True,data=True):
        geom=d.get('geometry')
        path=[list(transform.transform(x,y)) for x,y in geom.coords] if geom is not None else [list(positions[u]),list(positions[v])]
        edges.append({'u':int(u),'v':int(v),'key':int(k),'path':path,'color':[143,159,172,150]})
    segments=physical_segments(graph)
    pois=pd.read_csv(RESULTS/f'pois_{area}.csv')
    return graph,net,panel,bc,nodes,edges,segments,pois,labels


@st.cache_data
def evaluate_cut(area,node,segment_index):
    graph,net,panel,bc,nodes,edges,segments,pois,labels=resources(area)
    removed=[node] if segment_index is None else []
    closed=segments[segment_index] if segment_index is not None else []
    result={**net.components(removed,closed),
            **panel.evaluate(net.distances(panel.origins,panel.destinations,removed,closed))}
    for kind in ['hospital','police']:
        facility_nodes=pois.loc[pois.amenity==kind,'nearest_node'].astype(int).tolist()
        result.update({f'{kind}_{key}':value for key,value in facility_metrics(net,panel.origins,facility_nodes,removed,closed).items()})
    damaged=graph.copy()
    damaged.remove_nodes_from(removed)
    damaged.remove_edges_from(closed)
    giant=max(nx.strongly_connected_components(damaged),key=len) if len(damaged) else set()
    return result,removed,closed,sorted(giant)


def deck(area,nodes,edges,removed=(),closed=(),giant=None,pick=False):
    removed_set=set(removed);closed_set={tuple(e) for e in closed}
    giant_set=set(giant) if giant is not None else None
    point_data=[]
    for record in nodes:
        n=record['node']
        if n in removed_set: color=[183,88,50,245]
        elif giant_set is not None: color=[82,119,94,175] if n in giant_set else [36,91,133,220]
        else:
            fraction=min(1,record['bc']/.1)
            color=[int(36+147*fraction),int(91-3*fraction),int(133-83*fraction),210]
        point_data.append({**record,'color':color})
    paths=[{**record,'color':[183,88,50,255] if (record['u'],record['v'],record['key']) in closed_set else record['color']} for record in edges]
    center=np.mean([r['position'] for r in nodes],axis=0)
    layers=[pdk.Layer('PathLayer',paths,id='roads',get_path='path',get_color='color',get_width=2,width_min_pixels=1,pickable=False),
            pdk.Layer('ScatterplotLayer',point_data,id='intersections',get_position='position',get_fill_color='color',
                      get_radius='radius',radius_min_pixels=2,radius_max_pixels=12,pickable=pick)]
    return pdk.Deck(layers=layers,map_provider='carto',map_style='light',
                    initial_view_state=pdk.ViewState(longitude=float(center[0]),latitude=float(center[1]),zoom=11.45 if area=='conjunta' else 12.05,pitch=0),
                    tooltip={'text':'{street}\nNodo OSM: {node}\nIntermediación: {bc}'})


manifest=json.loads((RAW/'manifest.json').read_text(encoding='utf-8'))
morph=pd.read_csv(RESULTS/'morphology.csv').set_index('area')
with st.sidebar:
    st.markdown('**OBSERVATORIO VIAL**')
    area=st.selectbox('Área de estudio',list(AREAS),format_func=AREAS.get)
    st.caption('Red vehicular · distancias en metros')
    st.divider()
    st.markdown('**Una pregunta, cuatro perspectivas**')
    st.write('Explora la red, prueba un cierre, compara los experimentos y consulta sus límites.')
    st.caption('Datos OSM · extracción 28 de noviembre de 2026')
    st.divider()
    pdf=ROOT/'output'/'pdf'/'Articulo_Robustez_Vial.pdf'
    if not pdf.exists():pdf=ROOT/'paper'/'main.pdf'
    if pdf.exists():st.download_button('Descargar artículo PDF',pdf.read_bytes(),file_name='Articulo_Robustez_Vial.pdf',mime='application/pdf',width='stretch')
    st.download_button('Descargar curvas CSV',(RESULTS/'curves_summary.csv').read_bytes(),file_name='curvas_robustez.csv',mime='text/csv',width='stretch')
    st.caption('© OpenStreetMap contributors · ODbL')

st.markdown('<div class="study-label">Complex Networks · Investigación aplicada</div>',unsafe_allow_html=True)
st.title('¿Qué pierde la red cuando se corta una vía?')
st.write('Surco y La Molina: conectividad, recorridos y acceso a equipamientos ante cierres viales.')
st.caption('Los resultados describen la estructura de la red. No estiman tráfico observado ni tiempos reales de viaje.')

with st.spinner('Preparando la red del área seleccionada…'):
    graph,net,panel,bc,nodes,edges,segments,pois,labels=resources(area)
if st.session_state.get('area_previous')!=area:
    st.session_state['area_previous']=area
    for key in ['node_pick','last_map_node','scenario']:
        st.session_state.pop(key,None)

explore,simulate,results_tab,methods=st.tabs(['Explorar la red','Simular un corte','Comparar resultados','Método y datos'])

with explore:
    st.subheader(AREAS[area])
    st.write('Selecciona una intersección en el mapa para llevarla al simulador. El tono cálido indica mayor intermediación.')
    event=st.pydeck_chart(deck(area,nodes,edges,pick=True),key=f'explore_{area}',on_select='rerun',selection_mode='single-object',height=550)
    objects=event.selection.get('objects',{}) if hasattr(event,'selection') else {}
    for selected in objects.values():
        if selected:
            selected_node=int(selected[0]['node'])
            if st.session_state.get('last_map_node')!=selected_node:
                st.session_state['last_map_node']=selected_node
                st.session_state['node_pick']=selected_node
    a,b,c=st.columns(3)
    a.metric('Intersecciones y extremos',f'{len(graph):,}')
    b.metric('Aristas dirigidas',f'{graph.number_of_edges():,}')
    c.metric('Mayor componente fuerte inicial',f'{morph.loc[area,"scc_fraction"]:.1%}')
    st.caption('Intermediación: rutas mínimas potenciales por distancia. Los nodos incluyen extremos de calle y pueden representar calzadas separadas.')

with simulate:
    st.subheader('Cierra un elemento y compara su impacto')
    ordered=bc.sort_values(ascending=False,kind='stable').index.astype(int).tolist()
    left,right=st.columns([2,1])
    with left:
        node=st.selectbox('Intersección o extremo de referencia',ordered,
                          format_func=lambda n:f'{labels[n][:95]} · {n}',key='node_pick')
    with right:
        cut_type=st.radio('Elemento a cerrar',['Intersección','Tramo físico'],horizontal=True)
    segment_index=None
    can_simulate=True
    if cut_type=='Tramo físico':
        incident=[i for i,s in enumerate(segments) if any(u==node or v==node for u,v,k in s)]
        can_simulate=bool(incident)
        def segment_label(i):
            u,v,k=segments[i][0];d=graph[u][v][k]
            return f'{d.get("name","Vía sin nombre")} · {float(d["length"]):.0f} m · {len(segments[i])} sentido(s)'
        segment_index=st.selectbox('Tramo incidente',incident,format_func=segment_label)
        if not incident:st.info('Este nodo no conserva tramos dentro del área. Selecciona otra intersección.')
    st.caption('Cerrar una intersección elimina sus conexiones. Cerrar un tramo elimina sus sentidos asociados y conserva otras vías paralelas.')
    if st.button('Calcular impacto',type='primary',disabled=not can_simulate):
        with st.spinner('Comparando el cierre con la red inicial…'):
            result,removed,closed,giant=evaluate_cut(area,node,segment_index)
        st.session_state['scenario']={'key':(area,node,segment_index),'result':result,'removed':removed,'closed':closed,'giant':giant}
    scenario=st.session_state.get('scenario')
    if scenario and scenario['key']==(area,node,segment_index):
        result=scenario['result']
        a,b,c=st.columns(3)
        a.metric('Eficiencia conservada',f'{result["efficiency_ratio"]:.1%}',delta=f'{(result["efficiency_ratio"]-1)*100:.2f} puntos',delta_color='normal')
        b.metric('Conexiones OD conservadas',f'{result["od_reachable"]:.1%}')
        c.metric('Mayor componente fuerte / red inicial',f'{result["scc_fraction"]:.1%}')
        st.pydeck_chart(deck(area,nodes,edges,scenario['removed'],scenario['closed'],scenario['giant']),height=500,key='scenario_map')
        st.caption('Verde: mayor componente fuerte · Azul: otros componentes · Naranja: elemento cerrado. Otros componentes pueden conservar rutas locales.')
        a,b=st.columns(2)
        a.metric('Orígenes con hospital OSM alcanzable',f'{result["hospital_facility_reachable"]:.1%}')
        b.metric('Orígenes con seguridad OSM alcanzable',f'{result["police_facility_reachable"]:.1%}')
        st.info('El acceso se modela desde nodos de origen fijos al nodo vial asociado al equipamiento. No representa población atendida ni verifica su entrada o funcionamiento.')
        export={'area':area,'node':node,'closed_arcs':scenario['closed'],**result}
        st.download_button('Descargar este escenario',json.dumps(export,indent=2,ensure_ascii=False),file_name='escenario_cierre.json',mime='application/json')
    else:
        st.info('Elige una intersección —también puedes seleccionarla en el mapa— y pulsa «Calcular impacto».')

with results_tab:
    st.subheader('Un distrito no es más robusto bajo todos los criterios')
    st.write('En el panel principal, Surco conserva menos eficiencia integrada que La Molina ante retiros por intermediación. El orden cambia en uno de cuatro paneles ampliados: la muestra y la estrategia importan.')
    metric=st.selectbox('Indicador',['efficiency_ratio','scc_fraction','wcc_fraction','od_reachable'],
                        format_func={'efficiency_ratio':'Eficiencia ponderada relativa','scc_fraction':'Mayor componente fuerte / N inicial',
                                     'wcc_fraction':'Mayor componente débil / N inicial','od_reachable':'Conexiones OD conservadas'}.get)
    curves=pd.read_csv(RESULTS/'curves_summary.csv')
    selected=curves[curves.area==area].copy()
    selected['removed_pct']=selected.q*100
    selected['Estrategia']=selected.strategy.map({'random':'Fallas aleatorias','degree':'Retiro por grado','betweenness':'Retiro por intermediación'})
    colors=alt.Color('Estrategia:N',scale=alt.Scale(domain=['Fallas aleatorias','Retiro por grado','Retiro por intermediación'],range=['#52775e','#245b85','#b75832']))
    base=alt.Chart(selected).encode(x=alt.X('removed_pct:Q',title='Nodos retirados (%)'),color=colors)
    line=base.mark_line(strokeWidth=2.6).encode(y=alt.Y(f'{metric}_mean:Q',title='Desempeño conservado',scale=alt.Scale(domain=[0,1])),
        tooltip=['Estrategia',alt.Tooltip('removed_pct:Q',format='.1f'),alt.Tooltip(f'{metric}_mean:Q',format='.3f')])
    band=base.transform_filter(alt.datum.strategy=='random').mark_area(opacity=.16).encode(y=alt.Y(f'{metric}_lo:Q',title='Desempeño conservado'),y2=f'{metric}_hi:Q')
    st.altair_chart((band+line).properties(height=380),width='stretch')
    st.caption('Bandas: percentiles 2,5–97,5 de treinta trayectorias aleatorias. No son intervalos de confianza de la media. Los retiros dirigidos usan rankings iniciales fijos.')
    with st.expander('Ver sensibilidad y tablas comparativas'):
        st.dataframe(pd.read_csv(RESULTS/'od_panel_sensitivity.csv'),hide_index=True,width='stretch')
        st.dataframe(pd.read_csv(RESULTS/'morphology.csv'),hide_index=True,width='stretch')
    st.image(str(RESULTS/'figures'/'mapa_impacto.png'),width=750)

with methods:
    st.subheader('Cómo leer esta investigación')
    st.markdown('''1. **Red dirigida y distancia.** Se respetan los sentidos registrados y se minimizan metros de recorrido.
2. **Mismo universo de comparación.** Los pares OD permanecen fijos; las desconexiones contribuyen cero.
3. **Fallas repetidas.** Treinta órdenes aleatorios por área se contrastan con retiros por grado e intermediación.
4. **Sensibilidad.** Se prueban otros rankings, cuatro paneles OD ampliados y rutas por un buffer exterior de 1 km.
5. **Alcance.** La robustez al daño no estima congestión, probabilidad de desastres ni recuperación temporal.''')
    st.latex(r'\widetilde E_P(q)=\frac{\sum_{(u,v)\in P}1/d_q(u,v)}{\sum_{(u,v)\in P}1/d_0(u,v)},\quad 1/\infty=0')
    st.write('El inventario incluye cuatro registros hospital y veintiséis registros police de OSM. Las etiquetas pueden estar incompletas o ser inconsistentes; proximidad no equivale a acceso verificado.')
    execution=json.loads((RESULTS/'notebook_execution.json').read_text(encoding='utf-8'))
    st.success(f'El notebook ejecutó el análisis completo y reprodujo exactamente los {execution["csv_compared"]} CSV científicos comparados.')
    st.download_button('Descargar procedencia y hashes',(RAW/'manifest.json').read_bytes(),file_name='manifest.json',mime='application/json')
    with st.expander('Bibliografía y relación con el curso'):
        st.markdown((ROOT/'REFERENCIAS_VERIFICADAS.md').read_text(encoding='utf-8'))
    st.caption('Datos © OpenStreetMap contributors · https://www.openstreetmap.org/copyright')
