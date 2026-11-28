# Documentación Técnica y Base para el Artículo Científico (TF / Hito 2 – EB1)

**Título sugerido:** *Vulnerabilidad estructural de la red vial de Santiago de Surco y La Molina ante fallas aleatorias y cortes dirigidos*  
**Autores:** Joaquin Alonso Basas Requena · Juan José Rodríguez Velásquez · Cesar Joaquin Alvarado Osorio  
**Institución:** Escuela de Ciencias de la Computación — Universidad Peruana de Ciencias Aplicadas (UPC)  
**Curso y Periodo:** Complex Networks (`1ACC0202`) — 2026-2  
**Tema Asignado:** Opción 2 (OpenStreetMap) — Tema 3: *Robustez y vulnerabilidad ante cortes de vía*  

---

## 0. Trazabilidad y Redescarga respecto del Trabajo Parcial (Hito 1 – EA1)

* **Instantánea del Trabajo Parcial (TP):** Realizada el `2026-10-01 16:43:57` mediante descargas separadas por distrito (`ox.graph_from_place(..., simplify=True)`), archivada íntegramente en `hito1_tp/` (`6,599` nodos / `15,375` aristas en la red conjunta, `3,893` / `9,064` en Surco, `2,641` / `6,123` en La Molina y `29` POIs).
* **Por qué se realizó una nueva descarga para el TF (`2026-11-28T14:57:53-05:00`):**
  1. Para evaluar **sensibilidad de borde** sin sesgos por recorte distrital, se descargó un dominio único ampliado con un **buffer métrico de 1,000 m** (`EPSG:32718`) y `retain_all=True`.
  2. Para cumplir la restricción metodológica del enunciado de cuantificar el efecto de `simplify=True`, se descargó primero con `simplify=False` (**`51,421` nodos y `91,858` aristas**) y luego se aplicó `ox.simplify_graph` (**`13,339` nodos y `31,550` aristas**, eliminando **`38,082` vértices intermedios de geometría, `-74.06%`**).
  3. Los grafos `conjunta`, `surco` y `molina` del TF son subgrafos inducidos desde esa misma instantánea común (`context.graphml`), garantizando consistencia topológica exacta y comparabilidad estricta de atributos y coordenadas. Por ello, los conteos del TF no deben igualarse ni interpretarse como una serie temporal respecto al TP.

| Instantánea | Conjunta ($N$ / $M$) | Santiago de Surco ($N$ / $M$) | La Molina ($N$ / $M$) | POIs (Hosp. / Seg.) |
| :--- | :---: | :---: | :---: | :---: |
| **TP (`2026-10-01`)** | 6,599 / 15,375 | 3,893 / 9,064 | 2,641 / 6,123 | 29 (4 / 25) |
| **TF (`2026-11-28`)** | 6,696 / 15,500 | 3,992 / 9,254 | 2,704 / 6,209 | 30 (4 / 26) |

---

## 1. Introducción

* **Contexto urbano y motivación:** Una red vial urbana puede mantenerse topológicamente conectada a gran escala y, al mismo tiempo, degradar severamente las distancias de recorrido o aislar servicios críticos cuando fallan determinados corredores. Santiago de Surco y La Molina presentan una frontera separada por barreras orográficas (cerros Centinela y Camacho) y morfologías contrastantes.
* **Conexión con la teoría del curso:** Se contrastan propiedades de grafos espaciales casi planares frente a modelos abstractos (*Erdős–Rényi*, *Watts–Strogatz*, *Barabási–Albert*), analizando grado acotado, agrupamiento, intermediación de cola pesada, puntos de articulación, puentes y percolación bajo fallas aleatorias frente a ataques dirigidos.
* **Pregunta e hipótesis contrastable:**
  * *Pregunta:* ¿Cómo difiere la robustez vial de Surco y La Molina ante fallas aleatorias y retiros dirigidos, y cómo cambia la conectividad y el acceso modelado a equipamientos?
  * *Objetivo general:* Caracterizar dicha respuesta bajo un multigrafo vehicular dirigido ponderado por longitud física en metros.
  * *Hipótesis inicial (heredada del diagnóstico morfológico del TP):* La Molina presentaría menor robustez estructural debido a su menor densidad vial y mayor proporción de calles sin salida. *(Nota: el experimento contrasta esta hipótesis sin reescribirla retrospectivamente).*

