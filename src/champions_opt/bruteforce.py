"""Enumeración completa (solo para n pequeño): sirve de referencia para validar el MILP."""
from __future__ import annotations

import time
from itertools import combinations, islice
from math import comb

import numpy as np

from .params import Instance


def enumerate_optimum(inst: Instance, chunk: int = 40000) -> dict:
    p = inst.params
    if inst.fixed or inst.excluded:
        raise NotImplementedError("la enumeración no maneja fijos/excluidos")
    n, K = inst.n, p.K
    pares = np.array(list(combinations(range(K), 2)))
    lam_c = p.lam / p.syn_norm
    mega = inst.is_mega.astype(int)
    esp = inst.species
    t0 = time.perf_counter()
    mejor_f, mejor_team, factibles = -np.inf, None, 0
    it = combinations(range(n), K)
    total = comb(n, K)
    while True:
        bloque = np.array(list(islice(it, chunk)), dtype=np.int32)
        if len(bloque) == 0:
            break
        # factibilidad: especies distintas y megas ≤ μ
        e = np.sort(esp[bloque], axis=1)
        ok = (e[:, 1:] != e[:, :-1]).all(axis=1) & (mega[bloque].sum(axis=1) <= p.mu)
        bloque = bloque[ok]
        if len(bloque) == 0:
            continue
        factibles += len(bloque)
        cov = inst.A[bloque].sum(axis=1)                              # b × T
        cob = (np.minimum(1.0, cov / p.r) * inst.omega).sum(axis=1)
        sin = inst.S[bloque[:, pares[:, 0]], bloque[:, pares[:, 1]]].sum(axis=1)
        f = cob + lam_c * sin
        q = int(np.argmax(f))
        if f[q] > mejor_f:
            mejor_f, mejor_team = float(f[q]), sorted(int(i) for i in bloque[q])
    return {"equipo": mejor_team, "obj": mejor_f, "tiempo": time.perf_counter() - t0,
            "evaluados": total, "factibles": factibles}
