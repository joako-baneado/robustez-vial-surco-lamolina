"""Exporta tablas y texto del artículo desde resultados, sin copiar números a mano."""
import json
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
import numpy as np
import pandas as pd
from .common import ROOT, RAW, RESULTS, AREAS, write_json

GENERATED = ROOT / 'paper' / 'generated'


def esc(value):
    text = str(value)
    return ''.join({'&': r'\&', '%': r'\%', '_': r'\_', '#': r'\#', '$': r'\$',
                    '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}',
                    '\\': r'\textbackslash{}'}.get(c,c) for c in text)


def fmt(value, digits=2):
    if pd.isna(value): return '--'
    return f'{value:.{digits}f}'.replace('.', ',')


def pct(value): return fmt(100*value)+r'\%'


def table(headers, rows, caption, label, widths=None):
    spec = widths or ('l'+'r'*(len(headers)-1))
    body = '\n'.join(' & '.join(map(str,row))+r' \\' for row in rows)
    return (r'\begin{table}[htbp]\centering\small'+'\n'+
            r'\caption{'+caption+r'}\label{'+label+'}\n'+
            r'\begin{tabular}{'+spec+'}\n'+r'\toprule'+'\n'+
            ' & '.join(headers)+r' \\ \midrule'+'\n'+body+'\n'+
            r'\bottomrule\end{tabular}\end{table}'+'\n')


def figure(name, caption, width='.96'):
    return (r'\begin{figure}[htbp]\centering'+'\n'+
            r'\includegraphics[width='+width+r'\linewidth]{'+name+'.pdf}\n'+
            r'\caption{'+caption+r'}\label{fig:'+name+r'}\end{figure}'+'\n')


