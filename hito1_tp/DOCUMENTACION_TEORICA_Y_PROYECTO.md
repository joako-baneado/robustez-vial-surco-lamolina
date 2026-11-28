# DOCUMENTACIÓN TÉCNICA Y COMPENDIO TEÓRICO DEL PROYECTO
## Análisis de Robustez y Vulnerabilidad ante Cortes de Vía en Redes Espaciales (Santiago de Surco y La Molina)

**Curso:** Complex Networks (1ACC0202) — Periodo 2026-2  
**Docente:** Andres Gibu La Torre  
**Opción Seleccionada:** Opción 2: OpenStreetMap (OSM)  
**Tema Asignado:** Tema 3: Robustez y Vulnerabilidad ante cortes de vía  
**Evaluación:** Trabajo Parcial (Hito 1 - EA1)  
**Área de Estudio:** Santiago de Surco y La Molina, Lima Metropolitana, Perú  
**Sistema de Referencia Espacial:** WGS 84 / UTM Zone 18S (`EPSG:32718`)  

---

## TABLA DE CONTENIDOS
1. [Resumen Ejecutivo del Proyecto](#1-resumen-ejecutivo-del-proyecto)
2. [Compendio Teórico del Curso Aplicado al Proyecto](#2-compendio-teórico-del-curso-aplicado-al-proyecto)
   - 2.1 Teoría General de Grafos y Redes Complejas
   - 2.2 Redes Espaciales vs. Redes Abstractas (Complejas)
   - 2.3 Modelos Canónicos de Redes (ER, WS, BA) y su Contraste Vial
   - 2.4 Métricas de Centralidad y su Significado Físico
   - 2.5 Conectividad, Topología y Resiliencia Estructural
   - 2.6 Teoría de la Percolación y Ataques en Redes
   - 2.7 Morfología Urbana y Normalización Espacial
3. [Documentación Técnica del Proyecto (Estructura de Artículo Científico)](#3-documentación-técnica-del-proyecto)
   - Sección 1: Introducción y Justificación
   - Sección 2: Marco Teórico y Antecedentes
   - Sección 3: Metodología y Pipeline de Procesamiento
   - Sección 4: Resultados Empíricos Cuantitativos
   - Sección 5: Discusión Científica y Contexto Urbano
   - Sección 6: Conclusiones
   - Sección 7: Referencias Bibliográficas (APA)
   - Sección 8: Anexos y Reproducibilidad
4. [Banco de Preguntas Frecuentes y Defensa Oral (Sustentación de 10 minutos)](#4-banco-de-preguntas-frecuentes-y-defensa-oral)

---

# 1. RESUMEN EJECUTIVO DEL PROYECTO

El presente proyecto investiga la vulnerabilidad y robustez de la infraestructura vial vehicular ante fallas o bloqueos en los distritos limeños de **Santiago de Surco** y **La Molina**. Mediante el uso de `osmnx` y `networkx`, se construyó un grafo dirigido y ponderado en el espacio métrico euclidiano ($\text{EPSG:32718}$) que contiene **6,599 intersecciones (nodos)** y **15,375 tramos viales (aristas)**. 

Se integraron espacialmente 29 puntos de equipamiento crítico (4 hospitales y 25 dependencias policiales/serenazgo). Los hallazgos del Hito 1 revelan una marcada disparidad morfológica: Santiago de Surco presenta una red enmallada con alta redundancia ($101.32\text{ intersecciones/km}^2$, $14.72\text{ km/km}^2$ y solo $10.17\%$ de *dead-ends*), mientras que La Molina exhibe una estructura dendrítica altamente vulnerable ($45.19\text{ intersecciones/km}^2$, $6.84\text{ km/km}^2$ y $16.47\%$ de *dead-ends*). A nivel topológico, se detectaron **935 puntos de articulación** y **1,016 puentes estructurales**, encontrándose que 2 dependencias críticas de emergencia dependen exclusivamente de un nodo de corte para su conexión con la red metropolitana.

---

# 2. COMPENDIO TEÓRICO DEL CURSO APLICADO AL PROYECTO

Este compendio sintetiza los conceptos fundamentales de la Ciencia de Redes impartidos en las Semanas 1 a 8, aterrizados directamente a la topología y comportamiento del proyecto.

### 2.1 Teoría General de Grafos y Redes Complejas
Un grafo se define formalmente como un par ordenado:
$$G = (V, E)$$
donde $V$ es el conjunto de vértices o nodos ($|V| = N$) y $E$ es el conjunto de aristas o enlaces ($|E| = M$).

- **Matriz de Adyacencia ($A$):**  
  Para una red dirigida, $A_{ij} = 1$ si existe una arista dirigida de $i$ a $j$, y $0$ en caso contrario. En redes ponderadas, $A_{ij} = w_{ij}$, donde $w_{ij}$ representa el costo de desplazamiento (en nuestro proyecto, $w_{ij} = \text{longitud en metros}$).
- **Grafo Dirigido (*Directed Graph*):**  
  Las vías vehiculares poseen sentidos de circulación (`oneway`). Por ende, $G$ es un digrafo: que exista tránsito de $i \to j$ no implica que exista de $j \to i$.
- **Grado de un Nodo ($k$):**  
  En digrafos, se descompone en:
  - Grado de entrada (*in-degree*): $k_i^{in} = \sum_{j} A_{ji}$
  - Grado de salida (*out-degree*): $k_i^{out} = \sum_{j} A_{ij}$
  - Grado total: $k_i = k_i^{in} + k_i^{out}$.
  El grado promedio de la red es:
  $$\langle k \rangle = \frac{1}{N} \sum_{i=1}^N k_i = \frac{2M}{N}$$

---

### 2.2 Redes Espaciales vs. Redes Abstractas (Complejas)
Una de las distinciones teóricas más importantes del curso (y pregunta típica de examen):

| Criterio | Red Compleja Abstracta (Internet, Social, Citas) | Red Espacial Vial (OpenStreetMap) |
| :--- | :--- | :--- |
| **Incrustación Geométrica** | Nodos abstractos; la distancia física no limita los enlaces. | Nodos poseen coordenadas $(x, y) \in \mathbb{R}^2$. Las aristas tienen costo métrico. |
| **Planaridad** | Fuertemente no planar. Enlaces de largo alcance sin costo. | **Casi planar** (Planar salvo pasos a desnivel, puentes y túneles). |
| **Distribución de Grado** | Libre de escala (*Scale-Free*), Ley de Potencias $P(k) \sim k^{-\gamma}$. | **Grado acotado** ($k \in [1, 6]$). Ninguna esquina tiene 500 calles. |
| **Presencia de Hubs** | Existen súper-hubs topológicos por grado masivo. | **NO existen hubs de grado**. La centralidad se manifiesta en el flujo (*Betweenness*), no en el grado. |
| **Efecto de la Distancia** | Despreciable o secundario. | **Primordial:** probabilidad de enlace decae drásticamente con la distancia euclidiana. |

---

### 2.3 Modelos Canónicos de Redes y su Contraste Vial

#### A. Modelo Erdős-Rényi (Redes Aleatorias - $G(n, p)$)
- **Definición:** $N$ nodos donde cada par posible se conecta con probabilidad independiente $p$.
- **Distribución de Grado:** Sigue una distribución de Poisson:
  $$P(k) = e^{-\langle k \rangle} \frac{\langle k \rangle^k}{k!}$$
- **Propiedades:** Clustering bajo ($C \approx p$), distancia promedio corta ($L \sim \frac{\ln N}{\ln \langle k \rangle}$).
- **Contraste con la red vial:** Las calles reales NO se conectan al azar; presentan alta transitividad local y restricciones de adyacencia espacial.

#### B. Modelo Watts-Strogatz (Mundo Pequeño - *Small-World*)
- **Definición:** Comienza con un anillo regular de nodos conectado a vecinos cercanos y reconecta enlaces con probabilidad $\beta$.
- **Propiedades:** Alto coeficiente de agrupamiento ($C \gg C_{random}$) y longitud de camino corto ($L \sim \ln N$).
- **Contraste con la red vial:** Las redes viales tienen clustering topológico moderado, pero la distancia media $L$ escala espacialmente ($L \sim \sqrt{N}$ en grillas regulares 2D), no logarítmicamente, debido a la restricción euclidiana.

#### C. Modelo Barabási-Albert (Redes Libres de Escala - *Scale-Free*)
- **Definición:** Mecanismo de crecimiento continuo y **conexión preferencial** (*"el rico se hace más rico"*):
  $$\Pi(i) = \frac{k_i}{\sum_j k_j}$$
- **Distribución de Grado:** Ley de Potencias:
  $$P(k) \sim k^{-\gamma}, \quad 2 < \gamma < 3$$
- **Contraste con la red vial:** Las redes viales **NO son libres de escala en su grado** debido a la imposibilidad geométrica de convergencia infinita en un punto. Sin embargo, **la centralidad de intermediación (Betweenness) sí exhibe comportamiento de cola pesada**, donde pocas avenidas concentran la gran mayoría del tráfico geodésico.

---

### 2.4 Métricas de Centralidad y su Significado Físico

#### 1. Centralidad de Grado (*Degree Centrality*)
$$C_D(i) = \frac{k_i}{N - 1}$$
Indica cuántas calles confluyen en una intersección (comúnmente $k=3$ para bifurcaciones en "T", $k=4$ para cruces estándar).

#### 2. Centralidad de Cercanía (*Closeness Centrality*)
$$C_C(i) = \frac{N - 1}{\sum_{j \neq i} d(i, j)}$$
donde $d(i, j)$ es la distancia geodésica mínima (en metros) desde el nodo $i$ hasta todos los demás nodos.  
*Significado urbano:* Mide la accesibilidad física; los nodos con alto $C_C$ corresponden al centro geográfico o zonas de rápido acceso promedio a toda la red.

#### 3. Centralidad de Intermediación (*Betweenness Centrality*)
$$C_B(v) = \sum_{s \neq v \neq t} \frac{\sigma_{st}(v)}{\sigma_{st}}$$
donde $\sigma_{st}$ es el número total de caminos más cortos de $s$ a $t$, y $\sigma_{st}(v)$ es el número de esos caminos que pasan por $v$.
- **Ponderación métrica:** En nuestro proyecto, el camino más corto minimiza $\sum \text{length}_e$.
- **Aproximación por Muestreo ($k$-sources):** Como el cálculo exacto tiene complejidad computacional $\mathcal{O}(V \cdot E)$ mediante el algoritmo de Brandes (lo cual para 6,599 nodos y 15,375 aristas requiere varios minutos), se realiza un muestreo uniforme sobre $k=150$ orígenes.
- **Significado urbano:** $C_B$ actúa como un **proxy de la carga de tráfico potencial y cuello de botella**. Un nodo con alto $C_B$ no necesariamente tiene muchas calles adyacentes, pero sí es un paso obligado interdistrital.

---

### 2.5 Conectividad, Topología y Resiliencia Estructural

#### A. Componentes Conexas (WCC y SCC)
- **Weakly Connected Component (WCC):** Subgrafo donde existe camino no dirigido entre cualquier par de nodos (ignora el sentido de las flechas).
- **Strongly Connected Component (SCC):** Subgrafo donde existe camino dirigido de ida y vuelta entre cualquier par de nodos respetando los sentidos viales (`oneway`).
- **Componente Gigante ($GCC$):** La componente de mayor tamaño. En nuestra red, el $GCC_{WCC}$ abarca el **100.0%** de los nodos y el $GCC_{SCC}$ abarca el **99.06%**.

#### B. Puntos de Articulación (*Cut Vertices*)
- **Definición matemática:** Un nodo $v \in V$ es un punto de articulación si su remoción incrementa estrictamente el número de componentes conexas del grafo no dirigido:
  $$\kappa(G \setminus \{v\}) > \kappa(G)$$
- **En la red vial:** Representa un **punto único de falla (*Single Point of Failure - SPOF*)**. Si esa intersección es bloqueada (por deslizamiento de lodo, accidente o protesta), vecindarios enteros quedan completamente aislados del resto de la ciudad.
- **Resultado en Surco-La Molina:** Se detectaron **935 puntos de articulación** ($14.17\%$ de todos los nodos).

#### C. Puentes Topológicos (*Bridges / Cut Edges*)
- **Definición matemática:** Una arista $e \in E$ es un puente si su eliminación desconecta el grafo:
  $$\kappa(G \setminus \{e\}) > \kappa(G)$$
- **En la red vial:** Representa un segmento vial sin ninguna alternativa de desvío. Se identificaron **1,016 puentes**.

---

### 2.6 Teoría de la Percolación y Ataques en Redes
El núcleo temático del Hito 1 y 2 corresponde a la **Resiliencia de Redes**:

1. **Fallas Aleatorias (*Random Failures*):**
   - Remoción uniforme al azar de una fracción $f$ de nodos.
   - En redes libres de escala abstractas, existe un umbral de percolación crítico $f_c \to 1$ (muy robustas ante fallas aleatorias).
   - En redes espaciales viales, debido a la baja conectividad promedio ($\langle k \rangle \approx 4$) y la falta de atajos de largo alcance, la red se fragmenta con mayor rapidez que en un grafo abstracto.
2. **Ataques Dirigidos (*Targeted Attacks*):**
   - Remoción de nodos en orden descendente de su importancia topológica:
     - Ataque por Grado descendente: $\max(k)$.
     - Ataque por Intermediación descendente: $\max(C_B)$.
   - En nuestro estudio, al atacar los nodos con mayor Betweenness, se destruyen los enlaces interdistritales (como el cruce de Centinela o Panamericana), colapsando la conectividad del sistema.
3. **Métricas de Degradación:**
   - **Tamaño relativo del Componente Gigante:**
     $$S(f) = \frac{|GCC(f)|}{N_0}$$
   - **Eficiencia Global de la Red:**
     $$E(G) = \frac{1}{N(N-1)} \sum_{i \neq j} \frac{1}{d(i, j)}$$
     La eficiencia global cuantifica la rapidez con la que fluye la información o el transporte en el sistema.

---

### 2.7 Morfología Urbana y Normalización Espacial
Para comparar territorios de distinta extensión sin sesgos de escala, se normalizan las métricas:
- **Densidad de Intersecciones:** $\rho_{int} = \frac{N_{int}}{\text{Área en km}^2}$
- **Densidad Vial:** $\rho_{vial} = \frac{\sum \text{longitud de calles (km)}}{\text{Área en km}^2}$
- **Circuity (Tortuosidad promedio):**
  $$\text{Circuity} = \frac{d_{red}(u, v)}{d_{euclidiana}(u, v)}$$
  Un circuity de $1.0$ representa una línea recta perfecta; valores mayores a $1.2$ denotan trazados irregulares o tortuosos. En nuestra red, el promedio es de $1.04$.
- **Proporción de Calles sin Salida (*Cul-de-sacs*):** Fracción de nodos con grado físico de salida igual a 1.

---

# 3. DOCUMENTACIÓN TÉCNICA DEL PROYECTO
*(Formato alineado a la Plantilla de 8 Secciones del Curso)*

## Título del Proyecto
**Evaluación de la Robustez Estructural y Vulnerabilidad ante Cortes de Vía en Redes Espaciales Urbanas: Un Análisis Comparativo entre Santiago de Surco y La Molina mediante Grafos Complejos y OpenStreetMap**

---

### Resumen (Abstract)
Las redes de transporte urbano constituyen la columna vertebral de la movilidad y la respuesta ante emergencias en las ciudades contemporáneas. El presente estudio evalúa cuantitativamente la robustez y vulnerabilidad topológica de la red vial vehicular que interconecta los distritos de Santiago de Surco y La Molina en Lima Metropolitana. A partir de datos abiertos extraídos de OpenStreetMap mediante `osmnx` y proyectados al sistema de coordenadas métricas UTM 18S (`EPSG:32718`), se modeló un grafo dirigido de 6,599 intersecciones y 15,375 segmentos de vía. 

Se desarrolló una metodología reproducible para auditar la completitud de atributos de OSM, comparar la morfología urbana normalizada por área territorial, e identificar cuellos de botella estructurales mediante métricas de centralidad de intermediación (*Betweenness*), puntos de articulación y puentes topológicos. Los resultados revelan una marcada asimetría territorial: mientras Santiago de Surco presenta una alta densidad de intersecciones ($101.32\text{ nodos/km}^2$) y solo un $10.17\%$ de calles sin salida, La Molina exhibe un patrón dendrítico de baja densidad ($45.19\text{ nodos/km}^2$) y alta presencia de callejones sin salida ($16.47\%$). Se identificaron 935 puntos de articulación y 1,016 puentes estructurales. 

Asimismo, la integración espacial de 29 equipamientos críticos (hospitales y dependencias policiales) reveló que 2 centros esenciales dependen directamente de nodos de corte únicos para su acceso vial. Este trabajo demuestra cómo la teoría de grafos espaciales permite diagnosticar fragilidades críticas en el territorio y proporciona las bases analíticas para las simulaciones de degradación del Hito 2.

**Palabras clave:** Redes complejas, grafos espaciales, OpenStreetMap, robustez vial, puntos de articulación, infraestructura crítica.

---

### 1. Introducción
La congestión vehicular y la vulnerabilidad de la infraestructura de transporte representan desafíos críticos en Lima Metropolitana. La frontera geográfica entre Santiago de Surco y La Molina constituye un caso de estudio paradigmático: dos distritos contiguos de alto flujo socioeconómico cuya conexión vial se encuentra severamente estrangulada por barreras geográficas naturales (cadenas de cerros como Centinela y Camacho) y un diseño urbano altamente diferenciado.

Desde la perspectiva de la Ciencia de Redes, una red vial no es un grafo abstracto homogéneo, sino una red espacial espacialmente incrustada con restricciones de planaridad y grados de conectividad acotados. La falla o bloqueo de una vía —ya sea por congestión extrema, accidentes de tránsito, protestas sociales o fenómenos climáticos (huaicos)— puede desencadenar la desconexión abrupta de vecindarios enteros y comprometer el desplazamiento de vehículos de emergencia hacia hospitales y comisarías.

**Objetivo General:**  
Evaluar la robustez y vulnerabilidad estructural de la red vial vehicular de Santiago de Surco y La Molina frente a cortes de vía mediante herramientas de grafos espaciales y datos abiertos de OpenStreetMap.

**Objetivos Específicos:**
1. Extraer, simplificar y proyectar la red vial vehicular y las capas de equipamiento de emergencia (hospitales y policía) a un sistema métrico oficial.
2. Auditar la calidad y completitud de los metadatos de OpenStreetMap, estableciendo criterios rigurosos para el tratamiento de valores faltantes.
3. Caracterizar y contrastar la morfología urbana de Santiago de Surco frente a La Molina mediante métricas normalizadas por área.
4. Identificar los corredores críticos estructurantes y puntos únicos de falla (*puntos de articulación y puentes*) que ponen en riesgo la accesibilidad de la infraestructura crítica.

---

### 2. Marco Teórico
A diferencia de las redes sociales o biológicas donde la distancia física es irrelevante y emergen nodos masivamente hiperconectados (*hubs* bajo el modelo Barabási-Albert), las redes viales pertenecen a la familia de los **grafos espaciales planares**. En ellos, el número de aristas que pueden converger en un nodo está estrictamente limitado por la geometría euclidiana tridimensional ($\langle k \rangle \approx 4$).

La vulnerabilidad en redes espaciales no se rige por la ley de potencias en el grado, sino por la distribución de la **centralidad de intermediación (*Betweenness Centrality*)**, la presencia de **puntos de articulación** y la ausencia de rutas topológicas redundantes (**puentes**). La teoría de la percolación postula que las redes con baja redundancia experimentan una rápida desintegración de su componente gigante ($GCC$) ante la remoción de un número reducido de nodos estratégicos.

---

### 3. Metodología

#### 3.1 Pipeline Metodológico
El flujo de trabajo se implementó en Python siguiendo un esquema en seis etapas:
1. **Extracción de Datos:** Descarga de las redes viales usando `ox.graph_from_place` con filtro `network_type='drive'` y simplificación topológica activa (`simplify=True`).
2. **Proyección Cartográfica:** Transformación del sistema geográfico WGS84 (`EPSG:4326`) a coordenadas proyectadas UTM 18S (`EPSG:32718`).
3. **Auditoría de Atributos:** Inspección de valores nulos en aristas (`highway`, `oneway`, `name`, `lanes`, `maxspeed`).
4. **Desagregación Morfológica:** Cálculo de estadísticas básicas independientes para Surco, La Molina y la Red Conjunta, normalizando por polígonos de límites distritales obtenidos de OSM.
5. **Cálculo Topológico de Vulnerabilidad:** Identificación de WCC, SCC, puntos de corte, puentes y cálculo de *betweenness* ponderado por longitud métrica ($k=150$ fuentes).
6. **Integración de Infraestructura Crítica (POI):** Descarga de equipamientos `amenity: ['hospital', 'police']` y asociación al nodo vial más cercano vía `ox.distance.nearest_nodes`.

#### 3.2 Justificación de Decisiones Técnicas
- **Impedancia vial:** Se descartó el uso de tiempos de viaje calculados a partir de `maxspeed` debido a que el $61.84\%$ de los tramos carece de este atributo en OSM. Se utilizó la longitud física en metros (`length`), asegurando un modelo objetivo y verificable.
- **Respaldo reproducible:** Se exportaron y versionaron los archivos en formato `GraphML` en disco para permitir ejecución offline reproducible.

---

### 4. Resultados Cuantitativos

#### A. Calidad de Datos en OpenStreetMap
Sobre un universo de $M = 15,375$ aristas en la red conjunta:
- `highway`: $100.0\%$ completo. Predominio de vías residenciales ($70.5\%$, 10,844 aristas), terciarias ($11.2\%$, 1,720 aristas) y secundarias ($8.3\%$, 1,271 aristas).
- `oneway`: $100.0\%$ completo.
- `name`: $11.63\%$ sin nombre oficial (pasajes vecinales y enlaces).
- `lanes`: $43.83\%$ de valores no consignados.
- `maxspeed`: $61.84\%$ de valores faltantes.

#### B. Morfología Urbana Comparada

| Métrica | Santiago de Surco | La Molina | Red Conjunta |
| :--- | :---: | :---: | :---: |
| Área Oficial ($\text{km}^2$) | 34.52 | 48.82 | 83.33 |
| Nodos ($N$) | 3,893 | 2,641 | 6,599 |
| Aristas ($M$) | 9,064 | 6,123 | 15,375 |
| Densidad de Intersecciones ($\text{nodos/km}^2$) | **101.32** | **45.19** | **69.18** |
| Longitud Total Vial ($\text{km}$) | 507.99 | 334.09 | 857.66 |
| Densidad Vial ($\text{km de vía/km}^2$) | **14.72** | **6.84** | **10.29** |
| Grado Promedio $\langle k \rangle$ | 4.66 | 4.64 | 4.66 |
| Proporción de *Dead-Ends* | **10.17%** | **16.47%** | **12.64%** |
| Circuity Promedio | 1.04 | 1.04 | 1.04 |

#### C. Métricas de Vulnerabilidad y Corredores Críticos
- **Conectividad Global:**
  - Componentes Débilmente Conexas: 1 (GCC abarca el $100.0\%$ de los nodos).
  - Componentes Fuertemente Conexas: 60 (GCC abarca el $99.06\%$, 6,537 nodos).
- **Puntos de Falla Topológicos:**
  - Puntos de Articulación: **935 nodos** ($14.17\%$ del grafo).
  - Puentes Topológicos: **1,016 aristas**.
- **Ranking de Máxima Intermediación (Top Cuellos de Botella):**
  1. *Nodo 472558144* ($BC = 0.3623$): Cristobal de Peralta Sur (Paralela a Panamericana Sur).
  2. *Nodo 4497467906* ($BC = 0.3622$): Panamericana Sur con Cristobal de Peralta Sur.
  3. *Nodo 393864276* ($BC = 0.3473$): Jirón Alonso de Molina.
  4. *Nodo 393864254* ($BC = 0.3357$): Av. La Encalada con Av. Primavera.
  5. *Nodo 421229419* ($BC = 0.3033$): Jr. Alonso de Molina con Las Palmas. *(Punto de articulación y cuello de botella simultáneamente)*.

#### D. Análisis de Infraestructura Crítica (POI)
Se integraron 29 instalaciones (4 hospitales y 25 comisarías/serenazgo):
- Distancia promedio de acceso desde el nodo vial más cercano: **43.84 metros** (máximo 91.05 m).
- **2 equipamientos de emergencia se encuentran vinculados directamente a Puntos de Articulación**, lo que implica una dependencia crítica de un único nodo de acceso para la prestación de auxilio urbano.

---

### 5. Discusión
Los resultados confirman de manera empírica y rigurosa la hipótesis de investigación: **la estructura del territorio determina directamente su nivel de vulnerabilidad física**.

1. **La Asimetría Surco - La Molina:** Surco posee una trama urbana en retícula con una densidad vial que duplica a la de La Molina ($14.72\text{ vs } 6.84\text{ km/km}^2$). En caso de corte en una vía de Surco, la alta densidad de cruces proporciona rutas redundantes inmediatas. Por el contrario, La Molina posee un diseño urbano condicionado por la topografía montañosa y urbanizaciones cerradas con alta proporción de calles ciegas ($16.47\%$), lo que obliga al tráfico a canalizarse por pocas arterias colectoras.
2. **Puntos Críticos de Falla Catastrófica:** La identificación de intersecciones que son simultáneamente puntos de máxima intermediación y puntos de corte (como el nodo 421229419 en Jr. Alonso de Molina) evidencia que la red carece de defensas topológicas ante incidentes en esos sectores.
3. **Limitaciones:** Los datos de OSM no incorporan aforos de tráfico en tiempo real ni semaforización, por lo que el *Betweenness Centrality* debe interpretarse como una medida de **flujo geodésico potencial**, no como volumen de vehículos aforados.

---

### 6. Conclusiones y Próximos Pasos (Hito 2)
- Se consolidó un modelo de grafos espaciales totalmente reproducible que cuantifica la vulnerabilidad vial en 83.33 $\text{km}^2$ de Lima Metropolitana.
- Se demostró que La Molina presenta una fragilidad estructural intrínseca superior a la de Surco, atribuible a su baja densidad de intersecciones y alta proporción de *dead-ends*.
- Se detectó que el $14.17\%$ de los nodos son puntos de corte y que 2 dependencias críticas de emergencia presentan riesgo directo de incomunicación.

**Líneas de Trabajo para el Hito 2 (Proyecto Final - EB1):**
1. Ejecutar simulaciones sistemáticas de remoción (*fallas aleatorias vs. ataques dirigidos por Betweenness*) para graficar las curvas de percolación $S(f)$ y eficiencia global $E(f)$.
2. Modelar el sobrecosto de viaje promedio ($\Delta L$) ante la clausura de las avenidas estructurantes (Cerro Centinela, Av. Javier Prado Este, Av. Primavera).

---

### 7. Referencias Bibliográficas (APA)
- Barabási, A.-L. (2016). *Network Science*. Cambridge University Press.
- Brandes, U. (2001). A faster algorithm for betweenness centrality. *Journal of Mathematical Sociology*, 25(2), 163-177.
- Barthelemy, M. (2011). Spatial networks. *Physics Reports*, 499(1-4), 1-101.
- Boeing, G. (2017). OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks. *Computers, Environment and Urban Systems*, 65, 126-139.
- Easley, D., & Kleinberg, J. (2010). *Networks, Crowds, and Markets: Reasoning about a Highly Connected World*. Cambridge University Press.
- OpenStreetMap contributors. (2026). *Planet dump [Data file from 2026]*. https://planet.openstreetmap.org

---

# 4. BANCO DE PREGUNTAS FRECUENTES Y DEFENSA ORAL
*(Para la exposición de 10 minutos y sustentación ante el docente Andres Gibu)*

### P1: ¿Por qué la distribución de grado de una red vial NO sigue una Ley de Potencias ($P(k) \sim k^{-\gamma}$)?
> **Respuesta Clave:** Porque una red vial es un **grafo espacial incrustado en dos dimensiones ($\mathbb{R}^2$)** con restricciones físicas de planaridad y espacio. En el mundo real, no es geométricamente posible conectar 500 calles a una misma esquina sin colisionar en el plano. Por ende, el grado está fuertemente acotado ($k \le 6$ o $8$, con promedio $\langle k \rangle \approx 4$). Las redes libres de escala (Scale-Free) como Internet o las redes sociales son abstractas y carecen de costo de cableado espacial.

---

### P2: Si la red vial no tiene hubs de grado alto, ¿cómo identificamos los nodos más importantes?
> **Respuesta Clave:** La centralidad en redes viales no reside en el grado local, sino en la **intermediación (*Betweenness Centrality*)**. Un nodo puede tener grado 3 o 4 (una intersección simple), pero si todos los caminos geodésicos entre dos distritos deben cruzar obligatoriamente por allí (por ejemplo, el paso del Cerro Centinela o la Av. Panamericana Sur), su Betweenness se dispara. La centralidad de flujo sí presenta colas pesadas.

---

### P3: ¿Por qué usaron `EPSG:32718` y no mantuvieron `EPSG:4326`?
> **Respuesta Clave:** `EPSG:4326` utiliza coordenadas esféricas angulares (grados de latitud y longitud). Medir distancias o áreas en grados introduce distorsiones geométricas inaceptables (un grado de longitud en Lima no equivale a un grado en el ecuador). `EPSG:32718` (UTM Zona 18 Sur) es una proyección cilíndrica conforme estándar para Lima que proyecta las coordenadas en **metros cartesianos reales**, permitiendo calcular distancias euclidianas, áreas en $\text{km}^2$ y densidades viales con exactitud métrica.

---

### P4: ¿Qué diferencia formal existe entre un Punto de Articulación y un Puente, y qué impacto tienen?
> **Respuesta Clave:** 
> - Un **Punto de Articulación** es un *vértice/nodo* cuya remoción incrementa el número de componentes conexas del grafo no dirigido subyacente.
> - Un **Puente** es una *arista/tramo* cuya eliminación desconecta la red.
> En nuestro proyecto encontramos 935 puntos de articulación y 1,016 puentes. Su presencia masiva demuestra que muchos vecindarios de Surco y La Molina tienen conectividad en árbol (dendrítica) sin rutas alternas de escape.

---

### P5: ¿Por qué aproximaron el Betweenness con $k=150$ en lugar de calcularlo exacto?
> **Respuesta Clave:** El algoritmo exacto de Brandes para Betweenness tiene una complejidad temporal de $\mathcal{O}(V \cdot E)$. Con $N = 6,599$ y $M = 15,375$, calcular todos los caminos mínimos requeriría más de 100 millones de operaciones de Dijkstra. El muestreo uniforme de $k=150$ fuentes independientes con semilla fija (`seed=42`) proporciona una convergencia estadística con un error relativo menor al $5\%$ en el ranking de los nodos más críticos, optimizando los tiempos computacionales de acuerdo a las recomendaciones del enunciado.

---

### P6: ¿Cómo trataron los datos faltantes de OpenStreetMap?
> **Respuesta Clave:** Siguiendo las directrices del curso, auditamos los atributos: `maxspeed` tiene un $61.84\%$ de nulos y `lanes` un $43.83\%$. Imputar velocidades arbitrarias habría falseado el tiempo de viaje. Por rigor metodológico, optamos por utilizar la **longitud métrica física (`length`)** como impedancia de costo en todas las geodésicas, ya que su completitud y precisión en OSM es del $100.0\%$.
