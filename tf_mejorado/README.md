# Robustez vial · Surco y La Molina

Proyecto final de Complex Networks, 2026-2. Investigación reproducible sobre fallas aleatorias y retiros dirigidos en una red vehicular de OpenStreetMap, con artículo LaTeX y explorador Streamlit.

## Ejecución en Windows

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
.\run.ps1 test
# Solo para crear otra instantánea (requiere Internet):
.\run.ps1 download
# Investigación sobre la instantánea ya congelada:
.\run.ps1 all
# Compilación del artículo desde paper/:
Set-Location paper
tectonic main.tex
Set-Location ..
.\run.ps1 app
```

No ejecutar `download` para reproducir cifras publicadas: se utilizan los GraphML y GeoJSON entregados. OSM cambia; otra instantánea produce otro experimento. Las dependencias exactas se encuentran en `requirements.lock.txt`; `pyproject.toml` documenta rangos de compatibilidad y la estructura del paquete.

## Estructura y trazabilidad

- `PLAN_IMPLEMENTACION.md`: decisiones metodológicas y matriz de rúbrica.
- `data/raw/`: grafos, límites, POI y manifiesto con hashes SHA-256.
- `data/cache/` y `data/logs/`: respuestas y consultas originales; excluidas del control de versiones por tamaño.
- `src/vial/metrics.py`: rutas, componentes, paneles OD y cierres físicos.
- `src/vial/research.py`: auditoría, centralidades, simulaciones y sensibilidad.
- `results/`: datos tabulares que alimentan artículo y aplicación.
- `paper/main.tex`: manuscrito; `paper/generated/` se regenera desde resultados.
- `tests/`: validación con grafos de resultado conocido.
- `app.py`: explorador y simulador local, sin modificar la instantánea.

## Lectura correcta

Intermediación representa rutas mínimas potenciales. No disponemos de aforos, demanda, velocidades completas ni capacidades. El experimento mide robustez estructural al daño, no congestión ni recuperación temporal. Los nodos y los equipamientos no representan población; la asignación de POI por proximidad no verifica entradas.

Las bandas percentiles muestran variabilidad entre 30 fallas aleatorias. Los rankings dirigidos son estáticos. El muestreo OD permanece fijo y conserva pares desconectados como pérdida de desempeño. La eficiencia usa metros y respeta direcciones; no se sustituye por una función no ponderada.

## Datos del parcial

El notebook y los tres GraphML originales se recuperaron de https://github.com/joako-baneado/robustez-vial-surco-lamolina y se conservan con commit y SHA-256 en `data/tp_original/`. El final mantiene una extracción común con buffer para controlar los efectos de borde. La tabla `results/continuity_tp_tf.csv` documenta la continuidad y no atribuye las diferencias únicamente al tiempo.

## Entregables y comprobaciones

La carpeta local `TF/ENTREGA_FINAL/` reúne el artículo PDF, el fuente LaTeX, el PowerPoint editable de doce láminas, el PDF de exposición y el guion con voz del equipo. Su índice `LEEME_ENTREGA.md` relaciona los archivos con cada requisito; `INVENTARIO_ENTREGA.csv` conserva tamaños y SHA-256.

Se ejecutaron las trece pruebas propias y las seis del repositorio recuperado. El notebook ejecutado contiene siete celdas de código y reprodujo exactamente treinta CSV; su constancia es `results/notebook_execution.json`. Los registros de pruebas están en `evidence/` en la entrega. Los resultados adicionales y el artículo amplían el TP mediante daño aleatorio/dirigido, rutas con panel fijo, cierres físicos y sensibilidad de centralidad, muestra y borde.

El PowerPoint contiene notas completas para una exposición de diez minutos. La grabación con las voces del equipo y la sustentación quedan a cargo de los integrantes. El guion no se presenta como un video terminado.

## Publicación

La app puede desplegarse en Streamlit Community Cloud a partir de un repositorio que contenga `app.py`, `requirements.txt`, `src/`, `data/raw/` y `results/`. Configurar Python 3.11 y archivo principal `app.py`. El artículo PDF y los resultados descargables deben corresponder al mismo manifiesto. No subir `.venv`, caché ni credenciales. La exposición y la grabación del video son entregas humanas pendientes de realizar.

## Atribución

Datos © OpenStreetMap contributors, disponibles bajo ODbL 1.0: https://www.openstreetmap.org/copyright. Los resultados académicos no constituyen recomendaciones de ingeniería vial verificadas en campo.