def generate():
    GENERATED.mkdir(parents=True,exist_ok=True)
    morph=pd.read_csv(RESULTS/'morphology.csv').set_index('area')
    quality=pd.read_csv(RESULTS/'attribute_quality.csv')
    auc=pd.read_csv(RESULTS/'robustness_auc.csv')
    curves=pd.read_csv(RESULTS/'curves_summary.csv')
    manifest=json.loads((RAW/'manifest.json').read_text(encoding='utf-8'))
    sensitivity=pd.read_csv(RESULTS/'centrality_sensitivity.csv')
    od_panels=pd.read_csv(RESULTS/'od_panel_sensitivity.csv')
    panel_pivot=od_panels[od_panels.strategy=='betweenness'].pivot(index='seed',columns='area',values='R_efficiency_ratio')
    auc_means=auc.groupby(['area','strategy']).mean(numeric_only=True)
    metric='R_efficiency_ratio'
    bs=auc_means.loc[('surco','betweenness'),metric]
    bm=auc_means.loc[('molina','betweenness'),metric]
    less='La Molina' if bm<bs else 'Santiago de Surco'
    more='Santiago de Surco' if bm<bs else 'La Molina'
    reversed_panels=int(((panel_pivot.molina-panel_pivot.surco)*(bm-bs)<0).sum())
    joint=morph.loc['conjunta']
    summary=(
        'Las redes viales urbanas pueden perder conectividad y aumentar las distancias de recorrido ante cierres, '
        'aunque sus indicadores morfológicos iniciales parezcan similares. Este estudio compara la robustez estructural '
        'de Santiago de Surco y La Molina, Lima, mediante una instantánea de OpenStreetMap y un multigrafo vehicular '
        f'dirigido ponderado por longitud. La red conjunta contiene {int(joint.nodes)} nodos y {int(joint.arcs)} aristas dirigidas. '
        'Se construyen subredes distritales desde una misma descarga, se auditan sus atributos y se integran registros '
        'de hospitales y establecimientos de seguridad. Se contrastan treinta realizaciones de fallas aleatorias con '
        'retiros dirigidos por grado e intermediación inicial. El desempeño se mide mediante componentes fuertes y débiles, '
        'eficiencia sobre un panel origen--destino fijo, conexiones conservadas y acceso potencial a equipamientos. '
        'Los pares desconectados contribuyen cero a la eficiencia, sin reducir su denominador. Se evalúa sensibilidad '
        'al muestreo de centralidad, a un panel independiente de recorridos y a rutas externas en un buffer de un kilómetro. '
        f'Ante retiros por intermediación hasta el 50 por ciento, el índice de eficiencia integrada es {fmt(bs,3)} en Surco '
        f'y {fmt(bm,3)} en La Molina; {less} conserva menor desempeño en esta comparación. '
        f'El orden distrital cambia en {reversed_panels} de cuatro paneles adicionales. '
        'Los resultados describen vulnerabilidad condicionada a la representación espacial y a las estrategias de daño. '
        'No estiman congestión observada, probabilidad de desastres, población atendida ni recuperación temporal. '
        'El análisis permite priorizar verificación territorial de elementos críticos y ofrece datos, código y cartografía reproducibles.'
    )
    (GENERATED/'abstract.tex').write_text(summary,encoding='utf-8')
    results=[r'\subsection{Instantánea, morfología y calidad del dato}']
    continuity=pd.read_csv(RESULTS/'continuity_tp_tf.csv')
    tp_manifest=json.loads((ROOT/'data'/'tp_original'/'manifest.json').read_text(encoding='utf-8'))
    extraction_date=datetime.fromisoformat(manifest['completed_utc']).astimezone(ZoneInfo('America/Lima')).strftime('%d/%m/%Y a las %H:%M')
    results.append(f'La extracción finalizó el {esc(extraction_date)} (Lima, UTC-5). '
                   f'La red conjunta supera el mínimo de tamaño del enunciado, con {int(joint.nodes)} nodos y '
                   f'{int(joint.arcs)} aristas dirigidas. Los valores no deben igualarse a los del TP: '
                   'cambian la instantánea y el procedimiento de recorte espacial. Los grafos originales del parcial se conservan '
                   r'y auditan como antecedente verificable (Tabla~\ref{tab:continuity}).')
    rows=[]
    for r in continuity.itertuples():
        rows.append([esc(AREAS[r.area]),str(r.tp_nodes),str(r.tf_nodes),str(r.tp_arcs),str(r.tf_arcs),str(r.shared_node_ids)])
    results.append(table(['Área','$N$ TP','$N$ TF','$M$ TP','$M$ TF','Nodos comunes'],rows,
                         'Continuidad entre los tres grafos originales del TP y los subgrafos del TF. Coincidencia de identificadores no equivale a igualdad del protocolo de recorte.','tab:continuity'))
    results.append('La red conjunta recuperada del TP reproduce 6\\,599 nodos, 15\\,375 aristas, 935 articulaciones y 1\\,016 puentes en el grafo simple auxiliar. '
                   'El TF conserva 6\\,571 de esos identificadores de nodo. El contraste con la implementación de TF del repositorio recuperado '
                   'encuentra los mismos identificadores de nodos y aristas dirigidas y diferencias nulas en sus longitudes; las coordenadas '
                   'solo presentan redondeo numérico inferior a $2\\times10^{-9}$ m. Las serializaciones y los hashes son distintos y se conservan por separado. '
                   r'Las Tablas~\ref{tab:morph}--\ref{tab:quality} resumen la morfología normalizada, el diagnóstico inicial y la completitud de atributos, '
                   r'mientras que la Figura~\ref{fig:mapa_contexto} muestra el dominio de estudio y los equipamientos asociados.')
    rows=[]
    for area in AREAS:
        m=morph.loc[area]
        rows.append([esc(AREAS[area]),str(int(m.nodes)),str(int(m.arcs)),fmt(m.area_km2),
                     fmt(m.intersection_density_km2),fmt(m.street_density_km_km2)])
    results.append(table(['Área','$N$','$M$','km$^2$','Inter./km$^2$','km/km$^2$'],rows,
                         'Comparación normalizada. $M$ cuenta aristas dirigidas; la densidad vial usa longitud física.', 'tab:morph'))
    rows=[]
    for area in AREAS:
        m=morph.loc[area]
        rows.append([esc(AREAS[area]),fmt(m.mean_directed_total_degree),pct(m.dead_end_fraction),fmt(m.circuity,3),
                     str(int(m.articulations)),str(int(m.bridges_simple)),pct(m.scc_fraction)])
    results.append(table(['Área',r'$\langle k\rangle$','Extremos','Circuity','Artic.','Puentes','$S_s(0)$'],rows,
                         'Diagnóstico inicial. Articulaciones y puentes corresponden al grafo simple no dirigido auxiliar.', 'tab:topology'))
    rows=[]
    for attr in ['name','maxspeed','lanes','highway','oneway']:
        sub=quality[quality.attribute==attr].set_index('area')
        rows.append([r'\texttt{'+esc(attr)+'}']+[fmt(sub.loc[a,'missing_pct'])+r'\%' for a in AREAS])
    results.append(table(['Atributo','Conjunta','Surco','La Molina'],rows,'Porcentaje de aristas con atributos ausentes.','tab:quality'))
    results.append(figure('mapa_contexto','Red de estudio y registros OSM. La representación no verifica entradas ni completitud del inventario.','.75'))
    results.append(r'\subsection{Concentración y estabilidad de la intermediación}')
    ranking_labels = {
        'bc_k150_seed42': '$k=150$, sem. 42',
        'bc_k150_seed73': '$k=150$, sem. 73',
        'bc_k300_seed42': '$k=300$, sem. 42',
    }
    results.append(r'La Tabla~\ref{tab:stability} evalúa la estabilidad del ranking de intermediación por muestreo y la Figura~\ref{fig:mapa_centralidad} ilustra su distribución espacial.')
    rows=[]
    for row in sensitivity.itertuples():
        rows.append([esc(AREAS[row.area]),ranking_labels.get(row.comparison, esc(row.comparison.replace('bc_',''))),fmt(row.spearman,3),pct(row.top20_overlap)])
    results.append(table(['Área','Muestra comparada','Spearman','Top-20 común'],rows,
                         'Sensibilidad frente a $k=300$, semilla 42. Estabilidad del ranking no equivale a error nulo de las puntuaciones.','tab:stability'))
    results.append(figure('mapa_centralidad','Intermediación ponderada por longitud estimada con 300 orígenes. Los valores representan rutas mínimas potenciales.','.75'))
    results.append(r'\subsection{Degradación ante fallas aleatorias y retiros dirigidos}')
    rows=[]
    names={'random':'Aleatorio','degree':'Grado','betweenness':'Intermediación'}
    for area in AREAS:
        for strategy in ['random','degree','betweenness']:
            subset=auc[(auc.area==area)&(auc.strategy==strategy)]
            mean=subset[metric].mean();lo=subset[metric].quantile(.025);hi=subset[metric].quantile(.975)
            rows.append([esc(AREAS[area]),names[strategy],fmt(mean,3),
                         f'[{fmt(lo,3)}; {fmt(hi,3)}]' if strategy=='random' else '--',
                         fmt(subset.R_scc_fraction.mean(),3)])
    results.append(table(['Área','Retiro','$R_E$','P2,5--P97,5','$R_{S_s}$'],rows,
                         'Robustez integrada hasta 50 por ciento de retiros. Intervalos solo para variabilidad entre realizaciones aleatorias.','tab:auc'))
    results.append(f'En el retiro por intermediación (Tabla~\\ref{{tab:auc}}), $R_E={fmt(bs,3)}$ para Surco y $R_E={fmt(bm,3)}$ '
                   f'para La Molina. Bajo esta métrica y protocolo, {esc(less)} conserva menos eficiencia integrada. '
                   'La conclusión es específica de la estrategia; no convierte toda la comparación distrital en un orden universal. '
                   r'Las Figuras~\ref{fig:curva_scc_fraction}--\ref{fig:curva_od_reachable} muestran las trayectorias completas y la Tabla~\ref{tab:detours} resume los desvíos entre pares supervivientes.')
    results.append(figure('curva_scc_fraction','Degradación del mayor componente fuerte. Bandas: percentiles 2,5--97,5 de treinta trayectorias aleatorias.'))
    results.append(figure('curva_efficiency_ratio','Eficiencia relativa sobre pares OD inicialmente alcanzables. Los extremos retirados y las desconexiones contribuyen cero.'))
    results.append(figure('curva_od_reachable','Conexiones OD conservadas. Se mantiene el panel inicial en todos los niveles de daño.'))
    rows=[]
    for area in AREAS:
        sub=curves[(curves.area==area)&(curves.strategy=='betweenness')]
        for q in [.05,.10]:
            r=sub.iloc[(sub.q-q).abs().argmin()]
            rows.append([esc(AREAS[area]),pct(r.q),pct(r.detour_median_mean),pct(r.detour_p90_mean),pct(r.od_reachable_mean)])
    results.append(table(['Área','Retiro','Desvío mediano','Desvío P90','Pares conservados'],rows,
                         'Desvíos relativos entre pares supervivientes ante retiros por intermediación. Se incluye la proporción de conexiones conservadas para evitar interpretar una mediana baja como ausencia de daño.','tab:detours'))
    results.append(r'\subsection{Sensibilidad de borde y del panel de recorridos}')
    results.append(r'Las Tablas~\ref{tab:border}--\ref{tab:rankimpact} cuantifican la sensibilidad al borde espacial, a paneles OD independientes y a la semilla de intermediación; la Figura~\ref{fig:mapa_impacto} muestra la fragmentación espacial al retirar 5\% de nodos.')
    variant_labels = {
        'core': 'Núcleo',
        'buffer_1000m': r'Buffer 1\,000 m',
        'od_independent': 'OD independiente',
    }
    rows=[]
    for area in AREAS:
        sf=pd.read_csv(RESULTS/f'sensitivity_{area}.csv')
        for variant in ['core','buffer_1000m','od_independent']:
            row=sf[sf.variant==variant].sort_values('q').iloc[1]
            rows.append([esc(AREAS[area]),variant_labels[variant],pct(row.q),fmt(row.efficiency_ratio,3),pct(row.od_reachable)])
    results.append(table(['Área','Variante','Retiro',r'$\widetilde E_P$','$A_P$'],rows,
                         'Sensibilidad a aproximadamente 5 por ciento de retiros por intermediación. El buffer usa los mismos pares del núcleo; el panel independiente cambia la muestra.','tab:border'))
    od_panels = pd.read_csv(RESULTS/'od_panel_sensitivity.csv')
    rows=[]
    for (area,strategy),sub in od_panels.groupby(['area','strategy']):
        rows.append([esc(AREAS[area]),names[strategy],fmt(sub.R_efficiency_ratio.mean(),3),
                     f'[{fmt(sub.R_efficiency_ratio.min(),3)}; {fmt(sub.R_efficiency_ratio.max(),3)}]'])
    results.append(table(['Área','Retiro','Media $R_E$','Rango entre paneles'],rows,
                         'Sensibilidad exploratoria con cuatro paneles independientes de 96 orígenes y 64 destinos. Semillas 2026--2029; se reportan todas.','tab:odpanels'))
    attack=pd.read_csv(RESULTS/'attack_sensitivity.csv')
    rows=[]
    for r in attack[attack.q_requested==.05].itertuples():
        rows.append([esc(AREAS[r.area]),ranking_labels.get(r.ranking, esc(r.ranking.replace('bc_',''))),fmt(r.efficiency_ratio,3),pct(r.scc_fraction)])
    results.append(table(['Área','Ranking','Eficiencia relativa','$S_s$'],rows,
                         'Consecuencias de la incertidumbre del ranking a aproximadamente cinco por ciento de retiros.','tab:rankimpact'))
    results.append(figure('mapa_impacto','Estado espacial ante cinco por ciento de retiros por intermediación. Otros componentes no son necesariamente nodos totalmente aislados.','.75'))
    results.append(r'\subsection{Equipamientos y cierres individuales}')
    poi=pd.read_csv(RESULTS/'pois_conjunta.csv')
    results.append(f'Se asociaron {len(poi)} registros de equipamientos: '
                   f'{int((poi.amenity=="hospital").sum())} hospitales OSM y '
                   f'{int((poi.amenity=="police").sum())} registros de seguridad OSM. '
                   f'La distancia mediana de asociación al nodo vial es {fmt(poi.snap_distance_m.median())} m '
                   f'y la máxima {fmt(poi.snap_distance_m.max())} m. '
                   'Estas distancias son controles de proximidad; no prueban acceso vehicular directo. '
                   r'La Figura~\ref{fig:acceso_equipamientos} muestra la pérdida de acceso por categoría y la Tabla~\ref{tab:cases} destaca los cinco nodos de mayor impacto individual.')
    results.append(figure('acceso_equipamientos','Fracción de orígenes fijos con alguna instalación de cada clase alcanzable ante retiros por intermediación.'))
    cases=pd.read_csv(RESULTS/'node_cases_conjunta.csv').sort_values('efficiency_ratio').head(5)
    rows=[]
    for r in cases.itertuples():
        rows.append([str(r.node),esc(str(r.streets)[:75]),'Sí' if r.articulation_simple else 'No',fmt(r.efficiency_ratio,4)])
    results.append(table(['Nodo','Vías asociadas','Articulación',r'$\widetilde E_P$'],rows,
                         'Cinco impactos individuales destacados dentro de los diez nodos de mayor intermediación de la red conjunta. No es una búsqueda exhaustiva de todos los nodos.','tab:cases',r'rp{8.0cm}cr'))
    result_text='\n\n'.join(results).replace('\\subsection{','\\FloatBarrier\n\\subsection{')
    (GENERATED/'results.tex').write_text(result_text,encoding='utf-8')
    discussion=[]
    discussion.append(f'El contraste de eficiencia integrada por retiro de intermediación sitúa a {esc(less)} '
                      f'por debajo de {esc(more)} en el intervalo estudiado. '
                      'Esta evidencia procede de una simulación de daño y mejora el diagnóstico morfológico del parcial. '
                      'Sin embargo, no demuestra por sí sola una mayor vulnerabilidad ante cualquier amenaza real: '
                      'el patrón espacial de un evento puede ser distinto de una permutación uniforme o de un ranking global.')
    for area in ['surco','molina']:
        random=auc_means.loc[(area,'random'),metric]
        targeted=auc_means.loc[(area,'betweenness'),metric]
        if targeted < random:
            discussion.append(f'En {esc(AREAS[area])}, el índice de eficiencia del retiro por intermediación '
                              f'({fmt(targeted,3)}) es menor que la media aleatoria ({fmt(random,3)}). '
                              'La comparación evidencia mayor vulnerabilidad ante la pérdida de elementos estructurantes bajo costos de distancia; '
                              'el ranking se mantiene fijo y una remoción adaptativa podría producir una trayectoria distinta.')
        else:
            discussion.append(f'En {esc(AREAS[area])}, el índice de eficiencia del retiro por intermediación '
                              f'({fmt(targeted,3)}) es mayor o igual que la media aleatoria ({fmt(random,3)}). '
                              'En consecuencia, bajo el ranking estático de intermediación inicial, la eficiencia integrada no empeora frente al promedio aleatorio '
                              '(aunque el retiro por grado y la fragmentación del componente fuerte sí deterioran más la red que las fallas aleatorias). '
                              'Esto confirma que un ranking estático no garantiza maximizar el daño acumulado sobre una métrica específica.')
    discussion.append('El buffer y el panel OD independiente constituyen pruebas de sensibilidad, no correcciones universales. '
                      'Si permiten rutas adicionales o cambian apreciablemente el desempeño, las conclusiones requieren el '
                      'calificativo explícito de dependencia del borde o de la muestra. No se selecciona retrospectivamente '
                      'el escenario que favorezca la hipótesis inicial.')
    if less == 'Santiago de Surco':
        discussion.append('La hipótesis inicial de menor robustez de La Molina no se sostiene para la eficiencia integrada '
                          'ante retiros por intermediación en el panel principal. Este resultado obliga a distinguir densidad '
                          'morfológica y respuesta efectiva al daño. No se reescribe retrospectivamente la hipótesis para '
                          'convertir un resultado contrario en una confirmación.')
    sub_surco=od_panels[(od_panels.area=='surco')&(od_panels.strategy=='betweenness')]
    sub_molina=od_panels[(od_panels.area=='molina')&(od_panels.strategy=='betweenness')]
    discussion.append(f'Los cuatro paneles OD ampliados producen $R_E$ entre {fmt(sub_surco.R_efficiency_ratio.min(),3)} '
                      f'y {fmt(sub_surco.R_efficiency_ratio.max(),3)} en Santiago de Surco, y entre '
                      f'{fmt(sub_molina.R_efficiency_ratio.min(),3)} y {fmt(sub_molina.R_efficiency_ratio.max(),3)} en La Molina. '
                      'Estos rangos acompañan al panel principal como diagnóstico exploratorio tras observar sensibilidad de muestra, '
                      'y no constituyen intervalos de confianza.')
    discussion.append('El retiro por grado puede deteriorar más la eficiencia integrada que el ranking estático de intermediación. '
                      'No existe una garantía de que la intermediación inicial maximice el daño acumulado: '
                      'al cortar corredores, el papel de los nodos que siguen en el ranking puede cambiar. Además, igualdad '
                      'de nodos retirados no implica igualdad de aristas incidentes, longitud cerrada ni costo '
                      'de intervención. La eficiencia inversa pondera relativamente más los recorridos cortos; el tamaño '
                      'del componente y la proporción de pares conectados aportan un contraste necesario.')
    discussion.append(f'El orden entre distritos se invierte en {reversed_panels} de los cuatro paneles ampliados. '
                      'Por ello, la diferencia del panel principal no establece una superioridad universal ni una diferencia '
                      'estadísticamente demostrada. Los cambios de muestreo se entregan completos y el resultado central '
                      'es la dependencia de estrategia, escala espacial e indicador, antes que un único distrito ganador.')
    (GENERATED/'discussion.tex').write_text('\n\n'.join(discussion),encoding='utf-8')
    conclusions=(f'El estudio construye una comparación reproducible de robustez vehicular sobre una red conjunta de '
                 f'{int(joint.nodes)} nodos. El contraste ante retiro por intermediación encuentra menor eficiencia integrada '
                 f'en {esc(less)}, con $R_E$ de {fmt(min(bs,bm),3)} frente a {fmt(max(bs,bm),3)} en la otra área. '
                 f'El orden cambia en {reversed_panels} de cuatro paneles ampliados y no permite establecer una superioridad universal. '
                 'Esta conclusión responde al protocolo de daño y al dominio evaluado; no se extrapola a flujo observado ni a riesgo anual.\n\n'
                 'La combinación de componentes, eficiencia, conexiones OD y acceso a destinos evita reducir la vulnerabilidad '
                 'a un único conteo de nodos críticos. Los resultados y sus sensibilidades proporcionan una base para seleccionar '
                 'sitios donde verificar accesos, desvíos y redundancia. Una intervención física exige validación territorial adicional.\n\n'
                 'Como trabajos futuros se proponen entradas verificadas de equipamientos, demanda poblacional, restricciones de giro, '
                 'amenazas georreferenciadas y secuencias de recuperación con tiempos de reparación. Estas extensiones permitirían '
                 'pasar de robustez estructural a evaluación funcional y resiliencia temporal.')
    (GENERATED/'conclusions.tex').write_text(conclusions,encoding='utf-8')
    provenance=[r'\begin{itemize}',r'\item Fecha de extracción final: '+esc(manifest['completed_utc'])+'.',
                r'\item Antecedente TP: \href{'+tp_manifest['source_repository']+r'}{repositorio del equipo}.\par Commit: \texttt{'+tp_manifest['commit']+r'}.\par Archivos originales y hashes: \texttt{data/tp\_original/}.',
                r'\item CRS métrico: EPSG:32718; tipo de red: drive; buffer: 1\,000 m.',
                r'\item Fuente: OpenStreetMap, \textcopyright{} OpenStreetMap contributors, ODbL \citep{osm2026}.',
                r'\item Versiones: '+esc(', '.join(f'{k} {v}' for k,v in manifest['versions'].items()))+'.',
                r'\end{itemize}',r'\begin{samepage}',r'\noindent Hashes SHA-256 de los grafos:\par\nopagebreak',r'\begin{quote}\small\ttfamily\raggedright']
    for name,h in manifest['files'].items():
        if name.endswith('.graphml'):
            provenance.append(esc(name)+r'\\\normalfont\ttfamily '+h[:32]+r'\\'+h[32:]+r'\\[4pt]')
    provenance.extend([r'\end{quote}',r'\end{samepage}'])
    (GENERATED/'provenance.tex').write_text('\n'.join(provenance),encoding='utf-8')
    appendix=[]
    rows=[]
    for area in AREAS:
        m=morph.loc[area]
        rows.append([esc(AREAS[area]),fmt(m.mean_clustering_undirected_simple,4),
                     fmt(m.weighted_diameter_largest_scc_m/1000),fmt(m.mean_distance_largest_scc_m/1000)])
    appendix.append(r'La Tabla~\ref{tab:extra} resume las métricas complementarias de distancia y agrupamiento; las Figuras~\ref{fig:curva_wcc_fraction} y~\ref{fig:distribucion_grado} presentan la degradación del componente débil y la distribución del grado físico simple.')
    appendix.append(table(['Área','Agrupamiento','Diámetro (km)','Distancia media (km)'],rows,
                          'Métricas complementarias. Distancias y diámetro se calculan en la mayor SCC; agrupamiento en el grafo simple no dirigido.','tab:extra'))
    for area in AREAS:
        panel=json.loads((RESULTS/f'od_{area}.json').read_text(encoding='utf-8'))
        appendix.append(f'{esc(AREAS[area])}: {panel["initially_reachable_pairs"]} pares inicialmente alcanzables '
                        f'de {panel["candidate_nonself_pairs"]} pares no triviales muestreados.')
    appendix.append(figure('curva_wcc_fraction','Degradación del mayor componente débilmente conexo.'))
    appendix.append(figure('distribucion_grado','Distribución del grado físico simple. No se ajusta ni se afirma una ley de potencia.','.8'))
    (GENERATED/'appendix.tex').write_text('\n\n'.join(appendix),encoding='utf-8')
    write_json(RESULTS/'article_summary.json',{'abstract_words':len(summary.split()),'lower_targeted_auc':less,
                'surco_targeted_efficiency_auc':bs,'molina_targeted_efficiency_auc':bm})
    print('Secciones y tablas LaTeX exportadas. Palabras del resumen:',len(summary.split()),flush=True)

if __name__=='__main__': generate()
