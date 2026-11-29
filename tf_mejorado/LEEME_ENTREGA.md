# Entrega final · Robustez vial de Surco y La Molina

Versión consolidada: 29 de noviembre de 2026. Esta carpeta es autónoma y corresponde al artículo actualizado que mejora el TP.

| Requisito | Archivo o carpeta |
|---|---|
| Artículo de ocho secciones, fórmulas, discusión y anexos | Articulo_Robustez_Vial.pdf (17 páginas) |
| LaTeX compilable | Articulo_LaTeX.zip; también paper/ con rutas hacia results/figures/ |
| PowerPoint editable y notas para diez minutos | Presentacion_Robustez_Vial.pptx (12 diapositivas) |
| PDF de exposición | Presentacion_Robustez_Vial.pdf |
| Guion para voz propia y defensa | Guion_Completo_10min.txt; GUION_EXPOSICION.md |
| Notebook obligatorio ejecutado | Proyecto_Final_Reproducible.ipynb |
| Cuatro grafos del final | data/raw/{conjunta,context,molina,surco}.graphml |
| Tres grafos originales TP y procedencia | data/tp_original/ y manifest.json |
| Capas y consultas exactas | data/raw/{boundaries,pois}.geojson; queries.json; manifest.json |
| Código, pruebas y app local | src/vial/, tests/, app.py, run.ps1 |
| Entorno exacto | requirements.txt incluye requirements.lock.txt; Python 3.11 |
| Tablas, paneles OD y figuras | results/ |
| Evidencia de ejecución | evidence/; results/notebook_execution.json; results/validation.json |
| Matriz de evaluación | REVISION_RUBRICA.md |
| Integridad: tamaño y SHA-256 | INVENTARIO_ENTREGA.csv |

GraphML guarda nodos, conexiones y atributos del grafo; permite recalcular sin descargar otra vez OSM. El TP y el TF están separados y comparados explícitamente, sin trasplantar cifras antiguas como resultados nuevos.

Validación: 13 pruebas propias y 6 del repositorio recuperado aprobadas. El notebook de siete celdas de código reprodujo exactamente 30 CSV. El PPTX contiene textos, tablas y gráficos editables; los mapas son imágenes de resultados. El PDF de exposición ofrece una maquetación equivalente de las doce láminas.

## Reproducción

Crear un entorno Python 3.11 e instalar `python -m pip install -r requirements.txt`. En Windows usar `run.ps1 test` para pruebas y `run.ps1 all` para el análisis congelado. Ejecutar el notebook también reproduce las fases. No ejecutar download para reproducir las cifras publicadas. App local: `run.ps1 app`. Ver README.md.

## Sustentación del equipo

Grabar diez minutos con sus propias voces y adjuntar el video o su enlace al aula virtual. El guion no sustituye esa grabación. Ensayar fórmulas, resultados y limitaciones. El despliegue público de la app se realizará después, por decisión del usuario.

Repositorio: https://github.com/joako-baneado/robustez-vial-surco-lamolina
Rama: tf/mejora-investigacion-reproducible-20261129, carpeta tf_mejorado/.
Datos © OpenStreetMap contributors, ODbL. Las recomendaciones requieren verificación territorial.
