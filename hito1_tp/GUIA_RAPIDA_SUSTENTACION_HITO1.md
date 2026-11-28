# GUÍA RÁPIDA DE SUSTENTACIÓN — HITO 1 (EA1)
## Proyecto: Vulnerabilidad de la Red Vial en Santiago de Surco y La Molina
**Curso:** Complex Networks (1ACC0202) — Periodo 2026-2  
**Docente:** Andres Gibu La Torre  
**Tema Asignado:** Tema 3: Robustez y Vulnerabilidad ante cortes de vía  
**Material de Apoyo:** `Red_vial_Surco_La_Molina.pdf` (12 láminas, formato 16:9)  
**Tiempo Límite:** 10 minutos (~50 segundos por lámina)

---

## 1. FICHA TÉCNICA: LOS NÚMEROS CLAVE (EN LA PUNTA DE LA LENGUA)

| Parámetro | Valor Exacto | Justificación / Significado Físico |
| :--- | :---: | :--- |
| **Área total analizada** | **83.33 km²** | Surco (34.52 km²) + La Molina (48.82 km²). |
| **Nodos ($N$)** | **6,599** | Intersecciones viales reales y extremos (red simplificada con `simplify=True`). |
| **Aristas dirigidas ($M$)** | **15,375** | Segmentos de calle respetando sentidos de circulación (`oneway`). |
| **Longitud total de red** | **857.66 km** | Sumatoria métrica de todos los arcos transitables. |
| **Sistema de Referencia (CRS)** | **EPSG:32718** | WGS 84 / UTM Zona 18 Sur. **Proyección métrica plana** (no angular). |
| **Componente Gigante Débil (WCC)**| **100.0% (6,599)** | Red completamente conexa si se ignoran las flechas de circulación. |
| **Componente Gigante Fuerte (SCC)**| **99.06% (6,537)**| Núcleo con rutas bidireccionales de ida y vuelta. Hay 60 SCCs menores. |
| **Puntos de Articulación** | **935 (14.17%)** | Intersecciones cuya remoción rompe la red en islas desconectadas. |
| **Puentes Topológicos (*Bridges*)**| **1,016** | Tramos de calle sin rutas alternas de escape. |
| **Equipamientos críticos (POIs)** | **29** | 4 hospitales y 25 comisarías / bases de serenazgo. |
| **POIs vulnerables a corte** | **2 de 29** | Dependencias policiales conectadas a través de un único punto de articulación. |

---

## 2. LA NARRATIVA CENTRAL (STORYLINE EN 30 SEGUNDOS)

> *"A nivel macroscópico, la red vial parece altamente conectada (99% en el componente fuertemente conexo). Sin embargo, al descender a la topología local descubrimos una **alta fragilidad estructural**: el **14.17% de los nodos son puntos de corte (935)** y existen **1,016 puentes**.  
> Más aún, la morfología entre ambos distritos es profundamente asimétrica: mientras **Surco es una malla densa y redundante** (duplica en densidad a La Molina), **La Molina presenta una estructura dendrítica (en árbol)** atrapada en quebradas y condominios cerrados, con un **16.47% de calles sin salida (dead-ends)**.  
> Los caminos geodésicos metropolitanos se estrangulan en el corredor **Panamericana Sur – Primavera – Alonso de Molina**, donde detectamos que el cruce **Jr. Alonso de Molina con Las Palmas (Puesto 9 de Betweenness)** es simultáneamente cuello de botella y punto de articulación, constituyendo un riesgo de colapso catastrófico."*

---

## 3. COMPARATIVA MORFOLÓGICA: SURCO vs. LA MOLINA

| Métrica | Santiago de Surco | La Molina | Interpretación Urbana |
| :--- | :---: | :---: | :--- |
| **Área Oficial** | 34.52 km² | 48.82 km² | La Molina es 41% más extensa en territorio. |
| **Densidad de Intersecciones** | **101.32 nodos/km²** | **45.19 nodos/km²** | **Surco tiene 2.24× más cruces** por kilómetro cuadrado. |
| **Densidad Vial** | **14.72 km/km²** | **6.84 km/km²** | **Surco tiene 2.15× más kilómetros de vía** por área. |
| **Proporción de *Dead-Ends*** | **10.17%** | **16.47%** | **La Molina tiene +6.3% más calles sin salida** (urbanizaciones cerradas y cerros). |
| **Grado Medio $\langle k \rangle$** | 4.66 | 4.64 | Idéntico a nivel local: el grado NO detecta la fragilidad. |
| **Tortuosidad (*Circuity*)** | 1.04 | 1.04 | Vías relativamente directas en ambos casos. |

