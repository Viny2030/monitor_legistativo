"""Sin datos reales, scrapers/asistencia.py no puede generar asistencia."""
import importlib.util
from pathlib import Path

import pytest

RUTA = Path(__file__).resolve().parents[1] / "scrapers" / "asistencia.py"


@pytest.fixture
def asistencia(tmp_path, monkeypatch):
    # se carga por ruta: importar el paquete scrapers arrastra módulos con red
    spec = importlib.util.spec_from_file_location("asistencia_bajo_prueba", RUTA)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    (tmp_path / "nomina_diputados.csv").write_text("Nombre,Distrito,Bloque\nX,SALTA,B\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(modulo.time, "sleep", lambda s: None)
    return modulo


@pytest.mark.parametrize("sesiones", [[], [{"fecha": "01/03/2026", "url": "/s"}]])
def test_sin_datos_no_genera_archivo(asistencia, monkeypatch, sesiones):
    monkeypatch.setattr(asistencia, "obtener_sesiones_anteriores", lambda: sesiones)
    monkeypatch.setattr(asistencia, "scrape_asistencia_sesion", lambda url: [])
    asistencia.main()
    assert not Path(asistencia.OUT_CSV).exists()


def test_con_datos_reales_calcula(asistencia, monkeypatch):
    monkeypatch.setattr(asistencia, "obtener_sesiones_anteriores", lambda: [{"url": "/1"}, {"url": "/2"}])
    monkeypatch.setattr(asistencia, "scrape_asistencia_sesion",
                        lambda url: [{"nombre": "A", "presente": 1}, {"nombre": "B", "presente": int(url == "/1")}])
    asistencia.main()
    filas = Path(asistencia.OUT_CSV).read_text(encoding="utf-8").splitlines()
    assert filas[1:] == ["A,2,2,1.0", "B,1,2,0.5"]


def test_el_modulo_no_usa_azar():
    codigo = RUTA.read_text(encoding="utf-8")
    assert "random" not in codigo and "hashlib" not in codigo
