"""Función objetivo común a los tres métodos y chequeo de factibilidad.

f(X) = Σⱼ ωⱼ · min(1, (1/r) Σ_{i∈X} aᵢⱼ)  +  (λ/15) Σ_{i<k ∈ X} sᵢₖ
"""
from __future__ import annotations

from itertools import combinations

import numpy as np

from .params import Instance


def evaluate_parts(inst: Instance, team) -> tuple[float, float]:
    """(cobertura, sinergia sin escalar) del equipo."""
    idx = list(team)
    cov = inst.A[idx].sum(axis=0)
    cobertura = float(inst.omega @ np.minimum(1.0, cov / inst.params.r))
    sin = float(sum(inst.S[i, k] for i, k in combinations(idx, 2)))
    return cobertura, sin


def f_team(inst: Instance, team) -> float:
    cobertura, sin = evaluate_parts(inst, team)
    return cobertura + inst.params.lam / inst.params.syn_norm * sin


def is_feasible(inst: Instance, team, completo: bool = True) -> bool:
    idx = list(team)
    if len(set(idx)) != len(idx):
        return False
    if completo and len(idx) != inst.params.K:
        return False
    if len(idx) > inst.params.K:
        return False
    if len(set(inst.species[idx])) != len(idx):          # regla de especie
        return False
    if int(inst.is_mega[idx].sum()) > inst.params.mu:     # límite de megas
        return False
    if any(i in inst.excluded for i in idx):
        return False
    if completo and any(i not in idx for i in inst.fixed):
        return False
    return True
