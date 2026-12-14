#!/usr/bin/env python3
"""Corre todos los experimentos del artículo con datos reales de Smogon y escribe
resultados/*.json y las tablas LaTeX en articulo/tablas/.

Uso:  python scripts/run_experimentos.py --datos oct1630=data/smogon/2026-10-1630.json [sep1630=...]
El primer conjunto de --datos es la instancia base (octubre, corte 1630).
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time
from itertools import combinations
from pathlib import Path

import numpy as np
import scipy
from scipy import stats

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from champions_opt import (Dex, Params, assign_items, build_instance, build_sheet, enumerate_optimum,  # noqa: E402
                           evaluate_parts, f_team, greedy, load_chaos, simulated_annealing, solve_milp,
                           to_showdown_paste)
from champions_opt.rivales import rival_desde_ancla  # noqa: E402

BASE = dict(n=100, m=50, r=2.0, tau=0.75, beta=0.5, lam=1.0, alpha=0.0, mu=2)
SEMILLAS = list(range(30))
LIM_MILP = 120.0


# ---------------------------------------------------------------- utilidades
def fmt(x, d=3):
    return f"{x:.{d}f}".replace(".", ",") if x is not None else "--"


def esc(s):
    return (s.replace("&", r"\&").replace("%", r"\%").replace("_", r"\_").replace("#", r"\#"))


def tabla(ruta: Path, spec: str, cab: list[str], filas: list[list[str]]):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    lin = [rf"\begin{{tabular}}{{{spec}}}", r"\toprule", " & ".join(cab) + r" \\", r"\midrule"]
    lin += [" & ".join(f) + r" \\" for f in filas]
    lin += [r"\bottomrule", r"\end{tabular}"]
    ruta.write_text("\n".join(lin) + "\n", encoding="utf-8")


def nombres(inst, team):
    return [inst.names[i] for i in team]


def diff(base, otro, names):
    b, o = set(base), set(otro)
    return [names[i] for i in sorted(o - b)], [names[i] for i in sorted(b - o)]


def resolver(inst, tl=LIM_MILP):
    m = solve_milp(inst, time_limit=tl)
    cob, sin = evaluate_parts(inst, m["equipo"])
    return m, cob, sin


def sa_lote(inst, sa_kw, semillas=SEMILLAS):
    rs = [simulated_annealing(inst, seed=s, **sa_kw) for s in semillas]
    return rs


# ---------------------------------------------------------------- experimentos
def e1_validacion(dex, meta, sa_kw, out):
    filas, reg = [], []
    for lam in (0.0, 1.0, 3.0):
        for mu in (1, 2):
            inst = build_instance(dex, meta, Params(**{**BASE, "n": 30, "lam": lam, "mu": mu}))
            bf = enumerate_optimum(inst)
            mi, _, _ = resolver(inst)
            g = greedy(inst)
            sa = sa_lote(inst, sa_kw)
            fs = np.array([s["obj"] for s in sa])
            ok = abs(bf["obj"] - mi["obj"]) < 1e-9
            mismo = bf["equipo"] == mi["equipo"]
            reg.append(dict(lam=lam, mu=mu, bf=bf["obj"], milp=mi["obj"], igual=bool(ok), mismo_equipo=bool(mismo), t_bf=bf["tiempo"],
                            t_milp=mi["tiempo"], greedy=g["obj"], sa_mejor=float(fs.max()), sa_media=float(fs.mean()),
                            sa_optimo=int((fs > bf["obj"] - 1e-9).sum()), factibles=bf["factibles"]))
            filas.append([fmt(lam, 0), str(mu), fmt(bf["obj"], 4), fmt(mi["obj"], 4), r"\checkmark" if ok else "no",
                          fmt(bf["tiempo"], 1), fmt(mi["tiempo"], 2), fmt(g["obj"], 4),
                          f"{int((fs > bf['obj'] - 1e-9).sum())}/{len(fs)}"])
    tabla(out / "tablas/tab_validacion.tex", "rrrrcrrrr",
          [r"$\lambda$", r"$\mu$", "Enum.", "MILP", "Igual", r"$t_{\mathrm{E}}$", r"$t_{\mathrm{M}}$",
           "Voraz", "SA"], filas)
    return reg


def e2_comparacion(dex, meta, sa_kw, out):
    reg, filas = [], []
    for lam in (1.0, 3.0):
        for n in (30, 60, 100, 150, 200, 287):
            inst = build_instance(dex, meta, Params(**{**BASE, "n": n, "lam": lam}))
            mi, cob, sin = resolver(inst)
            g = greedy(inst)
            sa = sa_lote(inst, sa_kw)
            fs = np.array([s["obj"] for s in sa])
            mejor = max(mi["obj"] or 0, g["obj"], fs.max())
            r = dict(n=n, lam=lam, pares=mi["n_pares"], milp=mi["obj"], milp_t=mi["tiempo"], milp_cota=mi["cota"],
                     milp_brecha=mi["brecha"], milp_estado=mi["estado"], milp_equipo=nombres(inst, mi["equipo"]),
                     greedy=g["obj"], greedy_t=g["tiempo"], greedy_equipo=nombres(inst, g["equipo"]),
                     sa_media=float(fs.mean()), sa_std=float(fs.std()), sa_mejor=float(fs.max()), sa_peor=float(fs.min()),
                     sa_t=float(np.mean([s["tiempo"] for s in sa])), sa_valores=[float(x) for x in fs],
                     mejor_conocido=float(mejor), sa_historial=sa[0]["historial"])
            reg.append(r)
            gp = lambda f: 100 * (mejor - f) / mejor
            filas.append([fmt(lam, 0), str(n), str(mi["n_pares"]),
                          fmt(mi["obj"], 4), fmt(mi["tiempo"], 1), (fmt(100 * mi["brecha"], 1) if mi["brecha"] is not None else "--"),
                          fmt(g["obj"], 4), fmt(gp(g["obj"]), 1),
                          fmt(fs.mean(), 4), fmt(fs.std(), 3), fmt(fs.max(), 4), fmt(gp(fs.mean()), 1), fmt(r["sa_t"], 2)])
    tabla(out / "tablas/tab_comparacion.tex", "rrrrrrrrrrrrr",
          [r"$\lambda$", "$n$", r"$|P|$", "MILP $f$", "$t$ (s)", "brecha cert. (\\%)", "Voraz $f$", "dif. (\\%)",
           "SA media", "desv.", "SA mejor", "dif. (\\%)", "$t$ (s)"], filas)
    # pruebas no paramétricas (Derrac et al.)
    A = np.array([[r["milp"] for r in reg], [r["sa_media"] for r in reg], [r["greedy"] for r in reg]])
    fr = stats.friedmanchisquare(*A)
    pruebas = {"friedman": dict(estadistico=float(fr.statistic), p=float(fr.pvalue), k=3, instancias=len(reg))}
    for nombre, a, b in (("SA_vs_voraz", A[1], A[2]), ("MILP_vs_SA", A[0], A[1]), ("MILP_vs_voraz", A[0], A[2])):
        try:
            w = stats.wilcoxon(a, b)
            pruebas[nombre] = dict(estadistico=float(w.statistic), p=float(w.pvalue))
        except ValueError as e:
            pruebas[nombre] = dict(error=str(e))
    return reg, pruebas


def rivales_representativos(dex, meta):
    return {a: rival_desde_ancla(dex, meta, a) for a in ("Sneasler", "Charizard-Mega-Y", "Archaludon")}


def e3_sensibilidad(dex, meta, out, rivales, otros_datos):
    base_inst = build_instance(dex, meta, Params(**BASE))
    base, bc, bs = resolver(base_inst)
    bt = base["equipo"]
    nombres_base = nombres(base_inst, bt)
    reg = {"base": dict(equipo=nombres_base, f=base["obj"], cob=bc, sin=bs, t=base["tiempo"], brecha=base["brecha"])}
    variaciones = [("lam", (0.0, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 3.0)), ("m", (20, 35, 50, 75, 100)), ("r", (1.0, 2.0, 3.0)),
                   ("tau", (0.0, 0.5, 0.6, 0.75, 0.9)), ("beta", (0.25, 0.5, 0.75)), ("mu", (1, 2, 6)),
                   ("n", (30, 60, 100, 150, 200))]
    for par, vals in variaciones:
        reg[par] = []
        for v in vals:
            inst = build_instance(dex, meta, Params(**{**BASE, par: v}))
            m, cob, sin = resolver(inst)
            eq = nombres(inst, m["equipo"])
            ent = sorted(set(eq) - set(nombres_base)); sal = sorted(set(nombres_base) - set(eq))
            reg[par].append(dict(valor=v, equipo=eq, f=m["obj"], cob=cob, sin=sin, t=m["tiempo"], brecha=m["brecha"],
                                 cambios=len(ent), entran=ent, salen=sal))
    # α con rivales
    reg["alpha"] = []
    for ancla, riv in rivales.items():
        for a in (0.0, 0.5, 1.0):
            inst = build_instance(dex, meta, Params(**{**BASE, "alpha": a}), rival=riv) if a > 0 else base_inst
            m, cob, sin = resolver(inst)
            eq = nombres(inst, m["equipo"])
            reg["alpha"].append(dict(ancla=ancla, alpha=a, equipo=eq, f=m["obj"], cob=cob, sin=sin,
                                     cambios=len(set(eq) - set(nombres_base)), rival=[x["species"] for x in riv]))
    # meses / cortes adicionales
    reg["datos"] = []
    for etiqueta, meta2 in otros_datos.items():
        inst = build_instance(dex, meta2, Params(**BASE))
        m, cob, sin = resolver(inst)
        eq = nombres(inst, m["equipo"])
        reg["datos"].append(dict(etiqueta=etiqueta, equipo=eq, f=m["obj"], cambios=len(set(eq) - set(nombres_base)),
                                 batallas=meta2.batallas, corte=meta2.corte))
    # --- tablas
    # λ
    filas = []
    for r in reg["lam"]:
        filas.append([fmt(r["valor"], 2), fmt(r["f"], 4), fmt(r["cob"], 3), fmt(r["sin"] / 15, 3), str(r["cambios"]),
                      esc(", ".join(r["entran"]) or "--")])
    tabla(out / "tablas/tab_sens_lambda.tex", "rrrrrp{3.0cm}",
          [r"$\lambda$", "$f$", "Cob.", "Sin.", "Camb.", "Entran"], filas)
    # α
    filas = []
    for r in reg["alpha"]:
        filas.append([esc(r["ancla"]), fmt(r["alpha"], 1), fmt(r["f"], 4), str(r["cambios"]),
                      esc(", ".join(sorted(set(r["equipo"]) - set(nombres_base))) or "--")])
    tabla(out / "tablas/tab_sens_alpha.tex", "lrrrp{3.6cm}", ["Rival (ancla)", r"$\alpha$", "$f$", "Cambios", "Entran"], filas)
    # otros parámetros: cambios frente a la base
    filas = []
    etiquetas = {"m": "$m$", "r": "$r$", "tau": r"$\tau$", "beta": r"$\beta$", "mu": r"$\mu$", "n": "$n$"}
    for par in ("m", "r", "tau", "beta", "mu", "n"):
        celdas = []
        for r in reg[par]:
            celdas.append(f"{fmt(r['valor'], 2) if par in ('tau', 'beta', 'r') else str(int(r['valor']))}: {r['cambios']}")
        nucleo = set(nombres_base)
        for r in reg[par]:
            nucleo &= set(r["equipo"])
        filas.append([etiquetas[par], "; ".join(celdas), str(len(nucleo))])
    tabla(out / "tablas/tab_sens_otros.tex", "lp{5.1cm}r", ["Par.", "valor: Pokémon que cambian", "Núcleo"], filas)
    return reg, base_inst, base


def e4_reglas(dex, meta, out, base_inst, base):
    inst = base_inst
    reg = {}
    bt = base["equipo"]
    # sin regla de especie
    sin_esp = type(inst)(**{**inst.__dict__, "species": np.arange(inst.n)})
    m1, c1, s1 = resolver(sin_esp)
    # sin límite de megas
    m2, c2, s2 = resolver(inst.with_(mu=6))
    m3, c3, s3 = resolver(inst.with_(mu=1))
    ks = {}
    for K in (5, 6, 7):
        mk, ck, sk = resolver(inst.with_(K=K))
        ks[K] = dict(f=mk["obj"], equipo=nombres(inst, mk["equipo"]), cob=ck, sin=sk)
    # baselines
    top6, usados, megas = [], set(), 0
    for i in range(inst.n):                       # los 6 más usados que cumplen las reglas
        if inst.species[i] in usados or (inst.is_mega[i] and megas >= inst.params.mu):
            continue
        top6.append(i); usados.add(inst.species[i]); megas += int(inst.is_mega[i])
        if len(top6) == 6:
            break
    g = greedy(inst)
    reg = dict(optimo=dict(f=base["obj"], equipo=nombres(inst, bt)),
               sin_especie=dict(f=m1["obj"], equipo=nombres(inst, m1["equipo"]), repite=len(set(inst.species[m1["equipo"]])) < 6),
               sin_megas=dict(f=m2["obj"], equipo=nombres(inst, m2["equipo"])),
               mu1=dict(f=m3["obj"], equipo=nombres(inst, m3["equipo"])), K=ks,
               top6_uso=dict(f=f_team(inst, top6), equipo=nombres(inst, top6)), voraz=dict(f=g["obj"], equipo=nombres(inst, g["equipo"])))
    fb = base["obj"]
    nb = nombres(inst, bt)

    def cam(eq):
        ent = sorted(set(eq) - set(nb)); sal = sorted(set(nb) - set(eq))
        return esc("; ".join([f"entra {x}" for x in ent] + [f"sale {x}" for x in sal])) if (ent or sal) else "igual"
    filas = [["Equipo óptimo (base)", fmt(fb, 4), "--", "--"],
             [r"Sin regla de especie", fmt(m1["obj"], 4), fmt(m1["obj"] - fb, 4), cam(reg["sin_especie"]["equipo"])],
             [r"Sin límite de megas ($\mu=6$)", fmt(m2["obj"], 4), fmt(m2["obj"] - fb, 4), cam(reg["sin_megas"]["equipo"])],
             [r"Una sola mega ($\mu=1$)", fmt(m3["obj"], 4), fmt(m3["obj"] - fb, 4), cam(reg["mu1"]["equipo"])],
             ["5 Pokémon", fmt(ks[5]["f"], 4), fmt(ks[5]["f"] - fb, 4), cam(ks[5]["equipo"])],
             ["7 Pokémon", fmt(ks[7]["f"], 4), fmt(ks[7]["f"] - fb, 4), cam(ks[7]["equipo"])],
             ["Los 6 más usados", fmt(reg["top6_uso"]["f"], 4), fmt(reg["top6_uso"]["f"] - fb, 4), "ver texto"],
             ["Voraz", fmt(g["obj"], 4), fmt(g["obj"] - fb, 4), cam(reg["voraz"]["equipo"])]]
    tabla(out / "tablas/tab_reglas.tex", "lrrp{3.3cm}", ["Variante", "$f$", r"$\Delta f$", "Cambios frente al óptimo"], filas)
    return reg


def e5_rival_y_precios(dex, meta, out, base_inst, base, sens, rivales):
    """Valor del modo counter-rival y precios sombra de las restricciones de cobertura."""
    reg = {"rival": [], "precios": None}
    meta_team = base["equipo"]
    for ancla, riv in rivales.items():
        r_inst = build_instance(dex, meta, Params(**{**BASE, "alpha": 1.0}), rival=riv)
        fila = dict(ancla=ancla, rival=[x["species"] for x in riv])
        equipos = {"meta (α=0)": meta_team}
        for a in sens["alpha"]:
            if a["ancla"] == ancla and a["alpha"] in (0.5, 1.0):
                equipos[f"α={a['alpha']}"] = [base_inst.names.index(x) for x in a["equipo"]]
        for etiqueta, eq in equipos.items():
            cob_r = float(r_inst.omega @ np.minimum(1.0, r_inst.A[eq].sum(axis=0) / r_inst.params.r))
            cob_m = float(base_inst.omega @ np.minimum(1.0, base_inst.A[eq].sum(axis=0) / base_inst.params.r))
            fila[etiqueta] = dict(cob_rival=cob_r, cob_meta=cob_m, equipo=[base_inst.names[i] for i in eq])
        reg["rival"].append(fila)
    filas = []
    etq = {"meta (α=0)": r"meta ($\alpha=0$)", "α=0.5": r"$\alpha=0{,}5$", "α=1.0": r"$\alpha=1$"}
    for f in reg["rival"]:
        for et in ("meta (α=0)", "α=0.5", "α=1.0"):
            if et in f:
                filas.append([esc(f["ancla"]), etq[et], fmt(f[et]["cob_rival"], 3), fmt(f[et]["cob_meta"], 3)])
    tabla(out / "tablas/tab_rival.tex", "llrr", ["Rival (ancla)", "Equipo para", "Cob. rival", "Cob. meta"], filas)
    # precios sombra: para x fijo, π_j = ω_j / r si la amenaza no está saturada
    inst = base_inst
    cov = inst.A[meta_team].sum(axis=0)
    z = np.minimum(1.0, cov / inst.params.r)
    pi = np.where(cov < inst.params.r - 1e-12, inst.omega / inst.params.r, 0.0)
    orden = np.argsort(-pi)[:8]
    reg["precios"] = [dict(amenaza=inst.threat_names[j], omega=float(inst.omega[j]), z=float(z[j]), precio=float(pi[j]),
                           mejor_candidato=inst.names[int(np.argmax(np.where(np.isin(np.arange(inst.n), meta_team) | np.isin(inst.species, inst.species[meta_team]), -1, inst.A[:, j])))])
                      for j in orden]
    reg["saturadas"] = int((z >= 1 - 1e-12).sum()); reg["amenazas"] = int(inst.T)
    filas = [[esc(p["amenaza"]), fmt(p["omega"], 4), fmt(p["z"], 2), fmt(p["precio"], 4), esc(p["mejor_candidato"])] for p in reg["precios"][:6]]
    tabla(out / "tablas/tab_precios.tex", "lrrrl", ["Amenaza", r"$\omega_j$", r"$z_j$", r"$\pi_j$", "Mejor respuesta fuera"], filas)
    return reg


def e6_ficha(dex, meta, out, base_inst, base, res_dir):
    equipo = nombres(base_inst, base["equipo"])
    hoja = build_sheet(dex, meta, equipo)
    it = assign_items(dex, meta, equipo)
    (res_dir / "equipo_base.showdown.txt").write_text(to_showdown_paste(hoja), encoding="utf-8")
    filas = [[esc(h["pokemon"]), esc(h["objeto"]), esc(h["habilidad"]), esc(h["naturaleza"]),
              esc(" / ".join(f"{v} {k}" for k, v in h["stat_points"].items() if v)), esc(", ".join(h["movimientos"]))] for h in hoja]
    tabla(out / "tablas/tab_ficha.tex", "lllllp{3.6cm}", ["Pokémon", "Objeto", "Habilidad", "Nat.", "Stat Points", "Movimientos"], filas)
    return dict(hoja=hoja, costo_regla_objetos=it["costo_regla"], objetos=it["objetos"], favoritos=it["favoritos"])


# ---------------------------------------------------------------- principal
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", nargs="+", required=True, help="etiqueta=ruta.json (el primero es la instancia base)")
    ap.add_argument("--showdown", default=str(RAIZ / "data/showdown_champions.json"))
    ap.add_argument("--piloto", default=str(RAIZ / "resultados/piloto_sa_ronda2.json"))
    ap.add_argument("--solo", default="", help="lista de experimentos separados por coma (e1,e2,e3,e4,e5,e6)")
    a = ap.parse_args()
    out = RAIZ / "articulo"; res = RAIZ / "resultados"
    res.mkdir(exist_ok=True)
    dex = Dex(a.showdown)
    conjuntos = {}
    for par in a.datos:
        et, ruta = par.split("=", 1)
        conjuntos[et] = load_chaos(ruta)
    et_base = next(iter(conjuntos)); meta = conjuntos[et_base]
    otros = {k: v for k, v in conjuntos.items() if k != et_base}
    sa_kw = dict(cooling=0.95, per_level_mult=3, patience=25)
    if Path(a.piloto).exists():
        el = json.loads(Path(a.piloto).read_text())["elegido"]
        sa_kw = dict(cooling=el["enfriamiento"], per_level_mult=el["niveles_por_n"], patience=el["paciencia"])
    mult = sa_kw["per_level_mult"]
    print("SA:", sa_kw, "niveles×n:", mult, flush=True)

    solo = set(filter(None, a.solo.split(",")))
    quiero = lambda k: not solo or k in solo
    todo = {"entorno": dict(python=platform.python_version(), scipy=scipy.__version__, numpy=np.__version__,
                            sistema=platform.platform(), cpu=platform.processor() or platform.machine(),
                            nucleos=os.cpu_count(), showdown_commit=dex.commit,
                            datos={k: dict(metagame=v.metagame, corte=v.corte, batallas=v.batallas, pokemon=len(v.usage)) for k, v in conjuntos.items()},
                            sa=dict(sa_kw, niveles_por_n=mult), lim_milp=LIM_MILP, semillas=len(SEMILLAS), base=BASE)}
    t0 = time.time()
    salida = res / ("experimentos_" + ("_".join(sorted(solo)) or "todo") + ".json")
    guardar = lambda: salida.write_text(json.dumps(todo, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    rivales = rivales_representativos(dex, meta)
    todo["rivales"] = rivales
    if quiero("e1"):
        todo["e1"] = e1_validacion(dex, meta, sa_kw, out); guardar(); print("E1 listo", round(time.time() - t0), "s", flush=True)
    if quiero("e2"):
        todo["e2"], todo["pruebas"] = e2_comparacion(dex, meta, sa_kw, out); guardar(); print("E2 listo", round(time.time() - t0), "s", flush=True)
    base_inst = build_instance(dex, meta, Params(**BASE))
    if quiero("e3") or quiero("e4") or quiero("e5") or quiero("e6"):
        sens, base_inst, base = e3_sensibilidad(dex, meta, out, rivales, otros)
        todo["e3"] = sens; guardar(); print("E3 listo", round(time.time() - t0), "s", flush=True)
        todo["e4"] = e4_reglas(dex, meta, out, base_inst, base); print("E4 listo", flush=True)
        todo["e5"] = e5_rival_y_precios(dex, meta, out, base_inst, base, sens, rivales); print("E5 listo", flush=True)
        todo["e6"] = e6_ficha(dex, meta, out, base_inst, base, res); print("E6 listo", flush=True)
    guardar()
    print("TODO LISTO en", round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main()
