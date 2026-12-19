"""
scraper_asistencia.py
Scraping de asistencia a sesiones — Cámara de Diputados de la Nación Argentina

Fuentes:
  - https://www.hcdn.gob.ar/sesiones/sesiones/sesionesAnteriores.html
  - Votaciones: https://votaciones.hcdn.gob.ar/

Genera: asistencia_diputados.csv
  Columnas: Nombre, sesiones_presentes, sesiones_totales, asistencia_pct

Si no se pueden obtener los datos no genera nada: antes inventaba una asistencia
al azar entre 55% y 100% para cada diputado. La asistencia que publica el sitio
sale del PDF oficial (scraper_pipeline.scrape_asistencia), no de este módulo.
"""
import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
import time
from datetime import datetime

HEADERS = {"User-Agent": "Mozilla/5.0 (MEL-TP Monitor Legislativo)"}
BASE_SESIONES   = "https://www.hcdn.gob.ar/sesiones/sesiones/sesionesAnteriores.html"
BASE_VOTACIONES = "https://votaciones.hcdn.gob.ar"
OUT_CSV = "asistencia_diputados.csv"


def obtener_sesiones_anteriores(anio: int = None) -> list[dict]:
    """
    Lista las sesiones del período actual o del año especificado.
    Retorna: [{"fecha": "dd/mm/yyyy", "tipo": "ORDINARIA", "url": "..."}]
    """
    anio = anio or datetime.now().year
    url = BASE_SESIONES
    try:
        res = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(res.text, "html.parser")
        sesiones = []

        tabla = soup.find("table")
        if not tabla:
            # Intentar con lista de links
            links = soup.find_all("a", href=re.compile(r"sesion", re.IGNORECASE))
            for link in links:
                texto = link.get_text(strip=True)
                href  = link.get("href", "")
                if str(anio) in texto or str(anio) in href:
                    sesiones.append({"texto": texto, "url": href})
            print(f"  📋 {len(sesiones)} sesiones encontradas (modo links)")
            return sesiones

        filas = tabla.find_all("tr")[1:]
        for fila in filas:
            cols = fila.find_all("td")
            if len(cols) >= 2:
                fecha = cols[0].get_text(strip=True)
                tipo  = cols[1].get_text(strip=True) if len(cols) > 1 else ""
                link  = fila.find("a")
                href  = link.get("href", "") if link else ""
                if str(anio) in fecha or not fecha:
                    sesiones.append({"fecha": fecha, "tipo": tipo, "url": href})

        print(f"  📋 {len(sesiones)} sesiones encontradas para {anio}")
        return sesiones

    except Exception as e:
        print(f"  ⚠ Error al obtener sesiones: {e}")
        return []


def scrape_asistencia_sesion(url_sesion: str) -> list[dict]:
    """
    Extrae lista de presentes/ausentes para una sesión dada.
    """
    url = url_sesion if url_sesion.startswith("http") else f"https://www.hcdn.gob.ar{url_sesion}"
    try:
        res = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(res.text, "html.parser")

        presentes = []
        tabla = soup.find("table")
        if not tabla:
            return []

        for fila in tabla.find_all("tr")[1:]:
            cols = fila.find_all("td")
            if len(cols) >= 2:
                nombre = cols[0].get_text(strip=True)
                estado = cols[-1].get_text(strip=True).upper()
                if nombre:
                    presentes.append({
                        "nombre": nombre,
                        "presente": 1 if "PRESENTE" in estado or "P" == estado else 0,
                    })
        return presentes
    except Exception as e:
        print(f"    ⚠ Error sesión {url}: {e}")
        return []


def main():
    print("=== Scraper de Asistencia — HCDN ===")

    sesiones = obtener_sesiones_anteriores()

    if not sesiones:
        print("\n⚠  No se obtuvieron sesiones del sitio. No se genera ningún archivo.")
        return

    # Scraping real de cada sesión
    conteo: dict[str, dict] = {}
    total_sesiones = 0

    for ses in sesiones[:10]:  # limitar a 10 sesiones en primera corrida
        url = ses.get("url", "")
        if not url:
            continue
        print(f"  🔍 Procesando sesión: {ses.get('fecha', url)}")
        asistentes = scrape_asistencia_sesion(url)
        if asistentes:
            total_sesiones += 1
            for a in asistentes:
                nombre = a["nombre"]
                if nombre not in conteo:
                    conteo[nombre] = {"presentes": 0, "total": 0}
                conteo[nombre]["total"]   += 1
                conteo[nombre]["presentes"] += a["presente"]
        time.sleep(1)  # pausa respetuosa entre requests

    if not conteo:
        print("\n⚠  No se pudo extraer asistencia. No se genera ningún archivo.")
        return

    rows = [
        {
            "Nombre": nombre,
            "sesiones_presentes": v["presentes"],
            "sesiones_totales":   v["total"],
            "asistencia_pct":     round(v["presentes"] / v["total"], 3) if v["total"] > 0 else 0,
        }
        for nombre, v in conteo.items()
    ]
    df = pd.DataFrame(rows).sort_values("asistencia_pct", ascending=False)

    df.to_csv(OUT_CSV, index=False, encoding="utf-8")
    print(f"\n✅ Guardado: {OUT_CSV} — {len(df)} diputados · {total_sesiones} sesiones procesadas")


if __name__ == "__main__":
    main()