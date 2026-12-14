#!/usr/bin/env python3
"""Recomienda un equipo de 6 desde las estadísticas de Smogon (JSON «chaos»).

Ejemplos:
  python scripts/recomendar.py --meta data/smogon/2026-10-1630.json
  python scripts/recomendar.py --meta data/smogon/2026-10-1630.json --rival rival.txt --alpha 0.5
  python scripts/recomendar.py --meta data/smogon/2026-10-1630.json --fijar Archaludon --excluir Incineroar

--rival lee un equipo en formato de exportación de Pokémon Showdown (un bloque por Pokémon, con sus movimientos).
Escribe la ficha en pantalla y, con --paste, el equipo en formato Showdown (probado solo contra el analizador
de poke-env; no se verificó en el Teambuilder).
"""
import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from champions_opt import (Dex, Params, build_instance, build_sheet, evaluate_parts, load_chaos,  # noqa: E402
                           solve_milp, to_showdown_paste)
from champions_opt.rivales import parse_paste  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--meta", required=True, help="JSON chaos de Smogon")
    ap.add_argument("--showdown", default=str(RAIZ / "data/showdown_champions.json"))
    ap.add_argument("--n", type=int, default=100, help="candidatos (los n más usados)")
    ap.add_argument("--m", type=int, default=50, help="amenazas (las m más usadas)")
    ap.add_argument("--r", type=float, default=2.0, help="redundancia")
    ap.add_argument("--tau", type=float, default=0.75, help="umbral de respuesta")
    ap.add_argument("--beta", type=float, default=0.5, help="peso defensa vs ofensa")
    ap.add_argument("--lam", type=float, default=1.0, help="peso de la sinergia")
    ap.add_argument("--mu", type=int, default=2, help="máximo de megas en el equipo")
    ap.add_argument("--alpha", type=float, default=0.0, help="peso del rival (0 = solo metajuego)")
    ap.add_argument("--rival", help="archivo con el equipo rival en formato Showdown")
    ap.add_argument("--fijar", nargs="*", default=[], help="Pokémon que deben estar en el equipo")
    ap.add_argument("--excluir", nargs="*", default=[], help="Pokémon que no pueden estar")
    ap.add_argument("--limite", type=float, default=120.0, help="límite de tiempo del MILP (s)")
    ap.add_argument("--paste", help="archivo donde guardar el equipo en formato Showdown")
    a = ap.parse_args()

    dex = Dex(a.showdown)
    meta = load_chaos(a.meta)
    p = Params(n=a.n, m=a.m, r=a.r, tau=a.tau, beta=a.beta, lam=a.lam, alpha=a.alpha, mu=a.mu)
    rival = parse_paste(Path(a.rival).read_text(encoding="utf-8"), dex) if a.rival else None
    if a.alpha > 0 and rival is None:
        sys.exit("con --alpha > 0 hace falta --rival")
    inst = build_instance(dex, meta, p, rival=rival, fixed=tuple(a.fijar), excluded=tuple(a.excluir))
    res = solve_milp(inst, time_limit=a.limite)
    team = [inst.names[i] for i in res["equipo"]]
    cob, sin = evaluate_parts(inst, res["equipo"])
    estado = {0: "óptimo certificado", 1: "límite de tiempo o iteraciones"}.get(res["estado"], str(res["estado"]))
    print(f"Estado: {estado} | tiempo {res['tiempo']:.1f} s | brecha {res['brecha']}")
    print(f"f = {res['obj']:.4f} | cobertura = {cob:.3f} | sinergia = {sin / p.syn_norm:.3f}")
    print("Equipo:", ", ".join(team))
    hoja = build_sheet(dex, meta, team)
    for h in hoja:
        sp = " / ".join(f"{v} {k}" for k, v in h["stat_points"].items() if v)
        print(f"- {h['pokemon']} @ {h['objeto']} | {h['habilidad']} | {h['naturaleza']} | {sp} | {', '.join(h['movimientos'])}")
    if a.paste:
        Path(a.paste).write_text(to_showdown_paste(hoja), encoding="utf-8")
        print("Paste guardado en", a.paste)


if __name__ == "__main__":
    main()
