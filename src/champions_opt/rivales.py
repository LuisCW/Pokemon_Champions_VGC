"""Equipos rivales: lectura de un paste de Showdown y construcción de rivales representativos con datos de Smogon."""
from __future__ import annotations

import re

from .dex import Dex, sid
from .smogon import Meta


def parse_paste(texto: str, dex: Dex) -> list[dict]:
    """Lee un equipo en el formato de exportación de Showdown y devuelve [{species, moves}]."""
    miembros = []
    for bloque in re.split(r"\n\s*\n", texto.strip()):
        lineas = [l.strip() for l in bloque.splitlines() if l.strip()]
        if not lineas:
            continue
        nombre = lineas[0].split("@")[0].strip()
        m = re.search(r"\(([^)]+)\)", nombre)
        if m and m.group(1) not in ("M", "F"):
            nombre = m.group(1)                      # apodo (Especie)
        nombre = re.sub(r"\s*\((M|F)\)\s*$", "", nombre).strip()
        if sid(nombre) not in dex.species:
            raise ValueError(f"especie desconocida en el paste: {nombre!r}")
        movs = [sid(l[1:]) for l in lineas if l.startswith("-")]
        miembros.append({"species": dex.sp(nombre)["name"], "moves": movs})
    return miembros


def rival_desde_ancla(dex: Dex, meta: Meta, ancla: str, tam: int = 6) -> list[dict]:
    """Rival sintético: el Pokémon ancla y sus compañeros más frecuentes (sin especies repetidas),
    cada uno con sus 4 movimientos más usados. Solo usa datos de Smogon."""
    equipo = [ancla]
    usados = {dex.sp(ancla)["num"]}
    for k, _ in sorted(meta.teammates[ancla].items(), key=lambda kv: -kv[1]):
        if sid(k) not in dex.species or dex.sp(k)["num"] in usados:
            continue
        equipo.append(k)
        usados.add(dex.sp(k)["num"])
        if len(equipo) == tam:
            break
    out = []
    for x in equipo:
        top = [m for m, _ in sorted(meta.moves[x].items(), key=lambda kv: -kv[1])[:4]]
        out.append({"species": x, "moves": top})
    return out
