from pathlib import Path
import json
import pandas as pd

root=Path(__file__).resolve().parent
curves=pd.read_csv(root/'results'/'curves_summary.csv')
panels=pd.read_csv(root/'results'/'od_panel_sensitivity.csv')
pivot=panels[panels.strategy=='betweenness'].pivot(index='seed',columns='area',values='R_efficiency_ratio')
data={'notes':json.loads((root/'presentation'/'narration.json').read_text(encoding='utf-8'))['slides'],
      'curves':json.loads(curves.to_json(orient='records',double_precision=8)),
      'panels':[[str(seed),f'{r.surco:.3f}',f'{r.molina:.3f}'] for seed,r in pivot.iterrows()]}
(root/'presentation'/'pptx_content.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
print('Datos y notas de PPTX exportados desde resultados científicos.')