---

## 2. Marco Teórico

* **Grafo espacial dirigido:** $G_0 = (V_0, E_0, \ell)$, con $N_0 = |V_0|$ intersecciones/extremos tras simplificar y $\ell: E_0 \to \mathbb{R}_{>0}$ la longitud métrica en `EPSG:32718`. Para caminos mínimos se preserva la arista dirigida paralela de menor longitud sin sumar alternativas.
* **Centralidades y puntos críticos:**
  * *Betweenness* ponderada por longitud $C_B(v)$ (estimada con $k=300$ orígenes, `seed=42`): identifica concentración de rutas mínimas potenciales, no volumen vehicular observado.
  * *Cercanía (closeness)* entrante/saliente sobre la mayor SCC ponderada por longitud, y *PageRank* no ponderado (la longitud actúa como costo, no afinidad).
  * *Articulaciones y puentes:* definidos sobre el grafo físico simple no dirigido auxiliar (`nx.Graph(G_0)`), complementados con simulaciones de impacto directo sobre el multigrafo dirigido.
* **Conectividad, eficiencia y accesibilidad:**
  * Mayor componente fuerte $S_s(q) = |C_{\max}^{\text{SCC}}(G_q)|/N_0$ y débil $S_w(q) = |C_{\max}^{\text{WCC}}(G_q)|/N_0$.
  * Eficiencia sobre un panel OD fijo $P = \{(u,v): u \neq v, d_0(u,v) < \infty\}$: $\widehat{E}_P(q) = \frac{1}{|P|}\sum_{(u,v)\in P}\frac{1}{d_q(u,v)}$ (con $1/\infty = 0$ y denominador $|P|$ constante), $\widetilde{E}_P(q) = \widehat{E}_P(q)/\widehat{E}_P(0)$, proporción de conexiones conservadas $A_P(q)$ y desvíos $\Delta_{uv}(q) = d_q(u,v)/d_0(u,v) - 1$.
  * Índice integrado $R_M = \frac{1}{q_{\max}}\int_0^{q_{\max}} \frac{M(q)}{M(0)}\,dq$ con $q_{\max}=0.50$ por regla del trapecio.
  * Acceso potencial a equipamientos $F_c(q)$ y mediana de distancia mínima finita desde los 48 orígenes hacia `hospital` y `police`.

---

## 3. Metodología

### 3.1 Datos, simplificación y auditoría OSM
* **Fuente y fecha:** OpenStreetMap (`© OpenStreetMap contributors`, ODbL) descargado el `2026-11-28T14:57:53-05:00` (`2026-11-28T19:57:53+00:00`).
* **Parámetros:** `network_type='drive'`, `retain_all=True`, buffer de `1,000 m` en `EPSG:32718`.
* **Completitud de atributos (% faltantes):**

| Atributo | Conjunta (15,500) | Santiago de Surco (9,254) | La Molina (6,209) |
| :--- | :---: | :---: | :---: |
| `name` | 12.07% | 10.02% | 15.17% |
| `maxspeed` | 62.03% | 56.57% | 70.32% |
| `lanes` | 44.15% | 38.88% | 52.13% |
| `highway` | 0.00% | 0.00% | 0.00% |
| `oneway` | 0.00% | 0.00% | 0.00% |
| `length` | 0.00% | 0.00% | 0.00% |

* **Justificación de impedancia:** Debido a que `maxspeed` falta en el `62.03%` de las aristas (y `70.32%` en La Molina), no se imputan velocidades artificiales; se emplea estrictamente la longitud física `length` en metros (`100%` completa, finita y positiva).
* **Capas complementarias:** `30` equipamientos (`4` `hospital` y `26` `police`), asociados mediante `representative_point()` al nodo vial más cercano de `conjunta` en `EPSG:32718` (distancia mediana `42.14 m`, media `43.86 m`, máxima `91.05 m`).

