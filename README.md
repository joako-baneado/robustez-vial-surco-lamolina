# Robustez vial de Santiago de Surco y La Molina

Proyecto académico de **Complex Networks · UPC · 2026-2**. Analiza conectividad, eficiencia por distancia y acceso potencial a equipamientos ante fallas aleatorias y retiros dirigidos.

## Cálculos y resultados

- **[TF_Calculos_y_Resultados.ipynb](TF_Calculos_y_Resultados.ipynb):** implementaciones de las métricas, selección de pares OD, centralidades, simulaciones, sensibilidad, comprobaciones numéricas y gráficos dentro de sus propias celdas. Incluye salidas de ejecución y no importa las implementaciones de `src/vial`.
- **[Proyecto_Final_Reproducible.ipynb](Proyecto_Final_Reproducible.ipynb):** organiza las etapas del mismo análisis mediante funciones de `src/vial`.

Ambos usan los mismos datos y algoritmos. Se declara la reutilización de CSV de centralidad existentes; el notebook adicional permite recalcularlos desde cero. Las simulaciones trabajan con un panel OD fijo y rankings estáticos, con sensibilidad a muestra y borde.

## Datos y código

| Ruta | Contenido |
|---|---|
| `data/raw/` | Cuatro grafos del TF, límites, equipamientos, consultas y manifiesto de adquisición. |
| `data/tp_original/` | Antecedentes del parcial para trazabilidad. Su notebook no se ejecuta como parte de las simulaciones finales. |
| `results/` | Tablas, paneles OD, índices integrados, mapas, curvas y constancias de validación. |
| `src/vial/metrics.py` | Rutas dirigidas, CSR, componentes, eficiencia, acceso y tramos físicos. |
| `src/vial/research.py` | Auditoría, centralidades, ataques, cierres, sensibilidad y resúmenes. |
| `src/vial/acquire.py` | Adquisición y preparación de una instantánea OSM. |
| `src/vial/figures.py` | Mapas y gráficos del análisis. |
| `src/vial/common.py` | Parámetros compartidos, rutas, hashes y registro de versiones. |
| `src/vial/validate.py` | Integridad de datos y comprobaciones de resultados. |

El artículo científico y la presentación se entregan por separado.

## Reproducción

Entorno: Python 3.11. Las versiones exactas se encuentran en `requirements.lock.txt`.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Abrir uno de los notebooks desde la carpeta del repositorio, seleccionar el entorno creado y ejecutar sus celdas en orden. El entorno incluye `ipykernel`; puede utilizarse desde un editor con soporte de notebooks. Las comprobaciones numéricas del notebook adicional utilizan `pytest` como librería de aserciones.

Para ejecutar el análisis modular desde PowerShell:

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
.venv\Scripts\python.exe -m vial.research all
.venv\Scripts\python.exe -m vial.figures
```

Las simulaciones pueden tardar varios minutos. Para reproducir las cifras publicadas se usan los datos congelados: no es necesario ejecutar la adquisición de otra instantánea.

## Interpretación

En el panel principal, R_E ante retiro estático por intermediación es 0,1791 en Surco y 0,2543 en La Molina. El orden se invierte en uno de cuatro paneles ampliados. Las conclusiones dependen de estrategia, muestra, indicador y borde; no representan tráfico observado ni una superioridad universal.

Datos © OpenStreetMap contributors, ODbL. La bibliografía y el desarrollo científico están en el artículo final.