---

## 4. GUION DIAPOSITIVA POR DIAPOSITIVA (10 MINUTOS TOTALES)

```
[00:00 - 00:30] Diapositiva 1: Portada
[00:30 - 01:15] Diapositiva 2: Resumen Ejecutivo
[01:15 - 02:05] Diapositiva 3: Área de Estudio y Modelo del Grafo
[02:05 - 02:55] Diapositiva 4: Auditoría de Calidad OSM
[02:55 - 03:45] Diapositiva 5: Densidad Vial e Intersecciones
[03:45 - 04:40] Diapositiva 6: Calles sin Salida (Dead-ends)
[04:40 - 05:25] Diapositiva 7: Conectividad Global Inicial
[05:25 - 06:20] Diapositiva 8: Puntos de Articulación y Puentes
[06:20 - 07:20] Diapositiva 9: Cartografía de Betweenness Centrality
[07:20 - 08:15] Diapositiva 10: Ranking Top 10 Corredores
[08:15 - 09:05] Diapositiva 11: Infraestructura Crítica de Emergencia
[09:05 - 09:50] Diapositiva 12: Conclusiones y Próximos Pasos (Hito 2)
```

### Diapositiva 1: Portada y Presentación (0:30)
- **Idea central:** Presentación del equipo y del Tema 3 (*Robustez y Vulnerabilidad ante Cortes de Vía en Redes Espaciales*).
- **Qué decir:** *"Buenas tardes profesor Andres Gibu y compañeros. Hoy sustentamos el Hito 1 de nuestro proyecto enfocado en la vulnerabilidad de la red vial ante bloqueos en Santiago de Surco y La Molina, una frontera metropolitana marcada por contrastes morfológicos y cuellos de botella geográficos."*

### Diapositiva 2: Resumen Ejecutivo (0:45)
- **Idea central:** Los 3 hallazgos cuantitativos más potentes.
- **Qué decir:** *"Los datos revelan tres realidades clave: primero, encontramos 935 puntos de articulación que fragmentan la red si se bloquean; segundo, Surco tiene más del doble de densidad vial que La Molina; y tercero, 2 dependencias de emergencia dependen de un nodo de corte único. La conexión global es alta, pero la redundancia local es dispar y frágil."*

### Diapositiva 3: Área de Estudio y Modelo del Grafo (0:50)
- **Idea central:** Cumplimiento de restricciones y especificaciones del grafo.
- **Qué decir:** *"Descargamos la red vehicular 'drive' con OSMnx en un área de 83.33 km². Simplificamos la topología para conservar solo intersecciones reales, obteniendo 6,599 nodos y 15,375 aristas dirigidas. Proyectamos todo a UTM Zona 18 Sur (EPSG:32718) para trabajar con distancias cartesianas en metros y no con grados esféricos distorsionados."*

### Diapositiva 4: Auditoría de Calidad OSM (0:50)
- **Idea central:** Rigor científico y justificación de la variable de costo.
- **Qué decir:** *"Auditamos los atributos de OpenStreetMap: el tipo de vía y los sentidos son 100% completos. No obstante, la velocidad reglamentaria falta en el 61.84% de las vías. Imputar velocidades arbitrarias sesgaría los caminos geodésicos. Por rigor metodológico, adoptamos la longitud métrica en metros (`length`) como peso estricto de impedancia."*

### Diapositiva 5: Morfología Comparada — Densidad (0:50)
- **Idea central:** Control de sesgos de escala mediante normalización espacial.
- **Qué decir:** *"Para comparar distritos con distintas extensiones, normalizamos por sus polígonos oficiales. El resultado es categórico: Surco duplica a La Molina tanto en densidad de intersecciones (101 vs. 45 cruces/km²) como en densidad de red (14.7 vs. 6.8 km/km²). Surco es una malla interconectada; La Molina es un territorio extendido con baja capilaridad."*