### 3.2 Secuencia de daño, sensibilidad y cierres individuales
* Rejilla de daño: $q \in \{0, 0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50\}$ con $r = \lfloor q N_0 \rfloor$.
* Estrategias comparadas: (a) **30 realizaciones aleatorias** anidadas (semillas independientes `1000..1029`, `2000..2029`, `3000..3029`), (b) **grado físico simple** descendente, (c) **intermediación ponderada inicial** ($k=300$, `seed=42`) estática.
* Pruebas de sensibilidad: (1) muestreo de *betweenness* ($k=150$, semillas `42` y `73` vs. $k=300$, semilla `42`), (2) efecto de borde con `context.graphml` (`buffer_1000m`), (3) panel OD independiente $96\times 64$ (`seed=100`), (4) **4 paneles exploratorios completos** $96\times 64$ (semillas `2026..2029`), y (5) cierres individuales de Top-10 nodos y Top-10 tramos físicos en `conjunta`.

### 3.3 Herramientas y reproducibilidad
* Python `3.12.10` con `osmnx 2.2.0`, `networkx 3.6.1`, `geopandas 1.2.0`, `shapely 2.1.2`, `numpy 2.4.6`, `scipy 1.18.0`, `pandas 3.0.3`, `matplotlib 3.11.0` y `pytest 9.1.1`.
* Todos los artefactos congelados cuentan con verificación SHA-256 en `data/metadata_descarga.json` y pruebas automatizadas en `tests/test_robustez.py`.

---

## 4. Resultados Principales

### 4.1 Morfología comparada, conectividad inicial y métricas locales
*(Tablas `data/resultados/tabla_morfologia.csv` y `data/resultados/tabla_centralidades_locales.csv`; Figura `fig01`, `fig02`, `fig09`).*

| Área | $N$ | $M$ (dir.) | $\text{km}^2$ | Inter./$\text{km}^2$ | Longitud (km) | km/$\text{km}^2$ | $\langle k \rangle$ dir. | Extremos | Circuity | Agrup. | Artic. | Puentes | $S_s(0)$ | Diám. SCC (km) | Dist. media SCC (km) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Surco y La Molina** | 6,696 | 15,500 | 83.33 | 69.95 | 871.70 | 10.46 | 4.63 | 12.95% | 1.043 | 0.0391 | 948 | 1,056 | 97.85% | 22.40 | 7.99 |
| **Santiago de Surco** | 3,992 | 9,254 | 34.52 | 103.78 | 518.44 | 15.02 | 4.64 | 10.27% | 1.036 | 0.0357 | 459 | 501 | 96.74% | 16.62 | 4.58 |
| **La Molina** | 2,704 | 6,209 | 48.82 | 46.03 | 346.39 | 7.10 | 4.59 | 16.90% | 1.050 | 0.0442 | 498 | 568 | 96.71% | 13.03 | 4.85 |

* **Cercanía (`closeness` sobre mayor SCC, en $\text{m}^{-1}$) y PageRank (no ponderado):**
  * **Conjunta:** `closeness_out` media `1.296e-4` (máx. `1.804e-4`), `closeness_in` media `1.288e-4` (máx. `1.844e-4`), `PageRank` media `1.493e-4` (máx. `3.841e-4`).
  * **Santiago de Surco:** `closeness_out` media `2.322e-4`, `closeness_in` media `2.272e-4`, `PageRank` media `2.505e-4` (máx. `5.991e-4`).
  * **La Molina:** `closeness_out` media `2.139e-4`, `closeness_in` media `2.136e-4`, `PageRank` media `3.698e-4` (máx. `9.410e-4`).

### 4.2 Sensibilidad del muestreo de intermediación ($k=150$ vs. $k=300$)
*(Tabla `data/resultados/tabla_sensibilidad_betweenness.csv`).*
* **Conjunta:** `k150_seed42` Spearman $\rho = 0.9704$ (`55.0%` Top-20 común); `k150_seed73` $\rho = 0.9150$ (`70.0%` Top-20 común).
* **Santiago de Surco:** `k150_seed42` $\rho = 0.9802$ (`90.0%`); `k150_seed73` $\rho = 0.9326$ (`85.0%`).
* **La Molina:** `k150_seed42` $\rho = 0.9854$ (`80.0%`); `k150_seed73` $\rho = 0.9610$ (`80.0%`).

