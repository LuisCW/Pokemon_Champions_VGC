"""Datos de Pokémon Showdown (mod Champions): especies, tipos, movimientos y tabla de tipos.

El archivo JSON lo genera scripts/extraer_showdown.mjs a partir de un clon de
github.com/smogon/pokemon-showdown (commit c7fa6f1).
"""
from __future__ import annotations

import json
import re
from pathlib import Path


def sid(texto: str) -> str:
    """Identificador estilo Showdown: minúsculas y solo letras o dígitos."""
    return re.sub(r"[^a-z0-9]", "", texto.lower())


class Dex:
    def __init__(self, ruta: str | Path):
        d = json.loads(Path(ruta).read_text(encoding="utf-8"))
        self.commit: str = d["commit"]
        self.types: list[str] = d["types"]
        self.mult: dict[str, dict[str, float]] = d["mult"]          # mult[atacante][defensor]
        self.species: dict[str, dict] = d["species"]
        self.moves: dict[str, dict] = d["moves"]
        self.learnsets: dict[str, list[str]] = d["learnsets"]
        self.item_names: dict[str, str] = d["itemNames"]
        self.mega_stones: dict[str, dict] = d["megaStones"]
        self.ability_names: dict[str, str] = {
            sid(a): a for s in self.species.values() for a in s["abilities"]
        }

    # --- especies
    def sp(self, nombre: str) -> dict:
        return self.species[sid(nombre)]

    def types_of(self, nombre: str) -> list[str]:
        return self.sp(nombre)["types"]

    # --- tipos
    def eff(self, tipo_mov: str, tipos_def: list[str]) -> float:
        """Multiplicador de daño de un movimiento de tipo `tipo_mov` contra un Pokémon."""
        e = 1.0
        for t in tipos_def:
            e *= self.mult[tipo_mov][t]
        return e

    # --- movimientos
    def is_damaging(self, id_mov: str) -> bool:
        m = self.moves.get(id_mov)
        return bool(m) and m["category"] != "Status"

    def move_type(self, id_mov: str) -> str | None:
        m = self.moves.get(id_mov)
        return m["type"] if m else None

    def move_name(self, id_mov: str) -> str:
        m = self.moves.get(id_mov)
        return m["name"] if m else id_mov

    def item_name(self, id_item: str) -> str:
        return self.item_names.get(id_item, id_item)

    def ability_name(self, id_hab: str) -> str:
        return self.ability_names.get(id_hab, id_hab)
