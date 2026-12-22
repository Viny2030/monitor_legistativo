"""Sin rutas relativas a otro sitio (dan 404) ni DOI que no existen en doi.org."""
import re
from pathlib import Path

PAGINAS = list((Path(__file__).parent.parent / "dashboard").glob("*.html"))
INEXISTENTES = ("10.1111/j.1939-9162.2002.tb00493.x", "10.1177/10659129211009634")


def test_ningun_enlace_relativo_al_sitio_del_senado():
    for p in PAGINAS:
        assert not re.findall(r'href="\.\./monitor_legistativo_senadores[^"]*"', p.read_text(encoding="utf-8")), p.name


def test_ningun_doi_inexistente():
    for p in PAGINAS:
        texto = p.read_text(encoding="utf-8")
        assert not any(d in texto for d in INEXISTENTES), p.name
