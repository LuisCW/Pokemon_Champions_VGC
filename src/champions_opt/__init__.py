"""Recomendador de equipos para Pokémon Champions VGC (Reg M-C) como problema de optimización.

Modelo: elegir 6 Pokémon que maximicen la cobertura ponderada de amenazas más λ·sinergia,
con regla de especie y límite de megas. Se resuelve con MILP (HiGHS), recocido simulado y voraz.
"""
from .dex import Dex, sid
from .smogon import Meta, load_chaos
from .params import Params, Instance, build_instance
from .objective import f_team, evaluate_parts
from .milp import solve_milp
from .sa import simulated_annealing
from .greedy import greedy
from .bruteforce import enumerate_optimum
from .items import assign_items
from .export import build_sheet, to_showdown_paste

__all__ = [
    "Dex", "sid", "Meta", "load_chaos", "Params", "Instance", "build_instance",
    "f_team", "evaluate_parts", "solve_milp", "simulated_annealing", "greedy",
    "enumerate_optimum", "assign_items", "build_sheet", "to_showdown_paste",
]
