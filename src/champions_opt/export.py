"""Ficha por Pokémon y exportación al Teambuilder de Pokémon Showdown.

La ficha toma la habilidad, la naturaleza y los Stat Points más frecuentes y los 4 movimientos más
usados de cada Pokémon. Smogon los reporta por separado, así que se asume independencia.
El formato de la línea «EVs:» (Stat Points) sigue el ejemplo de poke-env (champions_rain.showdown).
"""
from __future__ import annotations

from .dex import Dex
from .items import assign_items
from .smogon import Meta

ORDEN = ["HP", "Atk", "Def", "SpA", "SpD", "Spe"]


def _parse_spread(clave: str) -> tuple[str, list[int]]:
    nat, vals = clave.split(":")
    return nat, [int(v) for v in vals.split("/")]


def build_sheet(dex: Dex, meta: Meta, team_names: list[str]) -> list[dict]:
    it = assign_items(dex, meta, team_names)
    hoja = []
    for x in team_names:
        hab = max(meta.abilities[x], key=meta.abilities[x].get)
        nat, sp = _parse_spread(meta.spreads[x][0][0])
        movs = [m for m, _ in sorted(meta.moves[x].items(), key=lambda kv: -kv[1])[:4]]
        hoja.append({
            "pokemon": x, "tipos": dex.types_of(x),
            "objeto": dex.item_name(it["objetos"][x]),
            "objeto_favorito": dex.item_name(it["favoritos"][x]),
            "habilidad": dex.ability_name(hab),
            "naturaleza": nat.capitalize(), "stat_points": dict(zip(ORDEN, sp)),
            "movimientos": [dex.move_name(m) for m in movs],
            "uso": meta.usage[x],
        })
    return hoja


def to_showdown_paste(hoja: list[dict]) -> str:
    bloques = []
    for h in hoja:
        evs = " / ".join(f"{v} {k}" for k, v in h["stat_points"].items() if v > 0)
        lineas = [f"{h['pokemon']} @ {h['objeto']}", f"Ability: {h['habilidad']}", "Level: 50"]
        if evs:
            lineas.append(f"EVs: {evs}")
        lineas.append(f"{h['naturaleza']} Nature")
        lineas += [f"- {m}" for m in h["movimientos"]]
        bloques.append("\n".join(lineas))
    return "\n\n".join(bloques) + "\n"
