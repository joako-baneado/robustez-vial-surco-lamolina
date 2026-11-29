"""Diapositivas locales en LaTeX/PDF y guion sincronizado de diez minutos."""
from pathlib import Path
import json
import pandas as pd

ROOT=Path(__file__).resolve().parent
DIR=ROOT/'presentation';DIR.mkdir(exist_ok=True)

NARRATION=[
'''Este trabajo evalúa la vulnerabilidad estructural de las redes viales de Santiago de Surco y La Molina. La pregunta es qué cambia en la conectividad, las distancias de recorrido y el acceso a equipamientos cuando se retiran intersecciones o se cierran tramos. El estudio continúa el trabajo parcial y añade simulaciones, análisis de sensibilidad y validaciones reproducibles. Nuestro modelo es vehicular, dirigido y ponderado por longitud. Esto permite estudiar alternativas de conexión, pero no estimar congestión observada ni tiempos reales. La sustentación será narrada con la voz de los integrantes del equipo; este guion permite preparar y ensayar la exposición. Durante la presentación distinguiremos los resultados comprobados de sus límites y de las recomendaciones que necesitan verificación territorial.''',
'''Primero aseguramos la continuidad con el trabajo parcial. Recuperamos sus tres grafos originales desde el repositorio del equipo y conservamos el identificador del commit y los hashes de cada archivo. GraphML es el formato que guarda nodos, conexiones y atributos; permite recalcular sin descargar otra vez OpenStreetMap. El grafo conjunto del parcial tiene seis mil quinientos noventa y nueve nodos y quince mil trescientas setenta y cinco aristas. La red conjunta del final tiene seis mil seiscientos noventa y seis nodos y quince mil quinientas aristas. Conserva seis mil quinientos setenta y un identificadores anteriores. Las diferencias combinan fecha y procedimiento de recorte: no prueban, por sí solas, una evolución temporal de la ciudad.''',
'''Para el final construimos una sola extracción común de OpenStreetMap alrededor de la unión distrital, con un margen exterior de un kilómetro. Conservamos todas las componentes y proyectamos a UTM dieciocho sur para calcular metros y áreas correctamente. La red contextual pasa de cincuenta y un mil cuatrocientos veintiún nodos antes de simplificar a trece mil trescientos treinta y nueve después. Luego obtenemos subgrafos distritales consistentes. Auditamos nombres, carriles, velocidades y sentidos. Como las velocidades están incompletas, no inventamos tiempos de viaje. También integramos cuatro registros hospital y veintiséis registros police de OpenStreetMap. Estas etiquetas no equivalen a un inventario oficial ni a entradas verificadas en campo.''',
'''El modelo es un multigrafo dirigido: una calle de doble sentido puede representarse mediante dos aristas, y varias vías distintas pueden conectar el mismo par de nodos. Por eso cerrar una intersección y cerrar un tramo físico son intervenciones diferentes. Para rutas mínimas usamos la menor longitud entre alternativas disponibles y respetamos su dirección. Definimos un panel fijo de cuarenta y ocho orígenes y treinta y dos destinos, excluyendo autopares y conexiones inicialmente imposibles. Si después desaparece un extremo o una ruta, ese par permanece en el denominador y aporta cero a la eficiencia. Esta decisión evita que el análisis parezca mejorar simplemente porque se dejaron de contar los viajes que ya no pueden realizarse.''',
'''Comparamos tres estrategias de daño: fallas aleatorias uniformes, retiros por grado y retiros por intermediación. Los rankings dirigidos se calculan sobre la red inicial y no se actualizan después de cada corte. Para cada una de las tres áreas ejecutamos treinta trayectorias aleatorias; con las dos dirigidas obtenemos noventa y seis trayectorias principales. Evaluamos desde cero hasta cincuenta por ciento de nodos retirados, con más detalle al inicio. Cada trayectoria elimina conjuntos anidados, de modo que conectividad y eficiencia no deberían aumentar. Las bandas de los gráficos son percentiles entre realizaciones aleatorias. Describen variabilidad experimental y no deben presentarse como intervalos de confianza de la media ni como probabilidades de desastres reales.''',
'''El diagnóstico inicial muestra diferencias morfológicas claras. Surco tiene alrededor de ciento cuatro intersecciones por kilómetro cuadrado y La Molina alrededor de cuarenta y seis. La proporción de extremos de calle es aproximadamente diez por ciento en Surco y diecisiete por ciento en La Molina. Esos resultados motivaron la hipótesis de mayor vulnerabilidad de La Molina, pero no la demuestran. La intermediación identifica concentración de rutas mínimas potenciales, no flujo vehicular observado. Para comprobar la aproximación comparamos muestras de ciento cincuenta y trescientos orígenes y dos semillas. Las puntuaciones tienen correlación alta, aunque algunos integrantes del grupo de veinte nodos principales cambian. Por eso también analizamos si esa variación modifica las consecuencias del daño.''',
'''El primer resultado experimental es la degradación del mayor componente fuertemente conexo. Dentro de él existen rutas dirigidas de ida y vuelta entre sus nodos. Su tamaño se divide por el número inicial de nodos, sin cambiar el denominador conforme avanza el daño. También calculamos componentes débiles, que ignoran los sentidos de circulación. La red conjunta comienza con alrededor del noventa y siete coma ochenta y cinco por ciento de sus nodos en la mayor componente fuerte. Conservar las componentes pequeñas evita elevar artificialmente ese valor. Las curvas permiten comparar la fragmentación ante cada estrategia, pero no explican por sí solas cuánto se alargan los recorridos. Para eso necesitamos la eficiencia y la proporción de pares que siguen conectados.''',
'''La eficiencia se calcula con inversos de distancias dirigidas y se normaliza por el estado inicial. Un par desconectado contribuye cero. Resumimos cada curva con su área integrada sobre el mismo intervalo de daño. Ante retiros por intermediación, el índice principal es cero coma uno siete nueve en Surco y cero coma dos cinco cuatro en La Molina. En esta comparación Surco conserva menos eficiencia integrada, lo que contradice la inferencia inicial basada únicamente en densidad. El retiro por grado puede ser más dañino que un ranking estático de intermediación. No hay garantía de que la centralidad inicial siga identificando los elementos más perjudiciales después de muchos cortes. Además, retirar igual número de nodos no significa cerrar igual longitud vial.''',
'''Antes de concluir que existe un distrito ganador, ampliamos el análisis a cuatro paneles independientes de noventa y seis orígenes y sesenta y cuatro destinos. Conservamos y reportamos todas las semillas, sin elegir retrospectivamente la más favorable. El orden distrital cambia en uno de esos cuatro paneles. Por tanto, el resultado del panel principal no establece una superioridad universal ni una diferencia estadísticamente demostrada. Esta sensibilidad es un hallazgo relevante: muestra cuánto puede influir el universo de recorridos evaluado. También comparamos el efecto de rankings obtenidos con distintas muestras de intermediación. Una correlación alta entre puntuaciones no basta para asegurar que todos los cortes seleccionados tengan las mismas consecuencias espaciales.''',
'''Otro control importante es el borde territorial. Una ruta puede salir de un distrito y volver a entrar; recortar estrictamente el grafo puede eliminar esa alternativa. Comparamos los mismos pares y los mismos nodos interiores retirados, permitiendo ahora desplazamientos por el margen exterior de un kilómetro. En Surco, ante aproximadamente cinco por ciento de retiros por intermediación, la eficiencia relativa pasa de cero coma cinco dos dos en el núcleo a cero coma seis ocho seis con rutas externas. Esto muestra que parte del impacto depende del recorte. El mapa ilustra además cómo se distribuye la fragmentación. Un margen de un kilómetro no captura necesariamente todos los desvíos metropolitanos y no elimina por completo el problema de borde.''',
'''Para los equipamientos calculamos la distancia dirigida mínima desde orígenes fijos hasta algún nodo asociado a cada clase de servicio. Los orígenes eliminados se mantienen como no servidos. El indicador mide acceso potencial desde nodos; no porcentaje de población atendida ni capacidad operativa de un hospital. Los registros police son heterogéneos: incluyen comisarías, serenazgo y etiquetas que requieren revisión. De manera similar, una instalación cercana a una articulación no deja automáticamente de funcionar cuando se elimina ese nodo en el modelo. Puede tener otras entradas o conexiones que no representamos. Por eso presentamos los resultados de acceso junto a las limitaciones de inventario y asociación espacial, y evitamos convertir proximidad en una conclusión operativa no comprobada.''',
'''La conclusión principal es que la morfología inicial no determina por sí sola la robustez vial. El impacto depende de la estrategia de daño, la dirección de las vías, los recorridos evaluados y el borde espacial. La investigación mejora el parcial al medir esas consecuencias y mostrar explícitamente su sensibilidad. Entregamos grafos congelados, consultas y hashes, código modular, pruebas y un notebook ejecutable, además del artículo y las figuras. La aplicación permite explorar cortes con los mismos cálculos. Los resultados sirven para priorizar verificaciones territoriales, no para recomendar obras sin una evaluación adicional. Como siguientes pasos proponemos entradas verificadas, demanda, capacidades y tiempos de reparación, que permitirían estudiar accesibilidad funcional y recuperación temporal con mayor realismo.'''
]

