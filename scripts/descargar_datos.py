#!/usr/bin/env python3
"""Descarga las estadísticas «chaos» de Smogon para el Reglamento M-C.

NOTA: este script NO se ejecutó en el entorno donde se hizo el proyecto (sin acceso a la red). Los JSON que usa el
artículo ya están en data/smogon/ (descargados a mano desde el navegador). Si Smogon cambia las rutas, busque el archivo
en https://www.smogon.com/stats/<AAAA-MM>/chaos/ (formato gen9championsvgc2026regmc, corte 1630).

Uso: python scripts/descargar_datos.py 2026-10 1630
"""
import sys
import urllib.request
from pathlib import Path

mes, corte = (sys.argv[1], sys.argv[2]) if len(sys.argv) == 3 else ("2026-10", "1630")
url = f"https://www.smogon.com/stats/{mes}/chaos/gen9championsvgc2026regmc-{corte}.json"
destino = Path(__file__).resolve().parents[1] / "data/smogon" / f"{mes}-{corte}.json"
destino.parent.mkdir(parents=True, exist_ok=True)
print("Descargando", url)
with urllib.request.urlopen(url, timeout=120) as r:
    destino.write_bytes(r.read())
print("Guardado en", destino)
