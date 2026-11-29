"""Conserva consultas Overpass exactas y tiempos de la base servida, sin caché masiva."""
import json,re
from pathlib import Path
from urllib.parse import unquote_plus
from hashlib import sha256

root=Path(__file__).resolve().parent
raw=root/'data'/'raw'
queries=[]
for log in (root/'data'/'logs').glob('*.log'):
    text=log.read_text(encoding='utf-8',errors='replace')
    for endpoint,encoded in re.findall(r'Post (https://[^?\s]+)\?data=(\S+) with timeout',text):
        record={'endpoint':endpoint,'query':unquote_plus(encoded)}
        if record not in queries:queries.append(record)
timestamps=[]
for path in (root/'data'/'cache').glob('*.json'):
    item=json.loads(path.read_text(encoding='utf-8'))
    if isinstance(item,dict) and 'osm3s' in item:
        timestamps.append({'response_sha256':sha256(path.read_bytes()).hexdigest(),**item['osm3s']})
archive=raw/'queries.json'
archive.write_text(json.dumps({'queries':queries,'database_metadata':timestamps},ensure_ascii=False,indent=2),encoding='utf-8')
manifest_path=raw/'manifest.json'
manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
manifest['files']['queries.json']=sha256(archive.read_bytes()).hexdigest()
manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print('Consultas archivadas:',len(queries),'respuestas OSM con metadatos:',len(timestamps))
