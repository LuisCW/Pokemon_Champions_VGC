#!/usr/bin/env python3
"""Fuerza de la linealización: cota de la relajación lineal de (P) frente al óptimo (o al mejor valor
conocido) en las instancias de la comparación de métodos. Escribe resultados/relajacion_lp.json y
articulo/tablas/tab_relajacion.tex.

Uso: python scripts/relajacion_lp.py data/smogon/2026-10-1630.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from champions_opt import Dex, Params, build_instance, load_chaos, solve_milp  # noqa: E402

BASE = dict(n=100, m=50, r=2.0, tau=0.75, beta=0.5, lam=1.0, alpha=0.0, mu=2)


def main(ruta_meta: str):
    dex = Dex(RAIZ / "data/showdown_champions.json")
    meta = load_chaos(ruta_meta)
    comp = json.loads((RAIZ / "resultados/experimentos_e1_e2.json").read_text(encoding="utf-8"))["e2"]
    mejor = {(r["lam"], r["n"]): r["mejor_conocido"] for r in comp}
    filas, reg = [], []
    for lam in (1.0, 3.0):
        for n in (30, 60, 100, 150, 200, 287):
            inst = build_instance(dex, meta, Params(**{**BASE, "n": n, "lam": lam}))
            lp = solve_milp(inst, relajar=True, time_limit=600)
            fb = mejor[(lam, n)]
            frac = int(np.sum((lp["x_frac"] > 1e-6) & (lp["x_frac"] < 1 - 1e-6)))
            brecha = (lp["cota_lp"] - fb) / fb
            reg.append(dict(lam=lam, n=n, cota_lp=lp["cota_lp"], mejor=fb, brecha_raiz=brecha,
                            x_fraccionarias=frac, t_lp=lp["tiempo"]))
            print(f"lam={lam} n={n}: LP={lp['cota_lp']:.4f} mejor={fb:.4f} brecha={100*brecha:.1f}% "
                  f"frac={frac} t={lp['tiempo']:.1f}s", flush=True)
    (RAIZ / "resultados/relajacion_lp.json").write_text(json.dumps(reg, indent=1), encoding="utf-8")
    return reg


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(RAIZ / "data/smogon/2026-10-1630.json"))
