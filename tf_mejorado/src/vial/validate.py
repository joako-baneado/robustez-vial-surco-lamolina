"""Invariantes sobre los resultados reales y verificación de instantánea."""
import json
import numpy as np
import pandas as pd
from .common import RAW, RESULTS, ROOT, AREAS, FRACTIONS, sha256, write_json


def validate():
    checks=[]
    manifest=json.loads((RAW/'manifest.json').read_text(encoding='utf-8'))
    for name,digest in manifest['files'].items():
        assert sha256(RAW/name)==digest,f'El archivo {name} cambió desde la adquisición.'
        checks.append(f'SHA256: {name}')
    tp_manifest=ROOT/'data'/'tp_original'/'manifest.json'
    if tp_manifest.exists():
        tp=json.loads(tp_manifest.read_text(encoding='utf-8'))
        for name,info in tp['files'].items():
            assert sha256(tp_manifest.parent/name)==info['sha256'],f'El antecedente TP {name} cambió.'
        checks.append('TP original: archivos exactos del commit y manifiesto verificados')
    for area in AREAS:
        curves=pd.read_csv(RESULTS/f'curves_{area}.csv')
        assert len(curves)==32*len(FRACTIONS),f'Experimento incompleto: {area}'
        assert curves[curves.strategy=='random'].seed.nunique()==30
        for (strategy,seed),frame in curves.groupby(['strategy','seed']):
            frame=frame.sort_values('q')
            assert len(frame)==len(FRACTIONS)
            for metric in ['scc_fraction','wcc_fraction','efficiency_ratio','od_reachable',
                           'hospital_facility_reachable','police_facility_reachable']:
                vals=frame[metric].dropna().to_numpy()
                assert np.all(np.diff(vals)<=1e-9),(area,strategy,seed,metric,'no monotónica')
                assert np.all((vals>=-1e-10)&(vals<=1+1e-9)),(area,metric,'fuera de rango')
            assert np.isclose(frame.efficiency_ratio.iloc[0],1)
            assert np.isclose(frame.od_reachable.iloc[0],1)
            assert (frame.detour_median.dropna()>=-1e-9).all()
            assert (frame.detour_p90.dropna()>=-1e-9).all()
        checks.append(f'{area}: 32 trayectorias completas; invariantes de conectividad, eficiencia y acceso')
    write_json(RESULTS/'validation.json',{'passed':True,'checks':checks,
               'code_sha256':{str(p.relative_to(ROOT)):sha256(p) for p in (ROOT/'src').rglob('*.py')}})
    print('Validación completa:',len(checks),'grupos de comprobaciones.',flush=True)

if __name__=='__main__':validate()
