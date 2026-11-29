from pathlib import Path
import hashlib
import json
import importlib.metadata
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / 'data' / 'raw'
RESULTS = ROOT / 'results'
AREAS = {'conjunta': 'Surco y La Molina', 'surco': 'Santiago de Surco', 'molina': 'La Molina'}
SEED = 42
FRACTIONS = [0, .005, .01, .02, .03, .05, .075, .10, .15, .20, .25, .30, .40, .50]

def utc_now():
    return datetime.now(timezone.utc).isoformat()

def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str), encoding='utf-8')

def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def versions():
    names = ['osmnx', 'networkx', 'geopandas', 'shapely', 'numpy', 'scipy', 'pandas', 'matplotlib', 'streamlit']
    return {name: importlib.metadata.version(name) for name in names}
