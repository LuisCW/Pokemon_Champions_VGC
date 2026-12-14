"""Pruebas del código. Con datos sintéticos pequeños se comprueba que el MILP coincide con la enumeración
y que las heurísticas devuelven equipos factibles. Si existe el archivo de Smogon (variable SMOGON_JSON)
también se valida sobre datos reales.

    pytest -q            (desde la raíz del proyecto)
"""
import os
import sys
from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from champions_opt import (Dex, Params, build_instance, enumerate_optimum, evaluate_parts, f_team, greedy,  # noqa: E402
                           load_chaos, simulated_annealing, solve_milp, to_showdown_paste, build_sheet, assign_items)
from champions_opt.objective import is_feasible  # noqa: E402
from champions_opt.params import Instance  # noqa: E402
from champions_opt.rivales import parse_paste, rival_desde_ancla  # noqa: E402


def instancia_sintetica(n=14, T=9, seed=0, K=6, mu=2, lam=1.0):
    rng = np.random.default_rng(seed)
    A = np.where(rng.random((n, T)) > 0.55, rng.uniform(0.75, 1.0, (n, T)), 0.0)
    S = np.triu(rng.random((n, n)) * (rng.random((n, n)) > 0.5), 1)
    S = S + S.T
    species = np.arange(n)
    species[1] = species[0]                      # un par de la misma especie
    species[5] = species[4]
    p = Params(n=n, K=K, mu=mu, lam=lam, r=2.0)
    return Instance(params=p, names=[f"P{i}" for i in range(n)], species=species,
                    is_mega=np.array([i in (0, 2, 4, 7) for i in range(n)]), usage=np.ones(n) / n,
                    threat_names=[f"T{j}" for j in range(T)], threat_kind=["meta"] * T,
                    omega=np.full(T, 1.0 / T), A=A, A_raw=A.copy(), S=S)


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("lam", [0.0, 1.0, 4.0])
def test_milp_igual_a_enumeracion(seed, lam):
    inst = instancia_sintetica(seed=seed, lam=lam)
    bf = enumerate_optimum(inst)
    mi = solve_milp(inst, time_limit=30)
    assert mi["estado"] == 0
    assert mi["obj"] == pytest.approx(bf["obj"], abs=1e-9)
    assert is_feasible(inst, mi["equipo"])


@pytest.mark.parametrize("seed", range(4))
def test_heuristicas_factibles_y_no_superan_el_optimo(seed):
    inst = instancia_sintetica(seed=seed)
    opt = enumerate_optimum(inst)["obj"]
    g = greedy(inst)
    assert is_feasible(inst, g["equipo"]) and g["obj"] <= opt + 1e-9
    assert g["obj"] == pytest.approx(f_team(inst, g["equipo"]))
    for s in range(5):
        sa = simulated_annealing(inst, seed=s)
        assert is_feasible(inst, sa["equipo"]) and sa["obj"] <= opt + 1e-9
        assert sa["obj"] == pytest.approx(f_team(inst, sa["equipo"]))   # la evaluación incremental no se desvía


def test_restricciones_opcionales_fijos_y_excluidos():
    inst = instancia_sintetica(seed=2)
    inst.fixed = (3,)
    inst.excluded = (6, 8)
    mi = solve_milp(inst, time_limit=30)
    assert 3 in mi["equipo"] and not {6, 8} & set(mi["equipo"])
    sa = simulated_annealing(inst, seed=1)
    assert 3 in sa["equipo"] and not {6, 8} & set(sa["equipo"])


def test_limite_de_megas_y_especie():
    inst = instancia_sintetica(seed=3, mu=1)
    mi = solve_milp(inst, time_limit=30)
    assert inst.is_mega[mi["equipo"]].sum() <= 1
    assert len(set(inst.species[mi["equipo"]])) == 6


# ---------------------------------------------------------------- datos reales
RUTA_SMOGON = os.environ.get("SMOGON_JSON", "")
RUTA_DEX = RAIZ / "data/showdown_champions.json"
real = pytest.mark.skipif(not (RUTA_SMOGON and Path(RUTA_SMOGON).exists() and RUTA_DEX.exists()),
                          reason="defina SMOGON_JSON con el archivo chaos de Smogon")


@real
def test_datos_reales_parametros_en_rango():
    dex, meta = Dex(RUTA_DEX), load_chaos(RUTA_SMOGON)
    assert abs(sum(meta.usage.values()) - 6) < 0.05                       # 6 Pokémon por equipo
    inst = build_instance(dex, meta, Params(n=60, m=40))
    assert inst.A.min() >= 0 and inst.A.max() <= 1 + 1e-9
    assert inst.S.min() >= 0 and inst.S.max() == pytest.approx(1.0)
    assert np.allclose(inst.S, inst.S.T) and inst.omega.sum() == pytest.approx(1.0)
    assert inst.diag["movimientos_desconocidos"] == []


@real
def test_datos_reales_milp_igual_a_enumeracion_n30():
    dex, meta = Dex(RUTA_DEX), load_chaos(RUTA_SMOGON)
    inst = build_instance(dex, meta, Params(n=30, m=50))
    bf, mi = enumerate_optimum(inst), solve_milp(inst, time_limit=60)
    assert mi["obj"] == pytest.approx(bf["obj"], abs=1e-9) and mi["equipo"] == bf["equipo"]


@real
def test_datos_reales_modo_rival_y_ficha():
    dex, meta = Dex(RUTA_DEX), load_chaos(RUTA_SMOGON)
    riv = rival_desde_ancla(dex, meta, "Incineroar")
    assert len(riv) == 6 and len({dex.sp(x["species"])["num"] for x in riv}) == 6
    inst = build_instance(dex, meta, Params(n=60, m=30, alpha=1.0), rival=riv)
    assert inst.T == 6 and inst.omega.sum() == pytest.approx(1.0)
    mi = solve_milp(inst, time_limit=60)
    equipo = [inst.names[i] for i in mi["equipo"]]
    it = assign_items(dex, meta, equipo)
    assert len(set(it["objetos"].values())) == 6                              # Item Clause
    paste = to_showdown_paste(build_sheet(dex, meta, equipo))
    assert paste.count("Level: 50") == 6
    assert len(parse_paste(paste, dex)) == 6                                  # el paste se puede releer