### 4.3 Degradación integrada ($q_{\max}=0.50$) y desvíos OD
*(Tablas `data/resultados/tabla_robustez_integrada.csv` y `tabla_desvios_od.csv`; Figuras `fig03`, `fig04`, `fig05`, `fig08`).*

| Área | Estrategia | $R_E$ | P2.5–P97.5 ($R_E$) | $R_{S_s}$ | $R_{S_w}$ |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Surco y La Molina** | Aleatorio | 0.2063 | [0.1695; 0.2463] | 0.1916 | 0.4084 |
| **Surco y La Molina** | Grado | 0.1437 | – | 0.1232 | 0.2293 |
| **Surco y La Molina** | Intermediación | 0.1821 | – | 0.1097 | 0.2320 |
| **Santiago de Surco** | Aleatorio | 0.2468 | [0.2026; 0.2963] | 0.2395 | 0.4466 |
| **Santiago de Surco** | Grado | 0.1340 | – | 0.1698 | 0.2565 |
| **Santiago de Surco** | Intermediación | 0.1791 | – | 0.1514 | 0.2826 |
| **La Molina** | Aleatorio | 0.2404 | [0.2018; 0.2756] | 0.2093 | 0.3779 |
| **La Molina** | Grado | 0.2007 | – | 0.1671 | 0.2464 |
| **La Molina** | Intermediación | 0.2543 | – | 0.1623 | 0.2125 |

* **Desvíos OD ante retiro por intermediación (`q=5%` y `q=10%`):**
  * **Conjunta:** en `4.99%`, desvío mediano `8.90%`, P90 `91.85%`, pares conservados `26.76%`; en `9.99%`, mediana `0.00%`, P90 `29.81%`, pares conservados `6.32%`.
  * **Surco:** en `4.98%`, mediana `8.23%`, P90 `104.05%`, conservados `40.12%`; en `9.99%`, mediana `0.00%`, P90 `41.23%`, conservados `10.28%`.
  * **La Molina:** en `4.99%`, mediana `0.00%`, P90 `11.99%`, conservados `23.21%`; en `9.99%`, mediana `0.00%`, P90 `49.07%`, conservados `13.39%`.

### 4.4 Sensibilidad de borde, panel OD independiente y 4 paneles exploratorios ($96\times 64$)
*(Tablas `tabla_sensibilidad_borde_od.csv`, `tabla_paneles_exploratorios.csv` y `tabla_sensibilidad_ranking.csv`).*
* A `q=5%` con `buffer_1000m`, los desvíos externos recuperan eficiencia y conectividad en todos los casos: Conjunta pasa de $\widetilde{E}_P=0.4573$ (`26.76%` pares) a `0.5756` (`58.72%`); Surco de `0.5215` (`40.12%`) a `0.6860` (`90.73%`); La Molina de `0.5821` (`23.21%`) a `0.6244` (`36.54%`).
* En los **4 paneles exploratorios $96\times 64$ (semillas `2026–2029`)**:
  * **Conjunta:** Intermediación media $R_E = 0.1838$ `[0.1519; 0.2249]`, Grado `0.1635` `[0.1415; 0.2091]`.
  * **Surco:** Intermediación media $R_E = 0.2106$ `[0.1845; 0.2514]`, Grado `0.1641` `[0.1337; 0.2213]`.
  * **La Molina:** Intermediación media $R_E = 0.2367$ `[0.2112; 0.2566]`, Grado `0.1770` `[0.1564; 0.1912]`.
  * *Nota:* En la semilla `2027`, Surco (`0.2514`) supera a La Molina (`0.2112`), invirtiendo el orden distrital en `1 de 4` paneles.

