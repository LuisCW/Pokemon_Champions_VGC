"""Lectura de las estadísticas de Smogon (archivos chaos/*.json).

Semántica verificada con gen9championsvgc2026regmc-1630.json de octubre de 2026:
  * "usage" es la fracción ponderada de equipos que llevan al Pokémon (suma ≈ 6 sobre todos).
  * El peso de aparición w_i es la suma de los valores de "Abilities".
  * "Moves", "Items" y "Abilities" traen conteos ponderados; los movimientos suman 4·w_i.
  * "Teammates" trae conteos ponderados de equipos con ambos Pokémon, simétricos: c_ik = c_ki.
    Por eso P(k | i) = c_ik / w_i.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Meta:
    ruta: str
    metagame: str
    corte: int
    batallas: int
    usage: dict[str, float]
    weight: dict[str, float]
    moves: dict[str, dict[str, float]] = field(repr=False)       # fracción de sets con el movimiento
    items: dict[str, dict[str, float]] = field(repr=False)       # fracción de sets con el objeto
    abilities: dict[str, dict[str, float]] = field(repr=False)
    spreads: dict[str, list[tuple[str, float]]] = field(repr=False)  # top 5: (clave, fracción)
    teammates: dict[str, dict[str, float]] = field(repr=False)   # P(k | i)

    def ranked(self) -> list[str]:
        """Nombres ordenados por uso descendente (desempate por nombre, para ser determinista)."""
        return sorted(self.usage, key=lambda n: (-self.usage[n], n))

    def p_cond(self, i: str, k: str) -> float:
        return self.teammates.get(i, {}).get(k, 0.0)


def load_chaos(ruta: str | Path, top_spreads: int = 5) -> Meta:
    d = json.loads(Path(ruta).read_text(encoding="utf-8"))
    info, data = d["info"], d["data"]
    usage, weight, moves, items, abil, spreads, team = {}, {}, {}, {}, {}, {}, {}
    for nombre, e in data.items():
        w = float(sum(e["Abilities"].values()))
        if w <= 0:
            continue
        usage[nombre] = float(e["usage"])
        weight[nombre] = w
        moves[nombre] = {m: c / w for m, c in e["Moves"].items() if m.strip()}
        items[nombre] = {m: c / w for m, c in e["Items"].items() if m.strip()}
        abil[nombre] = {m: c / w for m, c in e["Abilities"].items() if m.strip()}
        sp = sorted(e.get("Spreads", {}).items(), key=lambda kv: -kv[1])[:top_spreads]
        spreads[nombre] = [(k, c / w) for k, c in sp]
        team[nombre] = {k: c / w for k, c in e["Teammates"].items()}
    return Meta(str(ruta), info["metagame"], int(info["cutoff"]), int(info["number of battles"]),
                usage, weight, moves, items, abil, spreads, team)
