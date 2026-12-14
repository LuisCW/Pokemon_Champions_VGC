"""Modelo exacto: programa lineal entero mixto de la sección 5, resuelto con HiGHS.

Variables: xᵢ binarias; yᵢₖ y zⱼ continuas en [0, 1] (basta, porque sᵢₖ ≥ 0 y se maximiza).
Se usa scipy.optimize.milp, que llama a HiGHS. Es el mismo modelo que se escribiría con PuLP.
"""
from __future__ import annotations

import time

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix, vstack

from .objective import f_team
from .params import Instance


def solve_milp(inst: Instance, time_limit: float = 600.0, rel_gap: float = 1e-6,
               mip_focus: bool = False, relajar: bool = False) -> dict:
    """Resuelve (P). Con ``relajar=True`` resuelve la relajación lineal (xᵢ ∈ [0, 1]) y devuelve
    su valor como cota superior en ``cota_lp``; sirve para medir la fuerza de la formulación."""
    p = inst.params
    n, T = inst.n, inst.T
    iu, ku = np.nonzero(np.triu(inst.S, 1) > 0)        # pares con sinergia positiva
    P = len(iu)
    nv = n + P + T                                      # x | y | z
    cx, cy, cz = slice(0, n), slice(n, n + P), slice(n + P, nv)

    c = np.zeros(nv)
    c[cy] = -(p.lam / p.syn_norm) * inst.S[iu, ku]
    c[cz] = -inst.omega

    filas, cols, vals, lo, hi = [], [], [], [], []
    r_i = 0

    def add(fila_cols, fila_vals, l, h):
        nonlocal r_i
        filas.extend([r_i] * len(fila_cols)); cols.extend(fila_cols); vals.extend(fila_vals)
        lo.append(l); hi.append(h); r_i += 1

    # (1) exactamente K Pokémon
    add(list(range(n)), [1.0] * n, p.K, p.K)
    # (2) regla de especie
    for e in np.unique(inst.species):
        grupo = np.nonzero(inst.species == e)[0]
        if len(grupo) > 1:
            add(list(grupo), [1.0] * len(grupo), -np.inf, 1.0)
    # (3) a lo sumo μ megas
    megas = np.nonzero(inst.is_mega)[0]
    if len(megas):
        add(list(megas), [1.0] * len(megas), -np.inf, float(p.mu))
    # (4) cobertura: r·zⱼ − Σᵢ aᵢⱼ xᵢ ≤ 0
    for j in range(T):
        nz = np.nonzero(inst.A[:, j] > 0)[0]
        add(list(nz) + [n + P + j], [-inst.A[i, j] for i in nz] + [p.r], -np.inf, 0.0)
    # (5) yᵢₖ ≤ xᵢ,  yᵢₖ ≤ xₖ
    for q in range(P):
        add([n + q, int(iu[q])], [1.0, -1.0], -np.inf, 0.0)
        add([n + q, int(ku[q])], [1.0, -1.0], -np.inf, 0.0)

    Amat = coo_matrix((vals, (filas, cols)), shape=(r_i, nv)).tocsr()
    lb, ub = np.zeros(nv), np.ones(nv)
    for i in inst.fixed:
        lb[i] = 1.0
    for i in inst.excluded:
        ub[i] = 0.0
    integrality = np.zeros(nv)
    if not relajar:
        integrality[cx] = 1

    t0 = time.perf_counter()
    res = milp(c, constraints=LinearConstraint(Amat, lo, hi), bounds=Bounds(lb, ub),
               integrality=integrality,
               options={"time_limit": time_limit, "mip_rel_gap": rel_gap, "disp": False})
    t = time.perf_counter() - t0

    out = {"estado": res.status, "mensaje": res.message, "tiempo": t,
           "n_binarias": n, "n_continuas": P + T, "n_restricciones": r_i, "n_pares": P}
    if relajar:
        out.update(equipo=None, obj=None, cota_lp=float(-res.fun) if res.x is not None else None,
                   x_frac=res.x[cx].copy() if res.x is not None else None)
        return out
    if res.x is None:
        out.update(equipo=None, obj=None, cota=None, brecha=None)
        return out
    team = sorted(int(i) for i in np.nonzero(res.x[cx] > 0.5)[0])
    out.update(equipo=team, obj=f_team(inst, team),
               cota=float(-res.mip_dual_bound) if res.mip_dual_bound is not None else None,
               brecha=float(res.mip_gap) if res.mip_gap is not None else None,
               obj_solver=float(-res.fun))
    return out