def frame(title,body):return '\\begin{frame}{'+title+'}\n'+body+'\n\\end{frame}\n'
def image(name,height='0.70'):
    return r'\centering\includegraphics[width=.98\linewidth,height='+height+r'\textheight,keepaspectratio]{'+name+'.pdf}'

tex=r'''\documentclass[aspectratio=169,11pt]{beamer}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[spanish]{babel}
\usepackage{lmodern,booktabs,amsmath,graphicx}
\definecolor{azul}{HTML}{245B85}
\definecolor{naranja}{HTML}{B75832}
\definecolor{verde}{HTML}{52775E}
\setbeamercolor{normal text}{fg=black!85,bg=white}
\setbeamercolor{structure}{fg=azul}
\setbeamercolor{frametitle}{fg=azul,bg=white}
\setbeamercolor{alerted text}{fg=naranja}
\setbeamertemplate{navigation symbols}{}
\setbeamertemplate{footline}{\hspace{4mm}\scriptsize Complex Networks -- Surco y La Molina\hfill\insertframenumber/\inserttotalframenumber\hspace{4mm}\vspace{3mm}}
\setbeamertemplate{itemize items}[circle]
\setbeamerfont{frametitle}{size=\Large,series=\bfseries}
\graphicspath{{../results/figures/}}
\begin{document}
'''
frames=[]
frames.append(frame('Robustez vial ante cortes',r'''\vspace{3mm}
{\Large Santiago de Surco y La Molina}\par\vspace{4mm}
\textbf{Pregunta:} ¿cómo cambian la conectividad, los recorridos y el acceso a equipamientos?\par\vspace{4mm}
Joaquin Alonso Basas Requena\par Juan José Rodríguez Velásquez\par Cesar Joaquin Alvarado Osorio\par\vspace{3mm}
{\small UPC · Complex Networks · 2026-2 · 29 de noviembre de 2026}'''))
frames.append(frame('Continuidad comprobada del TP al TF',r'''\begin{center}\begin{tabular}{lrr}\toprule
Red conjunta & TP & TF\\\midrule
Nodos & 6\,599 & 6\,696\\Aristas dirigidas & 15\,375 & 15\,500\\\bottomrule
\end{tabular}\end{center}
\begin{itemize}\item Tres GraphML originales recuperados y verificados.
\item 6\,571 identificadores de nodo compartidos.
\item TF: fuente común, buffer de 1 km y todas las componentes.
\end{itemize}
\alert{Otra instantánea y otro recorte no prueban evolución temporal.}\par
{\tiny Fuente: repositorio del equipo, commit 0a1cfb55d61c175b5e62f868e1e7cbb1f82b58de.}'''))
frames.append(frame('Datos, territorio y equipamientos',image('mapa_contexto','.76')+r'\par{\scriptsize OSM · drive · EPSG:32718 · 4 hospital y 26 police. Etiquetas y accesos requieren revisión.}'))
frames.append(frame('Modelo dirigido y un panel fijo de recorridos',r'''\begin{align*}
G_0&=(V_0,E_0,\ell),\qquad\ell(e)>0,\\
\widetilde E_P(q)&=\frac{\sum_{(u,v)\in P}1/d_q(u,v)}{\sum_{(u,v)\in P}1/d_0(u,v)},\quad 1/\infty=0.
\end{align*}
\begin{itemize}\item Intersección y tramo físico son cierres diferentes.
\item Se respeta dirección; entre aristas paralelas se usa la menor longitud disponible.
\item Los pares desconectados permanecen en el denominador.
\end{itemize}'''))
frames.append(frame('Protocolo experimental',r'''\begin{itemize}\item Tres áreas derivadas de una fuente común.
\item Fallas aleatorias: 30 trayectorias por área.
\item Retiros dirigidos: grado e intermediación iniciales, sin recalcular.
\item Daño entre 0 y 50\%, con más detalle al inicio.
\item 96 trayectorias principales; panel OD de 48 por 32.
\end{itemize}\vspace{2mm}
\alert{Las bandas percentiles describen dispersión entre realizaciones, no un IC de la media.}'''))
frames.append(frame('Morfología y concentración de rutas mínimas',r'''\begin{columns}[T]\begin{column}{.55\textwidth}'''+image('mapa_centralidad','.75')+r'''\end{column}\begin{column}{.44\textwidth}
\small\begin{itemize}\item Intersecciones/km$^2$: Surco 103,78; La Molina 46,03.
\item Extremos: 10,27\% frente a 16,90\%.
\item Intermediación aproxima rutas potenciales, no flujo observado.
\item La estabilidad del top-20 depende de la muestra.
\end{itemize}\end{column}\end{columns}'''))
frames.append(frame('Fragmentación de la conectividad',image('curva_scc_fraction','.69')+r'''\par\small
$S_s(q)=|C_{\max}^{SCC}(G_q)|/N_0$. Conservar un componente grande no garantiza recorridos cortos.'''))
frames.append(frame('La eficiencia contradice la inferencia inicial',image('curva_efficiency_ratio','.64')+r'''\par\small
Intermediación: $R_E=0,179$ en Surco y $R_E=0,254$ en La Molina.\par
\alert{La menor densidad no demuestra menor robustez.}'''))
panels=pd.read_csv(ROOT/'results'/'od_panel_sensitivity.csv')
pivot=panels[panels.strategy=='betweenness'].pivot(index='seed',columns='area',values='R_efficiency_ratio')
rows='\n'.join(f'{seed} & {r.surco:.3f} & {r.molina:.3f} '+r'\\' for seed,r in pivot.iterrows())
frames.append(frame('Sensibilidad del orden entre distritos',r'''\begin{center}\begin{tabular}{lrr}\toprule
Semilla OD & $R_E$ Surco & $R_E$ La Molina\\\midrule
'''+rows+r'''\bottomrule\end{tabular}\end{center}
\begin{itemize}\item Cuatro paneles ampliados independientes, de 96 por 64.
\item El orden se invierte en uno de cuatro paneles.
\item Se reportan todas las semillas: no hay un ganador universal.
\end{itemize}'''))
frames.append(frame('El borde territorial cambia las alternativas',r'''\begin{columns}[T]\begin{column}{.55\textwidth}'''+image('mapa_impacto','.74')+r'''\end{column}\begin{column}{.44\textwidth}
\small Surco, aproximadamente 5\% de retiro por intermediación:\vspace{3mm}
\begin{itemize}\item Núcleo: eficiencia relativa 0,522.
\item Rutas por buffer: 0,686.
\item Mismos pares y mismos nodos interiores retirados.
\end{itemize}\alert{Un margen de 1 km no incluye todos los desvíos metropolitanos.}
\end{column}\end{columns}'''))
frames.append(frame('Acceso potencial a equipamientos',image('acceso_equipamientos','.65')+r'''\par\small
Se cuentan orígenes fijos con algún destino alcanzable.\par
\alert{No es población cubierta, entrada verificada ni capacidad operativa del servicio.}'''))
frames.append(frame('Conclusiones y alcance',r'''\begin{itemize}\item La robustez depende de estrategia, muestra, indicador y borde.
\item Las simulaciones mejoran el diagnóstico del TP sin forzar su hipótesis.
\item Datos congelados, hashes, código, pruebas y notebook permiten revisar la evidencia.
\item Las recomendaciones requieren verificación territorial.
\end{itemize}\vspace{2mm}
\small Futuro: entradas verificadas, demanda, capacidades y tiempos de recuperación.\par\vspace{2mm}
\tiny Referencias: Boeing y Ha (2024); Kozhabek y Chai (2025); Shang et al. (2022, IEEE); Rossetti y Cazabet (2018, ACM); Belogi y Mera (2022, SciELO). Bibliografía completa en el artículo.'''))
tex+='\n'.join(frames)+r'\end{document}'
(DIR/'slides.tex').write_text(tex,encoding='utf-8')
(DIR/'narration.json').write_text(json.dumps({'recording_mode':'team_own_voice','target_seconds':600,
    'slides':[{'number':i+1,'start_seconds':i*50,'end_seconds':(i+1)*50,'text':text} for i,text in enumerate(NARRATION)]},ensure_ascii=False,indent=2),encoding='utf-8')
guion='GUION COMPLETO · DIEZ MINUTOS\nGuion para grabación con la voz del equipo: doce bloques aproximados de cincuenta segundos.\n\n'
for i,text in enumerate(NARRATION):
    start=i*50;end=(i+1)*50
    guion+=f'DIAPOSITIVA {i+1} · {start//60}:{start%60:02}–{end//60}:{end%60:02}\n{text}\n\n'
(DIR/'Guion_Completo_10min.txt').write_text(guion,encoding='utf-8')
print('Diapositivas:',len(frames),'palabras narradas:',sum(len(t.split()) for t in NARRATION),flush=True)
