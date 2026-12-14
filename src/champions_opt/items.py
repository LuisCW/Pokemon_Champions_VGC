"""Segunda etapa: un objeto distinto por Pokémon (Item Clause) maximizando la frecuencia de uso.

Es un problema de asignación; se resuelve exacto con el método húngaro. Las megas llevan fija su piedra.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import linear_sum_assignment

from .dex import Dex, sid
from .smogon import Meta


def assign_items(dex: Dex, meta: Meta, team_names: list[str], top_k: int = 8) -> dict:
    """Devuelve {Pokémon: objeto} y el costo de la regla (frecuencia perdida frente al favorito)."""
    opciones: list[dict[str, float]] = []
    for x in team_names:
        if dex.sp(x)["isMega"]:
            stone = sid(dex.sp(x)["requiredItem"] or "")
            opciones.append({stone: 1.0})                # la piedra es obligatoria
        else:
            fr = sorted(meta.items[x].items(), key=lambda kv: -kv[1])[:top_k]
            opciones.append(dict(fr))
    objetos = sorted({h for o in opciones for h in o})
    q = np.zeros((len(team_names), len(objetos)))
    for r, o in enumerate(opciones):
        for h, f in o.items():
            q[r, objetos.index(h)] = f
    filas, cols = linear_sum_assignment(-q)
    elegido = {team_names[r]: objetos[c] for r, c in zip(filas, cols)}
    ideal = float(sum(max(o.values()) for o in opciones))
    logrado = float(q[filas, cols].sum())
    return {"objetos": elegido, "frecuencia": logrado, "ideal": ideal, "costo_regla": ideal - logrado,
            "favoritos": {x: max(o, key=o.get) for x, o in zip(team_names, opciones)}}
