import json
import numpy as np
import pandas as pd
import geopandas as gpd
import osmnx as ox
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from .common import RAW, RESULTS, AREAS
from .metrics import RoadNetwork

FIGURES = RESULTS / 'figures'
COLORS = {'surco': '#245b85', 'molina': '#b75832', 'conjunta': '#52775e',
          'random': '#52775e', 'betweenness': '#b75832', 'degree': '#245b85'}
LABELS = {'random': 'Fallas aleatorias', 'betweenness': 'Retiro por intermediación', 'degree': 'Retiro por grado'}


def style():
    FIGURES.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13, 'axes.labelsize':14,
                         'xtick.labelsize':13,'ytick.labelsize':13,'legend.fontsize':13,'axes.spines.top': False,
                         'axes.spines.right': False, 'axes.titleweight': 'bold',
                         'axes.labelcolor': '#273444', 'text.color': '#273444', 'savefig.facecolor': 'white'})


def save(fig, name):
    fig.savefig(FIGURES / f'{name}.pdf', bbox_inches='tight')
    fig.savefig(FIGURES / f'{name}.png', dpi=180, bbox_inches='tight')
    plt.close(fig)


def map_finish(ax, title):
    ax.set_title(title, loc='left', pad=14, fontsize=15)
    ax.set_aspect('equal')
    xmin, xmax = ax.get_xlim(); ymin, ymax = ax.get_ylim()
    length = 2000
    x = xmin + .05*(xmax-xmin); y = ymin+.06*(ymax-ymin)
    ax.plot([x, x+length], [y,y], c='#273444', linewidth=3)
    ax.text(x+length/2, y+.015*(ymax-ymin), '2 km', ha='center', fontsize=11)
    ax.annotate('N', xy=(.94,.94), xytext=(.94,.85), xycoords='axes fraction',
                ha='center', arrowprops={'arrowstyle': '-|>', 'color': '#273444'})
    ax.text(.02, -.035, 'UTM 18S · EPSG:32718 | © OpenStreetMap contributors | elaboración propia',
            transform=ax.transAxes, fontsize=9)
    ax.set_axis_off()


def maps():
    graph = ox.load_graphml(RAW / 'conjunta.graphml')
    nodes, edges = ox.graph_to_gdfs(graph)
    boundaries = gpd.read_file(RAW / 'boundaries.geojson').to_crs(32718)
    bc = pd.read_csv(RESULTS / 'centrality_conjunta.csv').set_index('node')['bc_k300_seed42']
    pois = pd.read_csv(RESULTS / 'pois_conjunta.csv')
    fig, ax = plt.subplots(figsize=(8,8))
    for key in ['surco', 'molina']:
        boundaries[boundaries.area_key == key].plot(ax=ax, facecolor=COLORS[key], edgecolor='white', alpha=.13)
    edges.plot(ax=ax, color='#637581', linewidth=.35)
    for key, marker, color, label in [('hospital', 'P', '#b75832', 'Hospital OSM'), ('police', '^', '#245b85', 'Seguridad OSM')]:
        sub = pois[pois.amenity == key]
        ax.scatter(sub.point_x, sub.point_y, marker=marker, c=color, s=40, edgecolors='white', linewidths=.5, label=f'{label} (n={len(sub)})')
    handles, labels = ax.get_legend_handles_labels()
    handles += [Line2D([0],[0],color=COLORS[k],lw=6,alpha=.5) for k in ['surco','molina']]
    labels += ['Santiago de Surco', 'La Molina']
    ax.legend(handles, labels, loc='lower right', fontsize=11.5)
    map_finish(ax, 'Área de estudio y equipamientos registrados')
    save(fig, 'mapa_contexto')
    fig, ax = plt.subplots(figsize=(8,8))
    boundaries.boundary.plot(ax=ax,color='#c1c9ce',linewidth=.7)
    edges.plot(ax=ax,color='#d8dfe3',linewidth=.4)
    display = nodes.loc[bc.sort_values().index]
    sc = ax.scatter(display.x,display.y,c=bc.loc[display.index],s=3+bc.loc[display.index]*650,
                    cmap='inferno',rasterized=True)
    cb = fig.colorbar(sc,ax=ax,fraction=.025,pad=.02,shrink=.65)
    cb.set_label('Intermediación normalizada · k=300',fontsize=11.5)
    cb.ax.tick_params(labelsize=10)
    map_finish(ax,'Concentración de rutas mínimas potenciales')
    save(fig,'mapa_centralidad')
    # Map the network's actual loss after 5% targeted removal.
    ordered = bc.sort_values(ascending=False, kind='stable').index.tolist()
    removed = ordered[:int(.05*len(graph))]
    damaged = graph.copy(); damaged.remove_nodes_from(removed)
    import networkx as nx
    giant = max(nx.strongly_connected_components(damaged),key=len)
    other = [n for n in graph if n not in giant and n not in removed]
    fig,ax=plt.subplots(figsize=(8,8))
    boundaries.boundary.plot(ax=ax,color='#c1c9ce',linewidth=.7)
    edges.plot(ax=ax,color='#d8dfe3',linewidth=.35)
    ax.scatter(nodes.loc[list(giant)].x,nodes.loc[list(giant)].y,s=3,color='#52775e',label='Mayor componente fuerte')
    ax.scatter(nodes.loc[other].x,nodes.loc[other].y,s=5,color='#245b85',label='Otros componentes')
    ax.scatter(nodes.loc[removed].x,nodes.loc[removed].y,s=12,color='#b75832',marker='x',label='Intersecciones retiradas')
    ax.legend(loc='lower right',fontsize=11.5)
    map_finish(ax,'Fragmentación ante 5% de retiros por intermediación')
    save(fig,'mapa_impacto')