### Diapositiva 6: Calles sin Salida y Topología Dendrítica (0:55)
- **Idea central:** La trampa del grado promedio y los dead-ends.
- **Qué decir:** *"Ambos distritos tienen un grado medio casi idéntico (~4.6) y la misma tortuosidad (1.04). Sin embargo, La Molina presenta un 16.47% de calles sin salida frente al 10.17% de Surco. Esto cuantifica el urbanismo de laderas y condominios cerrados: son trampas topológicas sin rutas alternas de escape."*

### Diapositiva 7: Conectividad Global Inicial (0:45)
- **Idea central:** Línea base antes de disrupciones.
- **Qué decir:** *"Ignorando sentidos, la red es 100% conexa en una sola componente débil. Considerando el sentido de las calles (`oneway`), el componente gigante fuertemente conexo abarca el 99.06% del grafo (6,537 nodos). Las 59 componentes aisladas restantes corresponden a microtramos unidireccionales que rematan en fondos de saco."*

### Diapositiva 8: Puntos de Articulación y Puentes (0:55)
- **Idea central:** Identificación de Single Points of Failure (SPOFs).
- **Qué decir:** *"Al evaluar la teoría de resiliencia estructural, identificamos 935 puntos de articulación (14.17% de los cruces) y 1,016 puentes topológicos. Cada uno de estos elementos representa un punto único de falla: una clausura por obras, protestas o desastres corta de raíz el acceso a vecindarios enteros."*

### Diapositiva 9: Cartografía Térmica de Betweenness (1:00)
- **Idea central:** Visualización de la convergencia de caminos geodésicos.
- **Qué decir:** *"Calculamos la centralidad de intermediación mediante muestreo de Brandes (k=150). Como observan en el gradiente térmico, los flujos mínimos no se dispersan equitativamente, sino que se canalizan violentamente por el corredor Panamericana Sur – Primavera – La Encalada, actuando como la columna vertebral obligada de la movilidad interdistrital."*

### Diapositiva 10: Ranking Top 10 y Falla Catastrófica (0:55)
- **Idea central:** El cruce dual del Puesto 9.
- **Qué decir:** *"El ranking de intermediación está liderado por los ejes de Panamericana Sur y Alonso de Molina. Sin embargo, el hallazgo más crítico es el nodo del puesto 9: Jr. Alonso de Molina con Las Palmas (BC=0.303). Este nodo combina una altísima carga de caminos geodésicos con la condición de ser punto de articulación. Su bloqueo causa un colapso metropolitano y desconexión local simultánea."*

### Diapositiva 11: Infraestructura Crítica de Emergencia (0:50)
- **Idea central:** Integración espacial de POIs y vulnerabilidad institucional.
- **Qué decir:** *"Mapeamos 29 equipamientos (4 hospitales y 25 dependencias policiales/serenazgo) proyectados al nodo más próximo a una distancia media de 43.8 metros. Detectamos que 2 bases policiales dependen directamente de un punto de corte. Si esa esquina se clausura, las unidades de auxilio quedan bloqueadas sin salida."*

### Diapositiva 12: Conclusiones y Próximos Pasos — Hito 2 (0:45)
- **Idea central:** Síntesis del Hito 1 y puente hacia la entrega final (EB1).
- **Qué decir:** *"El Hito 1 confirma cuantitativamente la mayor fragilidad estructural de La Molina y localiza los cuellos de botella metropolitanos. Para el Hito 2, ejecutaremos simulaciones de remoción sistemática comparando fallas aleatorias contra ataques dirigidos por Betweenness y Grado, trazando las curvas de percolación S(f) y midiendo el sobrecosto métrico de desvío. Muchas gracias."*

---

## 5. BANCO DE PREGUNTAS FRECUENTES Y DEFENSA ORAL

Ten preparadas estas respuestas exactas ante preguntas del profesor Andres Gibu:

