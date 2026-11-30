# Robustez vial de Santiago de Surco y La Molina

Proyecto final de **Complex Networks · UPC · 2026-2**. Análisis de conectividad, eficiencia por distancia y acceso potencial a equipamientos ante fallas aleatorias y retiros dirigidos.

## Notebook para revisar los cálculos y resultados

**[TF_Calculos_y_Resultados.ipynb](TF_Calculos_y_Resultados.ipynb)** contiene las clases, fórmulas implementadas, muestreo, centralidades, simulaciones, sensibilidad, pruebas y gráficos en sus propias celdas, junto con las salidas de ejecución. No importa el código de `src/vial` ni genera LaTeX. Requiere las librerías, datos y resultados del repositorio.

[Proyecto_Final_Reproducible.ipynb](Proyecto_Final_Reproducible.ipynb) ejecuta el flujo mediante módulos de `src/vial`. Contiene la secuencia de auditoría, centralidades, simulaciones, sensibilidad, validación y gráficos. Ambos usan la misma instantánea y algoritmos. En las centralidades se declara explícitamente la reutilización de CSV existentes; el notebook adicional permite desactivarla.

## Entregables

El artículo científico y la presentación se entregan por separado. Este repositorio reúne los materiales computacionales:

- `data/raw/`: cuatro grafos del TF, límites, equipamientos, consultas y manifiesto.
- `data/tp_original/`: antecedentes del parcial para trazabilidad; no se ejecuta su notebook en el análisis final.
- `results/`: tablas, paneles y figuras del análisis.
- `src/vial/`: implementaciones modulares de métricas y experimentos; `tests/`: pruebas.
- `requirements.txt` y `requirements.lock.txt`: entorno reproducible con Python 3.11.

## Ejecución

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pip install pytest jupyter
```

Abrir el notebook desde la carpeta del proyecto y ejecutar las celdas en orden. Las simulaciones pueden tardar varios minutos. No redescargar OSM para reproducir las cifras entregadas.

Pruebas: `./run.ps1 test`. Análisis modular: `./run.ps1 all`. Explorador local: `./run.ps1 app`.

## Interpretación

En el panel principal, R_E ante retiro estático por intermediación es 0,1791 en Surco y 0,2543 en La Molina. El orden se invierte en uno de cuatro paneles ampliados. Las conclusiones dependen de estrategia, muestra, indicador y borde; no representan tráfico observado ni una superioridad universal.

Datos © OpenStreetMap contributors, ODbL. La bibliografía y los detalles metodológicos están en el artículo.
