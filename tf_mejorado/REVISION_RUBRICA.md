# Evidencia y pendientes de entrega

Revisión: 29 de noviembre de 2026. Los pesos proceden del enunciado. No es una predicción de calificación.

| Criterio | Evidencia producida | Estado |
|---|---|---|
| Construcción y calidad 15% | Nueva instantánea OSM; GraphML; límites y POI GeoJSON; faltantes; pesos positivos; UTM; hashes; consultas exactas | Implementado y ejecutado |
| Rigor 30% | 96 trayectorias principales (90 aleatorias y 6 dirigidas); eficiencia dirigida ponderada; panel fijo; componentes; cierres físicos; sensibilidad de centralidad, OD y bordes | Ejecutado; resultados e invariantes verificados |
| Cartografía 15% | Tres mapas con norte, escala, leyenda/escala de color, CRS y atribución; curvas con dispersión; exportaciones vectoriales PDF | Revisado visualmente |
| Interpretación 20% | Hipótesis contrastada, resultado contrario al parcial, sensibilidad que impide un ganador universal, fuentes IEEE/ACM/SciELO y recientes | Artículo completo; requiere lectura crítica del autor antes de entregar |
| Reproducción 10% | Módulos, entorno exacto, notebook ejecutado completo, 30 CSV reproducidos exactamente, 13 pruebas propias y 6 del repositorio recuperado | Evidencia en results/ y evidence/; compartir la rama con el docente |
| Comunicación 10% | PPTX editable de 12 láminas con notas, PDF y guion temporizado de diez minutos | Material completo; falta ensayar, grabar con voz del equipo y realizar la exposición |

## Límites que deben mantenerse en la sustentación

- El orden distrital se invierte en uno de cuatro paneles OD ampliados; no afirmar una superioridad universal o estadísticamente probada.
- Los registros OSM no son un inventario oficial completo. `police` incluye nombres heterogéneos y una etiqueta dudosa (DEMUNA). `hospital` también contiene un centro médico municipal. El artículo conserva la definición por etiqueta y explica esa limitación.
- La asociación del punto representativo al nodo vial no valida entradas ni garantiza acceso operativo.
- El modelo no incluye demanda, capacidad, congestión, giros prohibidos mediante relaciones OSM, amenazas observadas ni tiempos de recuperación.
- Las diferencias con el TP provienen de otra instantánea y de otro recorte; no implican evolución temporal demostrada.

## Pendientes humanos

1. Leer el artículo y verificar los nombres de autores, institución y cualquier instrucción adicional del docente.
2. Revisar en campo o en fuentes oficiales los equipamientos ambiguos si se quieren formular recomendaciones sobre servicios específicos.
3. Publicar el repositorio público o privado y compartirlo con el docente.
4. Grabar el video de diez minutos con voz propia; las láminas editables y las notas ya están preparadas. Ensayar la defensa con el guion.
5. Despliegue público de Streamlit aplazado por decisión del usuario. La app local queda disponible y el proyecto preparado para publicarse después.

## Mejora respecto al TP

Se recuperaron y conservaron sus tres GraphML originales con commit y hashes. El diagnóstico inicial se contrasta con daño simulado, recorridos con panel fijo y acceso a destinos. El TF añade fuente común, control de borde y parámetros, repeticiones aleatorias, cierres físicos y pruebas con casos conocidos. La comparación TP–TF documenta identificadores compartidos sin atribuir las diferencias únicamente al tiempo. El inventario acredita archivos existentes; no declara grabado un video pendiente.
