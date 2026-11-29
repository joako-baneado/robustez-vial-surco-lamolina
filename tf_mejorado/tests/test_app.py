from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_explorer_loads_and_calculates_a_real_cut():
    root=Path(__file__).resolve().parents[1]
    if not (root/'results'/'validation.json').exists():
        import pytest
        pytest.skip('Prueba de integración requiere la instantánea científica validada.')
    app=AppTest.from_file(str(root/'app.py'),default_timeout=120).run()
    assert not app.exception
    assert any('corta una vía' in title.value for title in app.title)
    calculate=next(button for button in app.button if button.label=='Calcular impacto')
    calculate.click().run(timeout=120)
    assert not app.exception
    assert any(metric.label=='Eficiencia conservada' for metric in app.metric)
    # Physical closure uses exactly the same model and retains a valid UI state.
    radio=next(widget for widget in app.radio if widget.label=='Elemento a cerrar')
    radio.set_value('Tramo físico').run(timeout=120)
    calculate=next(button for button in app.button if button.label=='Calcular impacto')
    calculate.click().run(timeout=120)
    assert not app.exception
    assert any(metric.label=='Conexiones OD conservadas' for metric in app.metric)
