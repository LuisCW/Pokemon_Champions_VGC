"""Prueba piloto para fijar los parámetros del recocido simulado.

Se calibra en instancias distintas de las del experimento (otros n, m, λ, r, τ, μ, β) para no
ajustar los parámetros a las instancias donde luego se compara. Los valores elegidos quedan fijos.
"""
import itertools, json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from champions_opt import Dex, load_chaos, Params, build_instance, simulated_annealing, greedy, solve_milp

ruta_meta = sys.argv[1]
dex = Dex("data/showdown_champions.json"); meta = load_chaos(ruta_meta)
PILOTO = [dict(n=120, m=30, lam=0.7, r=2.0, tau=0.75, mu=2, beta=0.5),
          dict(n=200, m=40, lam=1.5, r=2.0, tau=0.70, mu=1, beta=0.5),
          dict(n=250, m=60, lam=2.5, r=1.5, tau=0.75, mu=2, beta=0.4)]
GRID = list(itertools.product([0.90, 0.95, 0.98], [1, 3], [25, 60]))   # ronda 1: enfriamiento, niveles×n, paciencia
SALIDA = "resultados/piloto_sa_ronda1.json"
if len(sys.argv) > 2 and sys.argv[2] == "ronda2":                        # ronda 2: refina cerca del mejor de la ronda 1
    GRID = list(itertools.product([0.95, 0.97], [3, 6, 10], [25]))
    SALIDA = "resultados/piloto_sa_ronda2.json"
SEMILLAS = range(10)
res = {"instancias": [], "grid": {}}
refs = []
for P in PILOTO:
    inst = build_instance(dex, meta, Params(**P))
    ref = max(greedy(inst)["obj"], solve_milp(inst, time_limit=30)["obj"] or 0)
    runs = {}
    for cool, mult, pat in GRID:
        r = [simulated_annealing(inst, seed=s, cooling=cool, per_level=mult * inst.n, patience=pat) for s in SEMILLAS]
        runs[(cool, mult, pat)] = ([x["obj"] for x in r], float(np.mean([x["tiempo"] for x in r])))
        ref = max(ref, max(runs[(cool, mult, pat)][0]))
    refs.append((inst, runs, ref))
    print("instancia", P, "mejor conocido", round(ref, 5), flush=True)
print("\nenfr  niv×n pac | brecha media %  peor %  | tiempo s")
filas = []
for g in GRID:
    brechas = np.concatenate([[(ref - f) / ref * 100 for f in runs[g][0]] for _, runs, ref in refs])
    t = np.mean([runs[g][1] for _, runs, _ in refs])
    filas.append((g, brechas.mean(), brechas.max(), t))
    print(f"{g[0]:.2f}  {g[1]:>4}  {g[2]:>3} | {brechas.mean():8.3f} {brechas.max():8.3f} | {t:7.2f}", flush=True)
mejor = min(filas, key=lambda x: (round(x[1], 2), x[3]))
print("\nELEGIDO:", mejor)
Path("resultados").mkdir(exist_ok=True)
json.dump({"grid": [dict(enfriamiento=g[0], niveles_por_n=g[1], paciencia=g[2], brecha_media=b, brecha_peor=w, tiempo=t)
                    for g, b, w, t in filas], "elegido": dict(enfriamiento=mejor[0][0], niveles_por_n=mejor[0][1], paciencia=mejor[0][2])},
          open(SALIDA, "w"), indent=1)
