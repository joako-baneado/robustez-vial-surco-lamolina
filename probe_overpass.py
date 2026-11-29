"""Read-only diagnostics: small identical public OSM requests, no credentials."""
import requests
from concurrent.futures import ThreadPoolExecutor
ENDPOINTS = ['https://overpass-api.de/api/interpreter',
             'https://overpass.private.coffee/api/interpreter',
             'https://maps.mail.ru/osm/tools/overpass/api/interpreter']
QUERY = '[out:json][timeout:15];way[highway](-12.11,-76.99,-12.109,-76.989);out count;'
def probe(url):
    try:
        r=requests.get(url,params={'data':QUERY},headers={'User-Agent': 'SurcoMolinaRoadResearch/1.0 (academic reproducibility study using OpenStreetMap)'},timeout=25)
        print(url,r.status_code,r.text[:200],flush=True)
    except Exception as exc:
        print(url,type(exc).__name__,str(exc)[:150],flush=True)
with ThreadPoolExecutor(max_workers=3) as pool:
    list(pool.map(probe,ENDPOINTS))
