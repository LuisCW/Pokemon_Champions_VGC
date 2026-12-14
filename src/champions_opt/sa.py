"""Recocido simulado con vecindario de intercambio (sección 7 de la formulación)."""
from __future__ import annotations

import math
import time

import numpy as np

from .objective import is_feasible
from .params import Instance


def _random_feasible(inst: Instance, rng: np.random.Generator) -> list[int]:
    p = inst.params
    team: list[int] = list(inst.fixed)
    for i in rng.permutation(inst.n):
        i = int(i)
        if len(team) == p.K:
            break
        if i in team or i in inst.excluded:
            continue
        cand = team + [i]
        if is_feasible(inst, cand, completo=False):
            team = cand
    if len(team) != p.K:
        raise RuntimeError("no se encontró un equipo factible inicial")
    return team


def simulated_annealing(inst: Instance, seed: int = 0, cooling: float = 0.95,
                        per_level: int | None = None, per_level_mult: float | None = None, accept0: float = 0.8,
                        t_min_ratio: float = 1e-3, patience: int = 25,
                        time_limit: float = 60.0, start: list[int] | None = None) -> dict:
    p = inst.params
    rng = np.random.default_rng(seed)
    A, S, omega = inst.A, inst.S, inst.omega
    inv_r, lam_c = 1.0 / p.r, p.lam / p.syn_norm
    per_level = per_level or int((per_level_mult or 1) * inst.n)
    fijos = set(inst.fixed)
    t_ini = time.perf_counter()

    team = list(start) if start is not None else _random_feasible(inst, rng)
    cov = A[team].sum(axis=0)
    syn = sum(S[i, k] for a, i in enumerate(team) for k in team[a + 1:])
    f = float(omega @ np.minimum(1.0, cov * inv_r)) + lam_c * syn
    best_f, best_team = f, list(team)

    mega_cnt = int(inst.is_mega[team].sum())
    especies = {int(inst.species[i]) for i in team}

    def propose():
        """Intercambio factible: devuelve (posición, entra) o None."""
        for _ in range(60):
            pos = int(rng.integers(p.K))
            u = team[pos]
            if u in fijos:
                continue
            v = int(rng.integers(inst.n))
            if v in team or v in inst.excluded:
                continue
            sp_v = int(inst.species[v])
            if sp_v in especies and sp_v != int(inst.species[u]):
                continue
            if mega_cnt - int(inst.is_mega[u]) + int(inst.is_mega[v]) > p.mu:
                continue
            return pos, v
        return None

    def delta(pos, v):
        u = team[pos]
        cov_new = cov - A[u] + A[v]
        otros = [k for k in team if k != u]
        syn_new = syn - S[u, otros].sum() + S[v, otros].sum()
        f_new = float(omega @ np.minimum(1.0, cov_new * inv_r)) + lam_c * syn_new
        return f_new, cov_new, syn_new

    # temperatura inicial: aceptar ≈ accept0 de los empeoramientos
    negs = []
    for _ in range(300):
        mv = propose()
        if mv is None:
            break
        f_new, _, _ = delta(*mv)
        if f_new < f:
            negs.append(f - f_new)
    T0 = (np.mean(negs) / -math.log(accept0)) if negs else 1e-3
    T, T_min = T0, T0 * t_min_ratio

    niveles = sin_mejora = it = aceptados = 0
    mejor_hist = [best_f]
    while T > T_min and sin_mejora < patience and time.perf_counter() - t_ini < time_limit:
        mejoro = False
        for _ in range(per_level):
            mv = propose()
            if mv is None:
                break
            pos, v = mv
            f_new, cov_new, syn_new = delta(pos, v)
            it += 1
            d = f_new - f
            if d >= 0 or rng.random() < math.exp(d / T):
                u = team[pos]
                mega_cnt += int(inst.is_mega[v]) - int(inst.is_mega[u])
                especies.discard(int(inst.species[u])); especies.add(int(inst.species[v]))
                team[pos] = v
                cov, syn, f = cov_new, syn_new, f_new
                aceptados += 1
                if f > best_f + 1e-12:
                    best_f, best_team, mejoro = f, list(team), True
        sin_mejora = 0 if mejoro else sin_mejora + 1
        mejor_hist.append(best_f)
        T *= cooling
        niveles += 1

    return {"equipo": sorted(best_team), "obj": best_f, "tiempo": time.perf_counter() - t_ini,
            "iteraciones": it, "niveles": niveles, "T0": T0, "aceptados": aceptados,
            "historial": mejor_hist, "semilla": seed}