def curves():
    data=pd.read_csv(RESULTS/'curves_summary.csv')
    for metric,title in [('scc_fraction','Componente fuerte / N inicial'),
                         ('wcc_fraction','Componente débil / N inicial'),
                         ('efficiency_ratio','Eficiencia relativa'),
                         ('od_reachable','Conexiones OD conservadas')]:
        fig,axes=plt.subplots(1,3,figsize=(12,3.6),sharey=True)
        for ax,area in zip(axes,AREAS):
            for strategy in ['random','degree','betweenness']:
                sub=data[(data.area==area)&(data.strategy==strategy)].sort_values('q')
                ax.plot(sub.q*100,sub[f'{metric}_mean'],label=LABELS[strategy],c=COLORS[strategy],lw=1.8)
                if strategy=='random':
                    ax.fill_between(sub.q*100,sub[f'{metric}_lo'],sub[f'{metric}_hi'],color=COLORS[strategy],alpha=.18)
            ax.set_title(AREAS[area],fontsize=13.5)
            ax.set_xlabel('Nodos retirados (%)'); ax.set_ylim(-.02,1.04); ax.grid(alpha=.15)
        axes[0].set_ylabel(title)
        handles,labels=axes[0].get_legend_handles_labels()
        fig.legend(handles,labels,loc='lower center',ncol=3,bbox_to_anchor=(.5,-.09),frameon=False)
        fig.tight_layout(); save(fig,f'curva_{metric}')
    fig,axes=plt.subplots(1,2,figsize=(9,3.5))
    for ax,kind,title in zip(axes,['hospital','police'],['Hospitales OSM','Seguridad OSM']):
        for area in ['surco','molina']:
            sub=data[(data.area==area)&(data.strategy=='betweenness')].sort_values('q')
            ax.plot(sub.q*100,sub[f'{kind}_facility_reachable_mean'],label=AREAS[area],color=COLORS[area])
        ax.set_title(title);ax.set_xlabel('Nodos retirados (%)');ax.set_ylim(-.02,1.04);ax.grid(alpha=.15)
    axes[0].set_ylabel('Orígenes con algún equipamiento alcanzable')
    axes[1].legend();fig.tight_layout();save(fig,'acceso_equipamientos')
    # Discrete degree distribution is not evidence of a scale-free law.
    fig,ax=plt.subplots(figsize=(6,3.5))
    for area in ['surco','molina']:
        frame=pd.read_csv(RESULTS/f'nodes_{area}.csv')
        dist=frame.physical_degree.value_counts(normalize=True).sort_index()
        ax.plot(dist.index,dist.values,marker='o',label=AREAS[area],color=COLORS[area])
    ax.set_xlabel('Grado del grafo físico simple');ax.set_ylabel('Proporción de nodos');ax.legend();ax.grid(alpha=.15)
    fig.tight_layout();save(fig,'distribucion_grado')


def main():
    style(); maps(); curves()

if __name__=='__main__': main()
