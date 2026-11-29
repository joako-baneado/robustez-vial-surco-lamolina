"""Ejecuta con kernel local y comprueba reproducibilidad de CSV científicos."""
from pathlib import Path
import os,sys,json
import nbformat
from nbclient import NotebookClient
from hashlib import sha256

root=Path(__file__).resolve().parent
kernel_dir=root/'.jupyter'/'kernels'/'vial-project'
kernel_dir.mkdir(parents=True,exist_ok=True)
(kernel_dir/'kernel.json').write_text(json.dumps({'argv':[sys.executable,'-m','ipykernel_launcher','-f','{connection_file}'],
    'display_name':'Vial project local','language':'python'}),encoding='utf-8')
os.environ['JUPYTER_PATH']=str(root/'.jupyter')
os.environ['JUPYTER_RUNTIME_DIR']=str(root/'.jupyter'/'runtime')
os.environ['PYTHONIOENCODING']='utf-8'
os.environ['MPLBACKEND']='Agg'
before={p.name:sha256(p.read_bytes()).hexdigest() for p in (root/'results').glob('*.csv')}
nb=nbformat.read(root/'Proyecto_Final_Reproducible.ipynb',as_version=4)
client=NotebookClient(nb,timeout=1800,startup_timeout=60,kernel_name='vial-project',
                     on_cell_start=lambda cell,cell_index: print(f'Celda {cell_index+1}/{len(nb.cells)}',flush=True),
                     resources={'metadata':{'path':str(root)}})
client.execute()
nbformat.write(nb,root/'Proyecto_Final_Reproducible.ipynb')
after={p.name:sha256(p.read_bytes()).hexdigest() for p in (root/'results').glob('*.csv')}
different=[name for name,digest in before.items() if after.get(name)!=digest]
report={'executed':True,'code_cells':sum(c.cell_type=='code' for c in nb.cells),
        'csv_compared':len(before),'changed_csv':different,'exact_csv_reproduction':not different}
(root/'results'/'notebook_execution.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2),flush=True)
if different:
    raise RuntimeError('La reproducción cambió los CSV: '+', '.join(different))