### 4.5 Equipamientos y cierres individuales (nodos y tramos)
*(Tablas `tabla_acceso_pois.csv`, `tabla_cierres_individuales_nodos.csv` y `tabla_cierres_individuales_tramos.csv`; Figura `fig07`).*
* **Continuidad con el TP:** El nodo `421229419` (*Jr. Alonso de Molina / Las Palmas*, `BC=0.283592`, puesto 10) sigue siendo el único punto de articulación dentro del Top-10 de intermediación, aunque su cierre individual afecta principalmente el entorno local ($\widetilde{E}_P=0.9998$, $S_s=97.82\%$). Asimismo, `2` de `30` equipamientos permanecen asignados a puntos de articulación.
* **Cierres individuales más severos (nodos y tramos):** Los nodos `472558144` (*Av. De los Ingenieros / Cristobal de Peralta Sur*) y `4497467906` (*Panamericana Sur / Cristobal de Peralta Sur*), así como el tramo físico `472558144–4497467906` (`64.49 m`) y los segmentos adyacentes de Panamericana Sur (`3788360425–4497467906`, `155.16 m`) y Av. De los Ingenieros (`472558144–13591094244`, `17.30 m`), provocan los mayores colapsos individuales: caídas de $\widetilde{E}_P$ a `0.8404–0.8770`, pérdida de `26–29%` de pares OD y reducción de $S_s$ a `54.35–54.38%`.
* **Acceso a equipamientos (`hospital` y `police`):** En `q=0`, Surco parte con $F_c=1.00$ en ambas clases y La Molina con $F_c=0.9583$; al `5%` de retiros por intermediación, el acceso a hospitales cae a `54.17%` en Surco y `16.67%` en La Molina, mientras seguridad cae a `89.58%` y `72.92%`, respectivamente.

---

## 5. Discusión y Limitaciones (Pautas clave para el artículo)

1. **No copiar conclusiones entre distritos:** En **Santiago de Surco**, $R_E$ bajo intermediación (`0.1791`) es claramente inferior a la media aleatoria (`0.2468`), evidenciando alta sensibilidad a corredores estructurantes bajo costos de distancia. En cambio, en **La Molina**, el retiro estático por intermediación (`0.2543`) conserva ligeramente *más* eficiencia integrada que el promedio aleatorio (`0.2404`) y bastante más que el retiro por grado (`0.2007`); por lo tanto, en La Molina el ranking estático inicial de *betweenness* no maximiza el deterioro acumulado (el retiro por grado es más severo en $R_E$ y $R_{S_w}$).
2. **Contraste de la hipótesis inicial:** La hipótesis heredada del TP (menor robustez de La Molina) **no se sostiene** para $R_E$ bajo intermediación en el panel principal (`0.1791` vs. `0.2543`), pero La Molina sí muestra menor $R_{S_w}$ en todas las estrategias y un colapso mucho más temprano en acceso a hospitales (`16.67%` a `q=5%`). El resultado demuestra que densidad morfológica $\neq$ robustez única ante cualquier estrategia o métrica.
3. **Limitaciones obligatorias a declarar:** Sin datos de aforo ni capacidad vehicular (`maxspeed` ausente en `62.03%`, `lanes` en `44.15%`), sin restricciones de giro ni semáforos, sin tiempos de recuperación ni demanda poblacional, dependencia del borde (`buffer_1000m` altera sustancialmente $A_P$) y dependencia muestral (`1` de `4` paneles invierte el orden).

---

## 6. Guía de Artefactos para Redactar el Artículo

| Sección del Artículo | Archivo fuente en `data/resultados/` o `figures/` |
| :--- | :--- |
| **3.1 Datos y simplificación** | `data/metadata_descarga.json`, `tabla_completitud_osm.csv` |
| **4.1 Morfología y métricas locales** | `tabla_morfologia.csv`, `tabla_centralidades_locales.csv`, `distribucion_grado_fisico.csv`, `fig01`, `fig09` |
| **4.2 Betweenness y sensibilidad** | `nodos_betweenness_conjunta.csv`, `tabla_sensibilidad_betweenness.csv`, `fig02` |
| **4.3 Curvas de degradación y desvíos** | `tabla_robustez_integrada.csv`, `curvas_degradacion.csv`, `tabla_desvios_od.csv`, `fig03`, `fig04`, `fig05`, `fig06`, `fig08` |
| **4.4 Sensibilidad borde y paneles OD** | `tabla_sensibilidad_borde_od.csv`, `tabla_paneles_exploratorios.csv`, `tabla_sensibilidad_ranking.csv` |
| **4.5 Equipamientos y cierres individuales** | `tabla_acceso_pois.csv`, `tabla_cierres_individuales_nodos.csv`, `tabla_cierres_individuales_tramos.csv`, `fig07` |
