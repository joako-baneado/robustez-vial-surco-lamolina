"""Nueva instantánea OSM: nunca reutiliza silenciosamente cifras del parcial."""
import argparse
import logging
import time
import osmnx as ox
import geopandas as gpd
from shapely import union_all
from shapely.geometry import Point
from .common import ROOT, RAW, RESULTS, utc_now, write_json, sha256, versions

PLACES = {'surco': 'Santiago de Surco, Lima, Peru', 'molina': 'La Molina, Lima, Peru'}

def acquire():
    RAW.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    ox.settings.use_cache = True
    ox.settings.http_user_agent = 'SurcoMolinaRoadResearch/1.0 (academic reproducibility study using OpenStreetMap)'
    ox.settings.cache_folder = str(ROOT / 'data' / 'cache')
    ox.settings.log_console = True
    ox.settings.log_file = True
    ox.settings.logs_folder = str(ROOT / 'data' / 'logs')
    ox.settings.requests_timeout = 180
    # Public global mirror listed by the OpenStreetMap wiki (no slot scheduler).
    ox.settings.overpass_url = 'https://maps.mail.ru/osm/tools/overpass/api'
    ox.settings.overpass_rate_limit = False
    manifest_path = RAW / 'manifest.json'
    manifest = {'started_utc': utc_now(), 'source': 'OpenStreetMap', 'attribution': '© OpenStreetMap contributors',
                'license': 'ODbL-1.0', 'places': PLACES, 'crs': 'EPSG:32718', 'buffer_m': 1000,
                'network_type': 'drive', 'retain_all': True, 'versions': versions(),
                'tp_snapshot_available': False, 'events': []}
    if manifest_path.exists():
        import json
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    manifest['overpass_endpoint'] = ox.settings.overpass_url
    write_json(manifest_path, manifest)
    boundaries_path = RAW / 'boundaries.geojson'
    if boundaries_path.exists():
        boundaries = gpd.read_file(boundaries_path).to_crs(32718)
    else:
        rows = []
        for key, query in PLACES.items():
            frame = ox.geocode_to_gdf(query).to_crs(32718)
            frame['area_key'] = key
            rows.append(frame[['area_key', 'display_name', 'geometry']])
            manifest['events'].append({'operation': 'geocode_to_gdf', 'query': query, 'utc': utc_now()})
        import pandas as pd
        boundaries = gpd.GeoDataFrame(pd.concat(rows, ignore_index=True), crs=32718)
        boundaries.to_crs(4326).to_file(boundaries_path, driver='GeoJSON')
        write_json(manifest_path, manifest)
    study_poly = union_all(boundaries.geometry)
    context_poly = gpd.GeoSeries([study_poly.buffer(1000)], crs=32718).to_crs(4326).iloc[0]
    context_path = RAW / 'context.graphml'
    if context_path.exists():
        context = ox.load_graphml(context_path)
    else:
        start = time.perf_counter()
        manifest['events'].append({'operation': 'graph_from_polygon', 'utc': utc_now(),
                                   'polygon_wkt': context_poly.wkt, 'simplify': False})
        write_json(manifest_path, manifest)
        graph = ox.graph_from_polygon(context_poly, network_type='drive', simplify=False, retain_all=True,
                                      truncate_by_edge=False)
        manifest['unsimplified'] = {'nodes': len(graph), 'edges': graph.number_of_edges()}
        graph = ox.simplify_graph(graph)
        context = ox.project_graph(graph, to_crs=32718)
        ox.save_graphml(context, context_path)
        manifest['simplified_context'] = {'nodes': len(context), 'edges': context.number_of_edges(),
                                           'seconds': time.perf_counter() - start}
        write_json(manifest_path, manifest)
    points = {n: Point(d['x'], d['y']) for n, d in context.nodes(data=True)}
    polygons = {'conjunta': study_poly}
    polygons.update({row.area_key: row.geometry for row in boundaries.itertuples()})
    for key, poly in polygons.items():
        ids = [n for n, point in points.items() if poly.covers(point)]
        graph = context.subgraph(ids).copy()
        if key == 'conjunta' and (len(graph) < 3000 or graph.number_of_edges() < 6000):
            raise ValueError('La red conjunta no cumple el tamaño mínimo de la rúbrica.')
        ox.save_graphml(graph, RAW / f'{key}.graphml')
        logging.warning('%s: %s nodos, %s aristas', key, len(graph), graph.number_of_edges())
    poi_path = RAW / 'pois.geojson'
    if not poi_path.exists():
        tags = {'amenity': ['hospital', 'police']}
        poly_ll = gpd.GeoSeries([study_poly], crs=32718).to_crs(4326).iloc[0]
        manifest['events'].append({'operation': 'features_from_polygon', 'tags': tags, 'utc': utc_now(),
                                   'polygon_wkt': poly_ll.wkt})
        write_json(manifest_path, manifest)
        pois = ox.features_from_polygon(poly_ll, tags).reset_index()
        columns = [c for c in ['element', 'id', 'name', 'amenity', 'operator', 'healthcare', 'geometry'] if c in pois]
        pois[columns].to_file(poi_path, driver='GeoJSON')
    manifest['completed_utc'] = utc_now()
    manifest['files'] = {p.name: sha256(p) for p in RAW.iterdir() if p.suffix in {'.graphml', '.geojson'}}
    write_json(manifest_path, manifest)
    print('Instantánea guardada y verificada:', manifest['completed_utc'], flush=True)

if __name__ == '__main__':
    acquire()
