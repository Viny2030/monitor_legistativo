"""
La nómina llega en UTF-8 aunque el servidor declare ISO-8859-1. Leerla con la
codificación de la cabecera guardaba 'UNIÃ“N POR LA PATRIA' y dejaba sin bloque
a 97 diputados en la red de votos. No hace requests reales.
"""
import json
import os
import re

import pytest
import requests

import scraper_pipeline as sp

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 'Ã' o 'Â' seguidas de un byte de continuación leído como Latin-1
ROTO = re.compile("[\u00c2\u00c3][\u0080-\u00bf]")
PAGINA = """<html><head>{meta}</head><body><table>
<tr><th>Foto</th><th>Nombre</th><th>Distrito</th><th>Bloque</th></tr>
<tr><td></td><td>Almirón, Lisandro</td><td>Córdoba</td><td>UNIÓN POR LA PATRIA</td></tr>
</table></body></html>"""


@pytest.mark.parametrize("codificacion,meta", [("utf-8", ""), ("iso-8859-1", '<meta charset="iso-8859-1">')])
def test_la_nomina_conserva_los_acentos(monkeypatch, codificacion, meta):
    def falso_get(*args, **kwargs):
        r = requests.Response()
        r.status_code = 200
        r._content = PAGINA.format(meta=meta).encode(codificacion)
        r.encoding = "iso-8859-1"  # lo que requests deduce de la cabecera
        return r

    monkeypatch.setattr(sp.requests, "get", falso_get)
    d = sp.scrape_nomina()[0]
    assert (d["nombre"], d["distrito"], d["bloque"]) == ("Almirón, Lisandro", "Córdoba", "UNIÓN POR LA PATRIA")


@pytest.mark.parametrize("archivo", ["data/diputados.json", "data/.snapshot_anterior.json"])
def test_los_datos_publicados_no_tienen_texto_roto(archivo):
    with open(os.path.join(RAIZ, archivo), encoding="utf-8") as f:
        texto = json.dumps(json.load(f), ensure_ascii=False)
    assert not ROTO.findall(texto)
