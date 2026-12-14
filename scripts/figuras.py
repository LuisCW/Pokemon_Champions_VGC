#!/usr/bin/env python3
"""Genera las figuras del artículo (PDF vectorial) a partir de resultados/experimentos_*.json.

Paleta: azul #257de0, naranja #f47230 y violeta #6a4ce2 (verificada con el validador de la skill dataviz:
separación para daltonismo ΔE ≥ 26). Además cada serie lleva marcador y trazo propios, para que se distinga
en impresión en blanco y negro.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
RES, FIG = RAIZ / "resultados", RAIZ / "articulo/figuras"
FIG.mkdir(parents=True, exist_ok=True)
AZUL, NARANJA, VIOLETA, GRIS, TINTA = "#257de0", "#f47230", "#6a4ce2", "#9c9c9c", "#191919"

plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"],
                     "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "legend.fontsize": 7,
                     "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.edgecolor": GRIS, "axes.linewidth": 0.6,
                     "axes.spines.top": False, "axes.spines.right": False, "grid.color": "#e6e6e6", "grid.linewidth": 0.5,
                     "text.color": TINTA, "axes.labelcolor": TINTA, "xtick.color": TINTA, "ytick.color": TINTA,
                     "pdf.fonttype": 42, "lines.linewidth": 1.4, "lines.markersize": 4.5})


def cargar(nombre):
    return json.loads((RES / nombre).read_text(encoding="utf-8"))


def fig_escala(e2):
    """Tiempo y calidad de los tres métodos al crecer n (λ = 1 y λ = 3)."""
    ns = sorted({r["n"] for r in e2})
    fig, ax = plt.subplots(1, 3, figsize=(7.1, 2.3))
    for lam, ls, fill in ((1.0, "-", True), (3.0, "--", False)):
        rs = sorted([r for r in e2 if r["lam"] == lam], key=lambda r: r["n"])
        x = [r["n"] for r in rs]
        mejor = [r["mejor_conocido"] for r in rs]
        gp = lambda f, m: [100 * (b - v) / b for v, b in zip(f, m)]
        series = (("MILP", AZUL, "o", [r["milp"] for r in rs], [r["milp_t"] for r in rs]),
                  ("Recocido (media)", NARANJA, "s", [r["sa_media"] for r in rs], [r["sa_t"] for r in rs]),
                  ("Voraz", VIOLETA, "^", [r["greedy"] for r in rs], [max(r["greedy_t"], 1e-4) for r in rs]))
        for nombre, c, mk, f, t in series:
            kw = dict(color=c, marker=mk, ls=ls, mfc=c if fill else "white", mew=1.0)
            ax[0].plot(x, [max(v, 1e-4) for v in t], **kw)
            ax[1].plot(x, gp(f, mejor), **kw)
    ax[0].axhline(120, color=GRIS, lw=0.8, ls=":"); ax[0].text(ns[0], 135, "límite del MILP (120 s)", fontsize=6.5, color=TINTA)
    ax[0].set_yscale("log"); ax[0].set_ylabel("tiempo (s)"); ax[0].set_title("(a) Tiempo de cómputo", loc="left")
    ax[1].set_ylabel("diferencia con el mejor conocido (%)"); ax[1].set_title("(b) Calidad", loc="left")
    for a in ax[:2]:
        a.set_xlabel("candidatos $n$"); a.set_xticks(ns); a.grid(True, axis="y")
    # (c) dispersión del recocido en 30 semillas, λ = 3
    rs = sorted([r for r in e2 if r["lam"] == 3.0], key=lambda r: r["n"])
    for k, r in enumerate(rs):
        v = np.array(r["sa_valores"]); m = r["mejor_conocido"]
        ax[2].scatter(np.full(len(v), k) + np.linspace(-0.2, 0.2, len(v)), 100 * (m - v) / m, s=5, color=NARANJA, alpha=0.7, lw=0)
    ax[2].set_xticks(range(len(rs))); ax[2].set_xticklabels([r["n"] for r in rs])
    ax[2].set_xlabel("candidatos $n$"); ax[2].set_ylabel("diferencia (%)"); ax[2].grid(True, axis="y")
    ax[2].set_title("(c) 30 semillas del recocido ($\\lambda=3$)", loc="left")
    # leyenda por trazo/marcador (direct labels en la leyenda compartida)
    from matplotlib.lines import Line2D
    h = [Line2D([], [], color=c, marker=mk, ls="-", label=n) for n, c, mk in (("MILP", AZUL, "o"), ("Recocido", NARANJA, "s"), ("Voraz", VIOLETA, "^"))]
    h += [Line2D([], [], color=GRIS, ls="-", label="$\\lambda=1$"), Line2D([], [], color=GRIS, ls="--", mfc="white", label="$\\lambda=3$")]
    fig.legend(handles=h, loc="lower center", ncol=5, frameon=False, bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(FIG / "fig_escala.pdf", bbox_inches="tight"); plt.close(fig)


def fig_lambda(e3):
    """Cobertura y sinergia del equipo óptimo según λ, con los cambios de composición."""
    rs = e3["lam"]
    x = np.arange(len(rs))
    cob = [r["cob"] for r in rs]; sin = [r["sin"] / 15 for r in rs]
    fig, ax = plt.subplots(figsize=(3.4, 2.3))
    ax.plot(x, cob, color=AZUL, marker="o", label="cobertura")
    ax.plot(x, sin, color=NARANJA, marker="s", ls="--", label="sinergia (normalizada)")
    ax.set_xticks(x); ax.set_xticklabels([f"{r['valor']:g}".replace(".", ",") + f"\n[{r['cambios']}]" for r in rs])
    ax.set_xlabel("$\\lambda$  [Pokémon que cambian frente a $\\lambda=1$]"); ax.set_ylim(0, 1.05); ax.grid(True, axis="y")
    ax.legend(frameon=False, loc="center right")
    fig.tight_layout(); fig.savefig(FIG / "fig_lambda.pdf", bbox_inches="tight"); plt.close(fig)


def fmt(x, d=3):
    return f"{x:.{d}f}".replace(".", ",")


def tabla_comparacion(e2):
    """Reconstruye articulo/tablas/tab_comparacion.tex desde el JSON de E2."""
    lin = [r"\begin{tabular}{rrrrrrrrrrrr}", r"\toprule",
           r"$\lambda$ & $n$ & $|P|$ & \multicolumn{3}{c}{MILP} & \multicolumn{2}{c}{Voraz} & \multicolumn{3}{c}{Recocido (30 sem.)} & mejor \\",
           r"\cmidrule(lr){4-6}\cmidrule(lr){7-8}\cmidrule(lr){9-11}",
           r" & & & $f$ & $t$ (s) & brecha (\%) & $f$ & dif. (\%) & media & dif. (\%) & hallan el mejor & $f$ \\", r"\midrule"]
    for r in e2:
        m = r["mejor_conocido"]
        gp = lambda v: 100 * (m - v) / m
        brecha = fmt(100 * r["milp_brecha"], 1) if r["milp_estado"] == 0 else f"{fmt(100 * (r['milp_cota'] - r['milp']) / r['milp'], 0)}$^{{\\dagger}}$"
        hits = sum(1 for v in r["sa_valores"] if v > m - 1e-9)
        lin.append(" & ".join([fmt(r["lam"], 0), str(r["n"]), str(r["pares"]), fmt(r["milp"], 4), fmt(r["milp_t"], 1), brecha,
                               fmt(r["greedy"], 4), fmt(gp(r["greedy"]), 1), fmt(r["sa_media"], 4), fmt(gp(r["sa_media"]), 1),
                               f"{hits}/30", fmt(m, 4)]) + r" \\")
    lin += [r"\bottomrule", r"\end{tabular}"]
    (RAIZ / "articulo/tablas/tab_comparacion.tex").write_text("\n".join(lin) + "\n", encoding="utf-8")


def fig_sa(e2):
    """Convergencia del mejor valor del recocido (semilla 0) por nivel de temperatura."""
    fig, ax = plt.subplots(figsize=(3.4, 2.2))
    for n, c, mk, ls in ((100, AZUL, "o", "-"), (287, NARANJA, "s", "--")):
        r = [x for x in e2 if x["n"] == n and x["lam"] == 1.0][0]
        h = np.array(r["sa_historial"]); y = 100 * h / r["mejor_conocido"]
        ax.plot(range(len(h)), y, color=c, ls=ls, marker=mk, markevery=max(1, len(h) // 8), ms=3.5, label=f"$n={n}$")
    ax.axhline(100, color=GRIS, lw=0.8, ls=":")
    ax.set_xlabel("nivel de temperatura"); ax.set_ylabel("mejor $f$ (% del mejor conocido)"); ax.grid(True, axis="y")
    ax.legend(frameon=False, loc="lower right")
    fig.tight_layout(); fig.savefig(FIG / "fig_sa.pdf", bbox_inches="tight"); plt.close(fig)


def main():
    p2 = RES / "experimentos_e1_e2.json"; p3 = RES / "experimentos_e3_e4_e5_e6.json"
    if p2.exists() and "e2" in json.loads(p2.read_text()):
        e2 = cargar(p2.name)["e2"]
        fig_escala(e2); fig_sa(e2); tabla_comparacion(e2); print("fig_escala.pdf fig_sa.pdf tab_comparacion.tex")
    if p3.exists():
        fig_lambda(cargar(p3.name)["e3"]); print("fig_lambda.pdf")


if __name__ == "__main__":
    main()