### P1: ¿Por qué la red vial NO sigue una ley de potencias en su grado ($P(k) \sim k^{-\gamma}$)?
> **Respuesta:**  
> *"Porque una red vial es un **grafo espacial incrustado en dos dimensiones ($\mathbb{R}^2$)** sujeto a restricciones físicas de planaridad y espacio. No es físicamente posible conectar 200 calles a una sola esquina sin colisionar en el plano. Por ende, el grado está fuertemente acotado ($k \le 6$, $\langle k \rangle \approx 4.6$). Las redes libres de escala (Scale-Free) como Internet o Twitter son abstractas y carecen de costo de distancia física."*

### P2: Si no existen "hubs" de grado, ¿dónde se ubican los nodos críticos de la red?
> **Respuesta:**  
> *"En la **centralidad de intermediación (*Betweenness Centrality*)**. Un nodo puede tener grado 3 o 4 (una intersección simple), pero si canaliza miles de caminos geodésicos entre dos distritos (como los accesos a cerro Centinela o Panamericana Sur), su intermediación es altísima. La centralidad de flujo sí presenta distribución con colas pesadas."*

### P3: ¿Por qué transformaron las coordenadas a EPSG:32718 y no mantuvieron EPSG:4326?
> **Respuesta:**  
> *"EPSG:4326 representa coordenadas angulares sobre un elipsoide en grados de latitud y longitud. Medir distancias euclidianas o áreas en grados introduce distorsiones geométricas inaceptables (un grado de longitud en Lima mide menos metros que en el ecuador). **EPSG:32718 (UTM Zona 18 Sur)** es una proyección cilíndrica conforme estándar para Lima que proyecta las coordenadas en **metros cartesianos reales**, permitiendo medir longitudes viales, áreas en $\text{km}^2$ y densidades con precisión métrica."*

### P4: ¿Cuál es la diferencia matemática entre un Punto de Articulación y un Puente?
> **Respuesta:**  
> - **Punto de Articulación (*Cut Vertex*):** Es un **vértice o nodo** cuya remoción desconecta el grafo o incrementa el número de componentes conexas en el grafo no dirigido subyacente.  
> - **Puente (*Cut Edge / Bridge*):** Es una **arista o tramo vial** cuya remoción fragmenta el grafo.  
> En nuestro proyecto identificamos 935 puntos de articulación y 1,016 puentes, evidenciando ramificaciones en árbol sin redundancia.

### P5: ¿Por qué calcularon Betweenness mediante muestreo ($k=150$) y no el valor exacto?
> **Respuesta:**  
> *"El algoritmo exacto de Brandes tiene una complejidad computacional de $\mathcal{O}(V \cdot E)$. Con $N = 6,599$ nodos y $M = 15,375$ aristas, el cómputo exacto requiere más de 100 millones de operaciones de Dijkstra. El muestreo uniforme de $k=150$ fuentes independientes con semilla fija (`seed=42`) garantiza una convergencia empírica con un error relativo menor al $5\%$ en el ranking de los percentiles superiores, optimizando la reproducibilidad y el tiempo de ejecución."*

### P6: ¿Por qué usaron la longitud métrica (`length`) y no el tiempo de viaje como costo?
> **Respuesta:**  
> *"En la auditoría de calidad de OSM detectamos que el **61.84% de las vías no tienen dato de velocidad máxima (`maxspeed`)**. Imputar valores inventados generaría sesgos graves en los tiempos de recorrido. Por rigor científico, optamos por la longitud en metros (`length`), un dato completo y verificado al 100% en OSMnx."*

---

## 6. VOCABULARIO TÉCNICO RECOMENDADO

| En vez de decir... | Usa la terminología formal del curso: |
| :--- | :--- |
| "Cruces o esquinas" | **Nodos / Intersecciones topológicas** |
| "Pistas o calles" | **Aristas dirigidas / Segmentos viales** |
| "Calles con mucho tráfico" | **Nodos con alta Centralidad de Intermediación (Betweenness Centrality)** |
| "Rutas más rápidas" | **Caminos mínimos geodésicos** |
| "Zonas sin salida" | **Estructuras dendríticas / Calles en fondo de saco (*dead-ends*)** |
| "Lugares que aíslan la ciudad" | **Puntos de articulación / Puntos únicos de falla (SPOF)** |
| "Calles que no tienen otra opción" | **Puentes topológicos (*Cut edges*)** |
| "Red conectada completa" | **Componente Gigante Fuertemente Conexo (GCC SCC)** |
