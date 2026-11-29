"""Consolida una entrega autónoma sin entornos, cachés ni archivos privados."""
from pathlib import Path
import csv, hashlib, json, os, shutil, zipfile

ROOT = Path(__file__).resolve().parent
TF = ROOT.parent
DEST = TF / 'ENTREGA_FINAL'
EXCLUDE = {'.git', '.venv', '.jupyter', '__pycache__', '.pytest_cache',
           '.ipynb_checkpoints', 'tmp', 'cache', 'logs', 'output', 'node_modules', 'media'}
DEST.mkdir(exist_ok=True)
assert DEST.resolve().parent == TF.resolve()

def project_files():
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDE)
        for name in sorted(files):
            p = Path(folder)/name
            if p.suffix in {'.log', '.aux', '.out', '.pyc'} or name.startswith('preflight'):
                continue
            if p.relative_to(ROOT).as_posix() == 'paper/main.pdf':
                continue
            yield p

for p in project_files():
    target = DEST / p.relative_to(ROOT)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(p, target)

for source, name in [
    (ROOT/'paper/main.pdf', 'Articulo_Robustez_Vial.pdf'),
    (ROOT/'output/Presentacion_Robustez_Vial.pptx', 'Presentacion_Robustez_Vial.pptx'),
    (ROOT/'presentation/slides.pdf', 'Presentacion_Robustez_Vial.pdf'),
    (ROOT/'presentation/Guion_Completo_10min.txt', 'Guion_Completo_10min.txt'),
    (ROOT/'output/Articulo_LaTeX.zip', 'Articulo_LaTeX.zip')]:
    shutil.copy2(source, DEST/name)

index = '''# Entrega final · Robustez vial de Surco y La Molina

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
'''
(DEST/'LEEME_ENTREGA.md').write_text(index, encoding='utf-8')
# Match the repository's LF policy before computing the delivery hashes.
# Frozen data and scientific results retain their original bytes.
text_suffixes={'.py','.mjs','.md','.tex','.json','.txt','.toml','.yml','.yaml','.ps1','.csv'}
for p in DEST.rglob('*'):
    rel=p.relative_to(DEST)
    if p.is_file() and rel.parts[0] not in {'data','results'} and (
        p.suffix in text_suffixes or p.name in {'.gitattributes','.gitignore'}):
        p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n'))
rows = []
for p in sorted(DEST.rglob('*')):
    if p.is_file() and p.name != 'INVENTARIO_ENTREGA.csv':
        rows.append({'archivo': p.relative_to(DEST).as_posix(), 'bytes': p.stat().st_size,
                     'sha256': hashlib.sha256(p.read_bytes()).hexdigest()})
with (DEST/'INVENTARIO_ENTREGA.csv').open('w',encoding='utf-8',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=['archivo','bytes','sha256'],lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
archive = TF/'ENTREGA_FINAL.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(DEST.rglob('*')):
        if p.is_file(): z.write(p, Path('ENTREGA_FINAL')/p.relative_to(DEST))
with zipfile.ZipFile(archive) as z: assert z.testzip() is None
(TF/'LEEME_PRIMERO.md').write_text('''# Entrega vigente

Abrir **ENTREGA_FINAL/LEEME_ENTREGA.md**. La carpeta reúne artículo actualizado, PowerPoint editable, PDF, notebook ejecutado, código, pruebas, siete GraphML, capas e inventario SHA-256. Para compartir el conjunto: **ENTREGA_FINAL.zip**.

El video será grabado por los integrantes con voz propia; el guion y las notas ya están preparados. La app está disponible localmente; el despliegue se aplazó.
''', encoding='utf-8')
old = TF/'Articulo_Robustez_Vial.pdf'
if old.exists() and old.read_bytes() != (ROOT/'paper/main.pdf').read_bytes():
    backup=ROOT/'tmp/backups'; backup.mkdir(parents=True,exist_ok=True)
    shutil.copy2(old,backup/'Articulo_Robustez_Vial_preconsolidacion.pdf')
shutil.copy2(ROOT/'paper/main.pdf',old)
print(json.dumps({'directory':str(DEST),'files':len(rows)+1,'zip_bytes':archive.stat().st_size},ensure_ascii=False))
