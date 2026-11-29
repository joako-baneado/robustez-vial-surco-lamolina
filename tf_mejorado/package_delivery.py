"""Empaqueta artefactos científicos sin entorno virtual, caché ni credenciales."""
from pathlib import Path
import json,shutil,zipfile,os
from hashlib import sha256

root=Path(__file__).resolve().parent
out=root/'output';(out/'pdf').mkdir(parents=True,exist_ok=True)
pdf=out/'pdf'/'Articulo_Robustez_Vial.pdf'
shutil.copy2(root/'paper'/'main.pdf',pdf)
source=out/'Articulo_LaTeX.zip'
with zipfile.ZipFile(source,'w',zipfile.ZIP_DEFLATED) as z:
    tex=(root/'paper'/'main.tex').read_text(encoding='utf-8').replace('../results/figures/','figures/')
    z.writestr('main.tex',tex)
    for path in (root/'paper'/'generated').glob('*.tex'):z.write(path,'generated/'+path.name)
    for path in (root/'results'/'figures').glob('*.pdf'):z.write(path,'figures/'+path.name)
    z.writestr('LEEME.txt','Compilar main.tex con XeLaTeX (dos pasadas) o Tectonic. Bibliografía incluida en formato autor-año. No requiere Biber. Figuras y tablas corresponden a la instantánea OSM del 28/11/2026.\n')

excluded_dirs={'.venv','.git','.jupyter','__pycache__','.pytest_cache','.ipynb_checkpoints','tmp','cache','logs','output','node_modules','media'}
archive=out/'Proyecto_Final_Robustez_Vial.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for folder,dirs,files in os.walk(root):
        dirs[:]=sorted(d for d in dirs if d not in excluded_dirs)
        for name in sorted(files):
            path=Path(folder)/name;rel=path.relative_to(root)
            if path.suffix in {'.log','.aux','.out','.pyc'} or path.name.startswith('preflight'):continue
            if rel.as_posix()=='paper/main.pdf':continue
            z.write(path,Path('proyecto')/rel)
    z.write(pdf,'proyecto/output/pdf/'+pdf.name)
    z.write(source,'proyecto/output/'+source.name)
    if (out/'Presentacion_Robustez_Vial.pptx').exists():
        z.write(out/'Presentacion_Robustez_Vial.pptx','proyecto/output/Presentacion_Robustez_Vial.pptx')

manifest={p.name:{'bytes':p.stat().st_size,'sha256':sha256(p.read_bytes()).hexdigest()} for p in [pdf,source,archive]}
(out/'delivery_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(json.dumps(manifest,indent=2),flush=True)
