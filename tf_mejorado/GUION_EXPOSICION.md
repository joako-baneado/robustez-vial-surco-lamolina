# Exposición y video: diez minutos

Usar las mismas figuras del artículo. Ensayar con cronómetro; reservar unos segundos al final. La grabación y su publicación deben realizarlas los integrantes.

| Tiempo | Lámina | Mensaje y apoyo |
|---|---|---|
| 0:00–0:45 | Pregunta | ¿Qué ocurre con la conectividad y los recorridos si cerramos elementos viales de Surco y La Molina? No estamos prediciendo congestión. |
| 0:45–1:35 | Área y datos | Mostrar `mapa_contexto.png`. Instantánea nueva, 6696 nodos y 15500 aristas dirigidas; OSM y UTM 18S. Datos congelados con hashes. |
| 1:35–2:30 | Modelo | Distinguir arco dirigido, tramo físico e intersección. Distancia como costo; conservar todas las componentes. Los POI se asocian por proximidad. |
| 2:30–3:30 | Experimento | 30 fallas aleatorias y rankings iniciales por grado/intermediación, tres dominios y fracciones comunes. OD fijo: no retirar desconexiones del denominador. |
| 3:30–4:30 | Conectividad | Mostrar `curva_scc_fraction.png`. Explicar diferencia entre componente fuerte y débil. Conservar un componente grande no garantiza rutas cortas. |
| 4:30–5:40 | Eficiencia | Mostrar `curva_efficiency_ratio.png`. En el panel principal, R_E por intermediación es 0.179 en Surco y 0.254 en La Molina. La hipótesis morfológica inicial no queda confirmada para ese indicador. |
| 5:40–6:50 | Sensibilidad | Mostrar tabla de bordes y paneles. Con cuatro paneles mayores, el orden distrital cambia en uno; no hay un ganador universal. Los rankings también tienen incertidumbre. |
| 6:50–7:45 | Impacto espacial | Mostrar `mapa_impacto.png` y `acceso_equipamientos.png`. Distinguir desconexión del grafo y cierre operativo de un hospital. Inventario: 4 hospitales y 26 registros OSM de seguridad. |
| 7:45–9:00 | Discusión | Mayor densidad no demuestra resiliencia. Grado puede causar más pérdida integrada que intermediación estática. Igual cantidad de nodos no significa igual longitud cerrada. No existen aforos, capacidades ni entradas verificadas. |
| 9:00–10:00 | Conclusión | La contribución es medir impactos y su sensibilidad mediante un pipeline reproducible. Priorizar verificación territorial; la app comunica evidencia y permite explorar cortes, sin sustituir investigación ni evaluación de ingeniería. |

## Preguntas previsibles

**¿Por qué no tiempos de viaje?** Los atributos de velocidad están incompletos y no disponemos de aforos. Las longitudes sustentan un modelo verificable; imputar velocidades no convierte el resultado en tiempo real.

**¿Por qué su hipótesis no se confirma?** La densidad describe configuración inicial. La robustez depende del patrón de cortes, de las rutas alternativas, del dominio y de la métrica. Una investigación contrasta su hipótesis; no selecciona escenarios para confirmarla.

**¿Por qué no usar solo el componente gigante?** Una red puede seguir conectada y exigir grandes desvíos. Eficiencia, conexión de pares y acceso a destinos reflejan dimensiones complementarias.

**¿Por qué una articulación no siempre es catastrófica?** Puede aislar un ramal pequeño. Además, la definición auxiliar ignora direcciones. Medimos el impacto de cada retiro en el modelo dirigido antes de asignar severidad.

**¿Por qué no hay un ganador definitivo?** Un panel ampliado invierte el orden del indicador integrado. Es más riguroso declarar sensibilidad que atribuir una superioridad estadística que los datos no establecen.

**¿La distancia cero a un hospital es un error?** Un origen puede ser el mismo nodo asociado al equipamiento. Está conectado y tiene costo de red cero; la distancia desde la entrada real al nodo no forma parte del indicador.

**¿Los 26 registros police son comisarías?** No. Incluyen establecimientos de seguridad diversos y posibles etiquetas inconsistentes. Conservamos la categoría OSM e indicamos revisión; no inferimos que todos tengan la misma función.

**¿Esto modela huaicos?** No. Las remociones aleatorias y dirigidas son escenarios de estrés. Un modelo de amenaza de huaico requiere una capa georreferenciada y supuestos físicos adicionales.

**¿Por qué no SIR ni predicción de enlaces?** El tema 3 requiere robustez ante cortes. La segunda parte del curso aporta la representación de estados cambiantes y la evaluación experimental. Añadir otro fenómeno sin datos no mejora la respuesta a esta pregunta.

**¿Se reproduce sin Internet?** Sí, a partir de la instantánea y el entorno entregados. La descarga solo se usa para generar otra instantánea, que no debe confundirse con reproducción de la publicada.
