"""Heurística voraz (línea base): seis veces agrega el candidato factible que más sube f."""
from __future__ import annotations

import time

import numpy as np

from .objective import is_feasible
from .params import Instance


def greedy(inst: Instance) -> dict:
    p = inst.params
    t0 = time.perf_counter()
    A, S, omega = inst.A, inst.S, inst.omega
    inv_r, lam_c = 1.0 / p.r, p.lam / p.syn_norm
    team = list(inst.fixed)
    cov = A[team].sum(axis=0) if team else np.zeros(inst.T)
    syn = sum(S[i, k] for a, i in enumerate(team) for k in team[a + 1:])
    while len(team) < p.K:
        mejor, mejor_f = None, -np.inf
        for v in range(inst.n):
            if v in team or v in inst.excluded:
                continue
            if not is_feasible(inst, team + [v], completo=False):
                continue
            f_v = float(omega @ np.minimum(1.0, (cov + A[v]) * inv_r)) \
                + lam_c * (syn + S[v, team].sum())
            # desempate: mayor uso (los candidatos ya vienen ordenados por uso)
            if f_v > mejor_f + 1e-12:
                mejor, mejor_f = v, f_v
        if mejor is None:
            raise RuntimeError("el voraz no encontró un candidato factible")
        syn += S[mejor, team].sum()
        cov = cov + A[mejor]
        team.append(mejor)
    return {"equipo": sorted(team), "obj": mejor_f, "tiempo": time.perf_counter() - t0}
