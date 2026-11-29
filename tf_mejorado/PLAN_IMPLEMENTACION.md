# Protocolo e implementación del proyecto final

Estado: ejecución autorizada el 28 de noviembre de 2026. Responsable operativo: una persona.

## Alcance cerrado

Pregunta: ¿cómo difiere la robustez vial de Surco y La Molina ante fallas aleatorias y retiros dirigidos, y cómo cambia la conectividad y el acceso modelado a equipamientos?

Hipótesis contrastable: La Molina presenta menor robustez estructural. No se considerará cierta por sus densidades. Se admitirán resultados opuestos y dependientes de la métrica.

Prioridad: datos y validación → experimentos → artículo LaTeX y cartografía → notebook de reproducción → comunicación → Streamlit → publicación. No se añade predicción de enlaces, epidemias ni aprendizaje automático. El notebook es un entregable de la rúbrica, no el núcleo del software.

## Datos y procedencia

El TP conserva sus tres GraphML originales, recuperados del repositorio del equipo y fijados mediante commit y SHA-256. El TF utiliza una extracción común con buffer para controlar recortes y efectos de borde, sin atribuirle los números ni la fecha del TP. Se guardan límites, POI, grafos, consultas exactas, versiones y SHA-256. OSM © OpenStreetMap contributors, ODbL.

Una descarga `drive`, inicialmente sin simplificar y con `retain_all=True`, cubre la unión distrital con buffer métrico de 1 km. Simplificar una sola vez y proyectar a EPSG:32718. Construir subgrafos por pertenencia de los nodos al polígono de cada distrito y de su unión; explicar el efecto de este recorte. Conservar todas las componentes. La red conjunta debe superar 3000 nodos y 6000 aristas; el mínimo no se exige a cada subárea comparativa.

Costos principales: longitud, en metros. Velocidades y carriles faltantes no se imputan para inventar tiempos o capacidades. Auditar nulos, pesos positivos, CRS, coordenadas, componentes y simplificación. POI `hospital` y `police`, con nombres y clasificación revisables; asociación de proximidad no equivale a entrada verificada.

## Experimentos predefinidos

- Tres áreas: red conjunta, Surco y La Molina, derivadas de una misma descarga.
- Remoción principal de nodos: aleatoria uniforme, grado físico y betweenness ponderada inicial. Rankings estáticos con desempate por ID; no recalcular durante el daño.
- Fracciones solicitadas: 0, .005, .01, .02, .03, .05, .075, .10, .15, .20, .25, .30, .40, .50. Reportar también fracción real tras redondeo entero.
- 30 permutaciones aleatorias independientes, semilla raíz 42. Cada trayectoria es anidada. Bandas percentiles 2.5–97.5 describen variabilidad experimental, no un IC de la media.
- Pares OD: producto de 48 orígenes y 32 destinos distintos muestreados uniformemente, excluir autopares y filtrar pares inalcanzables inicialmente. Congelar IDs; reportar universo original y cobertura inicial. Interpretación condicionada a conectividad inicial, no demanda real ni población.
- Eficiencia estimada: media de 1/d sobre el mismo conjunto OD, cero si nodo retirado o par desconectado; normalizar por eficiencia inicial. Distancias dirigidas ponderadas. No usar eficiencia global no ponderada como sustituto.
- Componentes fuertes y débiles divididas por N inicial. Conexiones OD supervivientes y percentiles de desvío relativo, sin mezclar pérdidas de conexión con distancias finitas.
- Acceso: distancia mínima dirigida desde nodos de origen fijos al equipamiento por tipo; mantener los orígenes eliminados como no servidos. No inferir capacidad hospitalaria ni población atendida.
- Resumen: área trapezoidal bajo cada curva normalizada, dividida por el mismo q máximo. Comparación de áreas de curvas por trayectoria; incertidumbre del experimento aleatorio y de aproximaciones, sin inferencia causal sobre todos los distritos.
- Sensibilidad de centralidad: k=150 con semillas 42/73 y k=300 con semilla 42; Spearman y solapamiento top-20. Escoger k=300 como ranking principal si el costo es razonable. Sensibilidad OD con muestra independiente en estados 0, 5%, 10%.
- Bordes: comparar costos y efectos de cortes sobre los mismos pares y nodos interiores, permitiendo rutas en el grafo con buffer. Reportar diferencias y no usar el grafo contextual como distrito más grande para comparar tamaños.
- Cierres físicos complementarios: emparejar sentidos inversos solo si corresponden al mismo segmento OSM y geometría; preservar vías paralelas distintas. Casos críticos con impacto, sin afirmar catástrofes por el mero conteo de articulaciones.

## Relación con la segunda parte del curso

S9: G(q) como secuencia de instantáneas experimentales. q es intensidad del daño y no tiempo observado. S11/S12: advertencia sobre estabilidad algorítmica y comparación de estados. S13/S14: semillas, múltiples realizaciones y sensibilidad. Comunidades queda como ampliación opcional; no debe desplazar la validación del tema 3.

## Arquitectura

`src/vial/`: adquisición, representación, métricas, experimentos, figuras y reporte. Scripts de consola reproducen cada fase con artefactos intermedios. `data/raw/` conserva instantánea; `results/` contiene CSV, JSON, PDF/PNG y manifiestos; `paper/` contiene artículo y bibliografía; `tests/` valida casos conocidos; `app.py` solo consume datos congelados y calcula cortes individuales con las mismas funciones.

## Artículo y rúbrica

| Criterio | Evidencia |
|---|---|
| Dato 15% | Procedencia, proyección, atributos, simplificación, POI, hashes |
| Rigor 30% | Fórmulas, validación en grafos conocidos, repeticiones, sensibilidad y bordes |
| Cartografía 15% | Al menos tres mapas con escala métrica, norte, leyenda y atribución |
| Interpretación 20% | Respuesta a objetivos, contraste con literatura, incertidumbre, límites |
| Reproducción 10% | Entorno fijado, notebook completo, módulos, datos congelados, comandos |
| Comunicación 10% | Guion y material para exposición/video de diez minutos |

Ocho secciones requeridas, resumen 200–250 palabras, 3–5 palabras clave, APA, bibliografía base del curso, IEEE/ACM y literatura reciente pertinente, tablas generadas y anexos matemáticos. No afirmar scale-free, small-world ni planaridad estricta sin pruebas. Robustez al daño no implica recuperación temporal.

## Condiciones de cierre

Pruebas correctas; pipeline completo desde datos congelados; métricas y figuras trazables; LaTeX compilado y PDF revisado visualmente; referencias verificadas; ninguna cifra inventada o tomada del TP como resultado nuevo; notebook ejecutado; app comprobada localmente. Publicación requiere cuenta/proveedor disponible; nunca se declarará un despliegue sin URL verificada. Grabación y exposición requieren intervención humana.

## Actualización del 29 de noviembre

Se recuperaron los tres GraphML originales del TP desde el commit 0a1cfb55d61c175b5e62f868e1e7cbb1f82b58de del repositorio del equipo. Se conservan como antecedente y se verificó su continuidad. La elección de una instantánea común con buffer para el TF se justifica por consistencia y sensibilidad de borde, no por ausencia de los datos originales. La entrega se consolida en TF/ENTREGA_FINAL, con material de sustentación y un índice verificable.
