"""Construcción de la instancia: candidatos, amenazas, pesos ωⱼ, matriz aᵢⱼ y sinergia sᵢₖ.

Sigue la sección 3 de la formulación (documento «Formulación del modelo»).
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np

from .dex import Dex
from .smogon import Meta


@dataclass(frozen=True)
class Params:
    n: int = 100                 # candidatos: los n más usados
    m: int = 50                  # amenazas del metajuego: las m más usadas
    r: float = 2.0               # respuestas que cubren del todo una amenaza
    tau: float = 0.75            # umbral: aᵢⱼ < τ cuenta como 0
    beta: float = 0.5            # peso de la defensa en aᵢⱼ
    lam: float = 1.0             # peso de la sinergia
    alpha: float = 0.0           # 0 = counter al meta, 1 = counter al equipo rival
    mu: int = 2                  # máximo de megas
    K: int = 6                   # tamaño del equipo
    syn_norm: float = 15.0       # C(6,2): lleva la sinergia a [0, 1]
    move_min_freq: float = 0.10  # un movimiento de ataque cuenta si lo lleva ≥ 10 % de los sets


@dataclass
class Instance:
    params: Params
    names: list[str]
    species: np.ndarray          # número de Pokédex (regla de especie)
    is_mega: np.ndarray
    usage: np.ndarray
    threat_names: list[str]
    threat_kind: list[str]       # "meta" o "rival"
    omega: np.ndarray
    A: np.ndarray                # n × T, con umbral
    A_raw: np.ndarray            # n × T, sin umbral
    S: np.ndarray                # n × n, simétrica, diagonal cero
    fixed: tuple[int, ...] = ()
    excluded: tuple[int, ...] = ()
    diag: dict = field(default_factory=dict)

    @property
    def n(self) -> int:
        return len(self.names)

    @property
    def T(self) -> int:
        return len(self.threat_names)

    def with_(self, **cambios) -> "Instance":
        """Copia con parámetros cambiados que no obligan a reconstruir matrices (r, λ, μ, K...)."""
        p = replace(self.params, **cambios)
        return replace(self, params=p)


def _eff_matrix(dex: Dex, tipos_def: list[list[str]]) -> np.ndarray:
    """E[t, k] = multiplicador de un ataque del tipo t contra el Pokémon k."""
    out = np.ones((len(dex.types), len(tipos_def)))
    for t_idx, t in enumerate(dex.types):
        for k, td in enumerate(tipos_def):
            out[t_idx, k] = dex.eff(t, td)
    return out


def _type_weights(dex: Dex, moves: dict[str, float], desconocidos: list[str]) -> np.ndarray:
    """Distribución sobre los 18 tipos de ataque a partir de los movimientos de daño y su frecuencia."""
    w = np.zeros(len(dex.types))
    for mid, f in moves.items():
        if mid not in dex.moves:
            desconocidos.append(mid)
            continue
        if dex.is_damaging(mid):
            w[dex.types.index(dex.move_type(mid))] += f
    s = w.sum()
    return w / s if s > 0 else w


def build_instance(dex: Dex, meta: Meta, p: Params, rival: list[dict] | None = None,
                   fixed: tuple[str, ...] = (), excluded: tuple[str, ...] = ()) -> Instance:
    """`rival`: lista de hasta 6 dicts {"species": nombre, "moves": [ids de movimiento]}."""
    ranked = meta.ranked()
    names = ranked[: p.n]
    n = len(names)
    desconocidos: list[str] = []

    # --- amenazas y pesos ωⱼ
    th_names, th_kind, th_types, th_w, omega = [], [], [], [], []
    if p.alpha < 1.0:
        top = ranked[: p.m]
        u = np.array([meta.usage[x] for x in top])
        for x, ux in zip(top, u):
            th_names.append(x); th_kind.append("meta")
            th_types.append(dex.types_of(x))
            th_w.append(_type_weights(dex, meta.moves[x], desconocidos))
            omega.append((1 - p.alpha) * ux / u.sum())
    if p.alpha > 0.0:
        if not rival:
            raise ValueError("alpha > 0 requiere un equipo rival")
        for mb in rival:
            movs = [m for m in mb["moves"] if dex.is_damaging(m)]
            th_names.append(mb["species"]); th_kind.append("rival")
            th_types.append(dex.types_of(mb["species"]))
            th_w.append(_type_weights(dex, {m: 1.0 for m in movs}, desconocidos))
            omega.append(p.alpha / len(rival))
    W = np.array(th_w)                       # T × 18
    omega = np.array(omega)

    # --- tipos de los candidatos y movimientos de ataque que realmente llevan
    cand_types = [dex.types_of(x) for x in names]
    OT = np.zeros((n, len(dex.types)))
    for i, x in enumerate(names):
        for mid, f in meta.moves[x].items():
            if f >= p.move_min_freq and dex.is_damaging(mid):
                OT[i, dex.types.index(dex.move_type(mid))] = 1.0

    # --- defensa: E_ij = Σ_m p̃_jm · e(τ_m, tipos_i);  d_ij = max(0, 1 − E_ij/2)
    E = W @ _eff_matrix(dex, cand_types)     # T × n
    d = np.maximum(0.0, 1.0 - E.T / 2.0)     # n × T
    # --- ataque: o_ij = min(1, ½ · max_m e(τ_m, tipos_j))
    eff_thr = _eff_matrix(dex, th_types)     # 18 × T
    best = (OT[:, :, None] * eff_thr[None, :, :]).max(axis=1)   # n × T
    o = np.minimum(1.0, 0.5 * best)
    A_raw = p.beta * d + (1 - p.beta) * o
    A = np.where(A_raw >= p.tau, A_raw, 0.0)

    # --- columnas con peso cero no aportan: se quitan
    keep = omega > 0
    th_names = [x for x, k in zip(th_names, keep) if k]
    th_kind = [x for x, k in zip(th_kind, keep) if k]
    A, A_raw, omega = A[:, keep], A_raw[:, keep], omega[keep]

    # --- sinergia: t_ik = P(k|i) − P(k);  ŝ = ½(t_ik + t_ki);  s = max(0, ŝ) / máx
    usage = np.array([meta.usage[x] for x in names])
    t = np.zeros((n, n))
    for i, xi in enumerate(names):
        for k, xk in enumerate(names):
            if i != k:
                t[i, k] = meta.p_cond(xi, xk) - usage[k]
    s_hat = 0.5 * (t + t.T)
    S = np.maximum(0.0, s_hat)
    np.fill_diagonal(S, 0.0)
    species = np.array([dex.sp(x)["num"] for x in names])
    S[species[:, None] == species[None, :]] = 0.0      # nunca van juntos (regla de especie)
    if S.max() > 0:
        S = S / S.max()

    idx = {x: i for i, x in enumerate(names)}
    fx = tuple(idx[x] for x in fixed)
    ex = tuple(idx[x] for x in excluded)
    inst = Instance(
        params=p, names=names, species=species,
        is_mega=np.array([dex.sp(x)["isMega"] for x in names]),
        usage=usage, threat_names=th_names, threat_kind=th_kind, omega=omega,
        A=A, A_raw=A_raw, S=S, fixed=fx, excluded=ex,
        diag={"movimientos_desconocidos": sorted(set(desconocidos))},
    )
    return inst
