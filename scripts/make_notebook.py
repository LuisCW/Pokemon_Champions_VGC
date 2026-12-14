#!/usr/bin/env python3
"""Construye y ejecuta el cuaderno `notebooks/modelo_vgc.ipynb`.

No requiere Jupyter: las celdas se ejecutan aquí con `exec` en un mismo espacio de nombres y se guardan
sus salidas reales (texto, tablas y figuras) en el .ipynb. Para volver a generarlo:

    python scripts/make_notebook.py

Si prefieres ejecutarlo con Jupyter, abre `notebooks/modelo_vgc.ipynb` y usa «Run All»; las celdas son las mismas.
"""
from __future__ import annotations

import ast
import base64
import contextlib
import io
import json
import os
import sys
import time
import traceback
import zlib
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "notebooks" / "modelo_vgc.ipynb"

CELDAS: list[tuple[str, str]] = []


def md(txt: str):
    CELDAS.append(("markdown", txt.strip("\n")))


def code(txt: str):
    CELDAS.append(("code", txt.strip("\n")))


# =====================================================================================================
md(r"""
# De la literatura al modelo: recomendador de equipos para Pokémon Champions VGC (Reglamento M-C)

**Cuaderno del modelo** · Proyecto final de Optimización · Universidad Nacional de Colombia, sede Bogotá

**Autores:** Brayan Camilo Gamba Herrera, Diego Alejandro Herrera Cortés y Luis Gabriel Peraza Muñoz  
**Repositorio:** <https://github.com/LuisCW/Pokemon_Champions_VGC>

[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/LuisCW/Pokemon_Champions_VGC/blob/main/notebooks/modelo_vgc.ipynb)

**El problema.** En el formato VGC cada jugador inscribe seis Pokémon. Elegirlos entre los 287 legales del Reglamento M-C da
$\binom{287}{6}\approx 7{,}4\times10^{11}$ equipos posibles, demasiados para probarlos todos. Este cuaderno plantea la elección como un
modelo de **programación lineal entera mixta** (cubrimiento máximo ponderado más un término de sinergia), lo resuelve de forma exacta con HiGHS,
lo compara con **recocido simulado** y con una heurística **voraz**, y lo verifica por **enumeración** en una instancia pequeña.
Todo se calcula con los datos reales del repositorio: estadísticas de uso de Smogon (octubre de 2026) y datos del simulador Pokémon Showdown.

| Sección | Contenido | Pregunta que responde |
|---|---|---|
| 1 | Formulación del modelo | ¿Qué se decide, qué se maximiza y con qué reglas? |
| 2 | Datos y construcción de la instancia | ¿De dónde salen los parámetros? |
| 3 | El MILP paso a paso con HiGHS | ¿Cómo se escribe el modelo para un solver? |
| 4 | Validación con enumeración ($n=30$) | ¿El modelo está bien formulado? |
| 5 | Comparación de métodos | ¿Qué conviene: exacto, recocido o voraz? |
| 6 | Por qué el MILP se vuelve lento | ¿Qué dice la relajación lineal? |
| 7 | Equipo recomendado y precios sombra | ¿Qué equipo sale y qué amenazas le faltan? |
| 8 | Análisis de sensibilidad | ¿Cuánto cambia la decisión si cambian los parámetros? |
| 9 | Costo de las reglas | ¿Cuánto cuesta cada regla del formato? |
| 10 | Modo rival | ¿Qué cambia si se conoce el equipo rival? |
| 11 | Usarlo con tus propias condiciones | ¿Cómo pido un equipo con mis restricciones? |
| 12 | Conclusiones | ¿Qué aprendimos y qué falta? |

**Cómo ejecutarlo.** Abre este archivo desde la raíz del repositorio o desde `notebooks/` y usa «Run All». En Google Colab, la primera celda
de código clona el repositorio si no encuentra el código. Requiere `numpy`, `scipy`, `pandas` y `matplotlib` (ver `requirements.txt`) y tarda unos
tres minutos. Los experimentos grandes del artículo ($n$ hasta 287, unos 15 minutos) no se repiten aquí: sus resultados se leen de `resultados/`.
""")

code(r"""
import sys, time, json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import scipy
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import coo_matrix

# Raíz del repositorio: el cuaderno puede abrirse desde la raíz, desde notebooks/ o en Google Colab
REPO = "https://github.com/LuisCW/Pokemon_Champions_VGC"
RAIZ = Path.cwd()
if not (RAIZ / "src").exists():
    RAIZ = RAIZ.parent
if not (RAIZ / "src").exists():                     # p. ej., en Colab: se descarga el repositorio
    import subprocess
    destino = Path.cwd() / "Pokemon_Champions_VGC"
    if not destino.exists():
        subprocess.run(["git", "clone", "--depth", "1", REPO, str(destino)], check=True)
    RAIZ = destino
sys.path.insert(0, str(RAIZ / "src"))

from champions_opt import (Dex, Params, build_instance, load_chaos, f_team, evaluate_parts,
                           solve_milp, simulated_annealing, greedy, enumerate_optimum,
                           build_sheet, to_showdown_paste)
from champions_opt.rivales import rival_desde_ancla

AZUL, NARANJA, MORADO = "#257de0", "#f47230", "#6a4ce2"
plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "font.size": 10})
pd.options.display.float_format = "{:.4f}".format
pd.options.display.max_columns = 20
pd.options.display.width = 140

print("Python", sys.version.split()[0], "| NumPy", np.__version__, "| SciPy", scipy.__version__, "| pandas", pd.__version__)
""")

# =====================================================================================================
md(r"""
## 1. Formulación del modelo

**Idea.** Elegir seis Pokémon que *cubran* bien a las amenazas más frecuentes del metajuego y que, además, *funcionen bien juntos*,
respetando las reglas del formato.

**Conjuntos.**
$\mathcal I$: candidatos (los $n$ más usados). $\mathcal J$: amenazas (los $m$ más usados y, si se conoce, el equipo rival).
$\mathcal G_g\subseteq\mathcal I$: formas de una misma especie (mismo número de Pokédex). $\mathcal M\subseteq\mathcal I$: megaevoluciones.

**Parámetros.**
- $\omega_j\ge 0$: peso de la amenaza $j$ (su uso normalizado, con $\sum_j\omega_j=1$).
- $a_{ij}\in[0,1]$: qué tan bien responde el candidato $i$ a la amenaza $j$, $a_{ij}=\beta\,d_{ij}+(1-\beta)\,o_{ij}$, donde $d_{ij}$ mide la defensa
  (resistencia a los tipos de ataque de $j$) y $o_{ij}$ la ofensa (daño súper efectivo de los movimientos de $i$ sobre $j$). Se pone en 0 si $a_{ij}<\tau$.
- $s_{ik}\in[0,1]$: sinergia entre $i$ y $k$, construida con la co-ocurrencia en equipos reales.
- $r$: respuestas necesarias para dar por cubierta una amenaza. $\mu$: máximo de megas. $\lambda$: peso de la sinergia. $K=6$.

**Variables.** $x_i\in\{0,1\}$ (el candidato $i$ está en el equipo), $z_j\in[0,1]$ (cobertura de la amenaza $j$) y
$y_{ik}\in[0,1]$ (el par $i,k$ está completo en el equipo).

$$
\begin{aligned}
\max\ & \sum_{j\in\mathcal J}\omega_j\,z_j+\frac{\lambda}{15}\sum_{i<k}s_{ik}\,y_{ik}\\
\text{s. a}\ & \sum_{i\in\mathcal I}x_i=K \qquad (1)\\
& \sum_{i\in\mathcal G_g}x_i\le 1\quad\forall g \qquad (2)\\
& \sum_{i\in\mathcal M}x_i\le \mu \qquad (3)\\
& r\,z_j\le\sum_{i\in\mathcal I}a_{ij}\,x_i\quad\forall j\in\mathcal J \qquad (4)\\
& y_{ik}\le x_i,\quad y_{ik}\le x_k\quad\forall i<k \qquad (5)\\
& x_i\in\{0,1\},\quad 0\le z_j\le 1,\quad y_{ik}\ge 0 \qquad (6)
\end{aligned}
$$

**Por qué es así.**
- En el óptimo, $z_j=\min\{1,\ \tfrac1r\sum_i a_{ij}x_i\}$: una amenaza se cubre del todo con $r$ respuestas y más de $r$ no suman (rendimientos decrecientes).
- El término de sinergia es cuadrático, $\sum s_{ik}x_ix_k$. Se linealiza con la regla de Glover y Woolsey (restricciones 5). Como $s_{ik}\ge0$ y se maximiza,
  basta con que $y_{ik}$ sea continua.
- Con $\lambda=0$ y datos binarios es el problema de **cubrimiento máximo**, que es NP-difícil. Por eso se comparan métodos exactos y heurísticos.
- Segunda etapa (después de elegir el equipo): se asigna un objeto distinto a cada miembro (*Item Clause*) con el método húngaro, que es exacto.
""")

# =====================================================================================================
md(r"""
## 2. Datos y construcción de la instancia

Los parámetros salen de dos fuentes: las **estadísticas de uso de Smogon** (pesos $\omega_j$ y sinergia $s_{ik}$) y los **datos del simulador Pokémon Showdown**
(tipos, tabla de efectividad y movimientos, que dan $a_{ij}$). Valores por defecto: $n=100$, $m=50$, $r=2$, $\tau=0{,}75$, $\beta=0{,}5$, $\lambda=1$, $\mu=2$.
""")

code(r"""
dex = Dex(RAIZ / "data" / "showdown_champions.json")
meta = load_chaos(RAIZ / "data" / "smogon" / "2026-10-1630.json")
miles = lambda x: f"{x:,}".replace(",", ".")
print(f"Metajuego {meta.metagame} | corte de calificación {meta.corte} | {miles(meta.batallas)} batallas | {len(meta.usage)} Pokémon")
print("Tipos y movimientos de Pokémon Showdown, commit", dex.commit[:7])

p = Params()                      # valores por defecto del artículo
print("\n", p)
inst = build_instance(dex, meta, p)
pares = int((np.triu(inst.S, 1) > 0).sum())
print(f"\nInstancia: n = {inst.n} candidatos, T = {inst.T} amenazas.")
print(f"{(inst.A > 0).mean():.1%} de las parejas (candidato, amenaza) superan el umbral τ.")
print(f"{pares} pares de candidatos con sinergia positiva (variables y del MILP).")
""")

code(r"""
top = pd.DataFrame({
    "Pokémon": inst.names[:10],
    "Uso": inst.usage[:10],
    "Tipos": ["/".join(dex.types_of(x)) for x in inst.names[:10]],
    "Mega": inst.is_mega[:10],
    "Peso ω_j (como amenaza)": inst.omega[:10],
})
display(top)
print("Suma de pesos ω_j =", round(float(inst.omega.sum()), 6))

fig, ax = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1.7, 1]})
im = ax[0].imshow(inst.A[:30], aspect="auto", cmap="Blues", vmin=0, vmax=1)
ax[0].set(title="a_ij: respuesta del candidato i a la amenaza j", xlabel="amenaza j (más usadas primero)", ylabel="candidato i (30 más usados)")
ax[0].grid(False); fig.colorbar(im, ax=ax[0], fraction=0.03)
im2 = ax[1].imshow(inst.S[:30, :30], cmap="Oranges", vmin=0, vmax=1)
ax[1].set(title="s_ik: sinergia", xlabel="candidato k", ylabel="candidato i")
ax[1].grid(False); fig.colorbar(im2, ax=ax[1], fraction=0.046)
fig.tight_layout()
""")

# =====================================================================================================
md(r"""
## 3. El MILP escrito paso a paso y resuelto con HiGHS

La función de abajo arma el modelo de la sección 1 tal cual: un vector de variables $(x\,|\,y\,|\,z)$, una fila por restricción y `scipy.optimize.milp`
(que llama a HiGHS). `milp` minimiza, así que se cambia el signo del objetivo. Los números entre paréntesis son los de las ecuaciones.
""")

code(r"""
def resolver_milp(inst, limite=120.0, brecha_rel=1e-6):
    p, n, T = inst.params, inst.n, inst.T
    iu, ku = np.nonzero(np.triu(inst.S, 1) > 0)            # pares i<k con sinergia positiva
    P = len(iu)
    ix, iy, iz = np.arange(n), n + np.arange(P), n + P + np.arange(T)   # posición de x, y, z

    # objetivo: max Σ ω_j z_j + (λ/15) Σ s_ik y_ik   (se minimiza el negativo)
    c = np.zeros(n + P + T)
    c[iy] = -(p.lam / p.syn_norm) * inst.S[iu, ku]
    c[iz] = -inst.omega

    # cada fila: (columnas, coeficientes, cota inferior, cota superior)
    filas = [(ix, np.ones(n), p.K, p.K)]                                        # (1) exactamente K
    for g in np.unique(inst.species):                                           # (2) una forma por especie
        miembros = np.flatnonzero(inst.species == g)
        if len(miembros) > 1:
            filas.append((miembros, np.ones(len(miembros)), -np.inf, 1))
    megas = np.flatnonzero(inst.is_mega)                                        # (3) a lo sumo μ megas
    filas.append((megas, np.ones(len(megas)), -np.inf, p.mu))
    for j in range(T):                                                          # (4) r z_j − Σ a_ij x_i ≤ 0
        i_ok = np.flatnonzero(inst.A[:, j] > 0)
        filas.append((np.r_[i_ok, iz[j]], np.r_[-inst.A[i_ok, j], p.r], -np.inf, 0))
    for q in range(P):                                                          # (5) y_ik ≤ x_i  y  y_ik ≤ x_k
        filas.append(([iy[q], iu[q]], [1.0, -1.0], -np.inf, 0))
        filas.append(([iy[q], ku[q]], [1.0, -1.0], -np.inf, 0))

    r_idx = np.concatenate([np.full(len(f[0]), k) for k, f in enumerate(filas)])
    c_idx = np.concatenate([np.asarray(f[0], dtype=int) for f in filas])
    vals = np.concatenate([np.asarray(f[1], dtype=float) for f in filas])
    A_mat = coo_matrix((vals, (r_idx, c_idx)), shape=(len(filas), n + P + T)).tocsr()
    lo = np.array([f[2] for f in filas], dtype=float)
    hi = np.array([f[3] for f in filas], dtype=float)

    lb, ub = np.zeros(n + P + T), np.ones(n + P + T)                            # (6) 0 ≤ x, y, z ≤ 1
    lb[list(inst.fixed)] = 1.0                                                  # Pokémon obligados (opcional)
    ub[list(inst.excluded)] = 0.0                                               # Pokémon prohibidos (opcional)
    integralidad = np.zeros(n + P + T); integralidad[ix] = 1                    # solo x es binaria

    t0 = time.perf_counter()
    res = milp(c, constraints=LinearConstraint(A_mat, lo, hi), bounds=Bounds(lb, ub), integrality=integralidad,
               options={"time_limit": limite, "mip_rel_gap": brecha_rel})
    t = time.perf_counter() - t0
    equipo = sorted(int(i) for i in np.flatnonzero(res.x[ix] > 0.5))
    return {"equipo": equipo, "obj": -res.fun, "tiempo": t, "estado": res.message,
            "variables": (n, P, T), "restricciones": len(filas), "brecha": res.mip_gap}

m_exp = resolver_milp(inst)
n_, P_, T_ = m_exp["variables"]
print(f"Variables: {n_} binarias (x) + {P_} continuas (y) + {T_} continuas (z) | restricciones: {m_exp['restricciones']}")
print(f"Estado: {m_exp['estado']}")
print(f"Tiempo: {m_exp['tiempo']:.2f} s | brecha certificada: {m_exp['brecha']:.1e}")
print(f"f = {m_exp['obj']:.4f}")
print("Equipo:", ", ".join(inst.names[i] for i in m_exp["equipo"]))
""")

code(r"""
# Verificación cruzada: el modelo de arriba y el del paquete (src/champions_opt/milp.py) deben dar el mismo valor,
# y ese valor debe coincidir con la función objetivo evaluada directamente sobre el equipo.
m_pkg = solve_milp(inst, time_limit=120)
print(f"modelo del cuaderno: f = {m_exp['obj']:.6f}")
print(f"modelo del paquete : f = {m_pkg['obj']:.6f}")
print(f"f(equipo) evaluada  : f = {f_team(inst, m_exp['equipo']):.6f}")
assert abs(m_exp["obj"] - m_pkg["obj"]) < 1e-6 and abs(m_exp["obj"] - f_team(inst, m_exp["equipo"])) < 1e-6
print("Coinciden.")
""")

# =====================================================================================================
md(r"""
## 4. Validación: MILP frente a enumeración ($n=30$)

Con 30 candidatos hay $\binom{30}{6}=593\,775$ equipos y se pueden evaluar todos. Si el MILP está bien formulado, su óptimo debe ser igual
al de la enumeración en cualquier configuración. Se prueban seis: $\lambda\in\{0,1,3\}$ y $\mu\in\{1,2\}$. La última columna cuenta en cuántas de
las 30 ejecuciones el recocido simulado encuentra ese óptimo.
""")

code(r"""
sa_kw = dict(cooling=0.95, per_level_mult=6, patience=25)   # calibrados en un piloto aparte (artículo, sección IV)
inst30 = build_instance(dex, meta, Params(n=30))

filas = []
for lam in (0.0, 1.0, 3.0):
    for mu in (1, 2):
        ins = inst30.with_(lam=lam, mu=mu)
        bf = enumerate_optimum(ins)
        mi = solve_milp(ins, time_limit=60)
        gr = greedy(ins)
        sa = [simulated_annealing(ins, seed=s, **sa_kw)["obj"] for s in range(30)]
        filas.append({"λ": lam, "μ": mu, "Enumeración": bf["obj"], "MILP": mi["obj"],
                      "¿Igual?": "sí" if abs(bf["obj"] - mi["obj"]) < 1e-9 else "NO",
                      "t enum. (s)": bf["tiempo"], "t MILP (s)": mi["tiempo"], "Voraz": gr["obj"],
                      "SA en el óptimo": f"{sum(v >= bf['obj'] - 1e-9 for v in sa)}/30"})
val = pd.DataFrame(filas)
display(val)
print(f"Equipos evaluados por la enumeración: {bf['evaluados']:,}".replace(",", "."), "| factibles con μ =", ins.params.mu, ":", f"{bf['factibles']:,}".replace(",", "."))
print("MILP = enumeración en", int((val["¿Igual?"] == "sí").sum()), "de", len(val), "configuraciones.")
""")

md(r"""
Con $\lambda=0$ y $\mu=2$ puede haber dos equipos distintos con el mismo valor (un empate); por eso la comparación se hace por **valor** y no por equipo.
""")

# =====================================================================================================
md(r"""
## 5. Comparación: MILP, recocido simulado y voraz

**Recocido simulado.** Una solución es un equipo de seis. El vecino cambia un miembro por un no miembro y se descartan los intercambios que violan
las reglas (ecuaciones 2 y 3), así siempre se explora el espacio factible. Se acepta un empeoramiento $\Delta<0$ con probabilidad $e^{\Delta/T}$.
La temperatura inicial acepta cerca del 80 % de los empeoramientos de una muestra, el enfriamiento es geométrico ($T\leftarrow0{,}95\,T$) con $6n$ movimientos
por nivel, y se detiene tras 25 niveles sin mejora. Se hacen 30 semillas.

**Voraz.** Seis veces agrega el candidato factible que más sube $f$. Es la línea base.

### 5.1 El recocido escrito paso a paso

Igual que con el MILP, primero se escribe el recocido de forma directa, sin la evaluación incremental del paquete
(`src/champions_opt/sa.py`), para que se vea cada pieza: arranque factible, vecindario que respeta las reglas, temperatura inicial,
criterio de Metrópolis y regla de parada. Es más lento que la versión del paquete, pero debe llegar a valores parecidos.
""")

code(r"""
def recocido(inst, semilla=0, enfriamiento=0.95, mult_nivel=6, paciencia=25, acept0=0.8, t_min=1e-3):
    p, rng = inst.params, np.random.default_rng(semilla)
    A, S, w, lam_c = inst.A, inst.S, inst.omega, inst.params.lam / inst.params.syn_norm
    sup = np.triu_indices(p.K, 1)

    def factible(eq):                                   # reglas (2) y (3): especies distintas y a lo sumo μ megas
        return len(set(inst.species[eq])) == len(eq) and inst.is_mega[eq].sum() <= p.mu

    def valor(eq):                                      # f(x) evaluada directamente sobre el equipo
        z = np.minimum(1.0, A[eq].sum(axis=0) / p.r)
        return float(w @ z) + lam_c * S[np.ix_(eq, eq)][sup].sum()

    def vecino(eq):                                     # cambia un miembro por un no miembro, solo si sigue factible
        while True:
            nuevo = int(rng.integers(inst.n))
            if nuevo in eq:
                continue
            cand = eq.copy()
            cand[int(rng.integers(p.K))] = nuevo
            if factible(cand):
                return cand

    eq = []                                             # arranque: un equipo factible aleatorio
    for i in rng.permutation(inst.n):
        if len(eq) < p.K and factible(eq + [int(i)]):
            eq.append(int(i))
    f = valor(eq)

    deltas = np.array([valor(vecino(eq)) - f for _ in range(300)])     # temperatura inicial: acepta cerca del 80 %
    T0 = T = np.mean(-deltas[deltas < 0]) / -np.log(acept0)            # de los empeoramientos de una muestra
    mejor_f, mejor_eq, sin_mejora, historial = f, eq.copy(), 0, []
    while T > t_min * T0 and sin_mejora < paciencia:
        mejoro = False
        for _ in range(mult_nivel * inst.n):
            cand = vecino(eq)
            fc = valor(cand)
            if fc >= f or rng.random() < np.exp((fc - f) / T):         # criterio de Metrópolis
                eq, f = cand, fc
                if f > mejor_f + 1e-12:
                    mejor_f, mejor_eq, mejoro = f, eq.copy(), True
        sin_mejora = 0 if mejoro else sin_mejora + 1
        historial.append(mejor_f)
        T *= enfriamiento                                               # enfriamiento geométrico
    return {"equipo": sorted(mejor_eq), "obj": mejor_f, "niveles": len(historial), "historial": historial}

t0 = time.perf_counter()
propios = [recocido(inst, semilla=s) for s in range(5)]
t_propio = (time.perf_counter() - t0) / 5
for s, r_ in enumerate(propios):
    assert abs(r_["obj"] - f_team(inst, r_["equipo"])) < 1e-9            # la evaluación directa coincide con f_team
    print(f"semilla {s}: f = {r_['obj']:.4f} ({100 * r_['obj'] / m_exp['obj']:5.1f} % del óptimo del MILP), {r_['niveles']} niveles")
print(f"Tiempo medio por semilla: {t_propio:.1f} s (sin evaluación incremental)")
""")

md(r"""
### 5.2 Comparación en la instancia por defecto ($n=100$)

Ahora con las implementaciones del paquete: el MILP, 30 semillas del recocido (con evaluación incremental en $O(m)$ por movimiento) y el voraz.
""")

code(r"""
m100 = solve_milp(inst, time_limit=120)
g100 = greedy(inst)
sa100 = [simulated_annealing(inst, seed=s, **sa_kw) for s in range(30)]
vsa = np.array([r["obj"] for r in sa100])
mejor = max(m100["obj"], g100["obj"], vsa.max())

comp = pd.DataFrame([
    {"Método": "MILP (HiGHS)", "f": m100["obj"], "Dif. con el mejor (%)": 100 * (mejor - m100["obj"]) / mejor,
     "Tiempo (s)": m100["tiempo"], "Nota": f"óptimo certificado (brecha {m100['brecha']:.0e})"},
    {"Método": "Recocido simulado (media de 30)", "f": vsa.mean(), "Dif. con el mejor (%)": 100 * (mejor - vsa.mean()) / mejor,
     "Tiempo (s)": np.mean([r["tiempo"] for r in sa100]), "Nota": f"{int((vsa >= mejor - 1e-9).sum())}/30 semillas llegan al mejor"},
    {"Método": "Voraz", "f": g100["obj"], "Dif. con el mejor (%)": 100 * (mejor - g100["obj"]) / mejor,
     "Tiempo (s)": g100["tiempo"], "Nota": "línea base"},
])
display(comp)

fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
h = np.array(sa100[0]["historial"]) / mejor * 100
ax[0].plot(h, color=NARANJA, marker="s", ms=3, lw=1.5)
ax[0].axhline(100 * g100["obj"] / mejor, color=MORADO, ls="--", lw=1.3, label="voraz")
ax[0].set(title="Convergencia del recocido (semilla 0)", xlabel="nivel de temperatura", ylabel="mejor valor (% del mejor conocido)")
ax[0].legend(frameon=False)
ax[1].scatter(np.arange(30), 100 * vsa / mejor, color=NARANJA, marker="s", s=22)
ax[1].axhline(100, color=AZUL, lw=1.3, label="MILP (óptimo)")
ax[1].set(title="Valor final de cada una de las 30 semillas", xlabel="semilla", ylabel="% del mejor conocido")
ax[1].legend(frameon=False, loc="center left")
fig.tight_layout()
""")

md(r"""
**Escalamiento (12 instancias reales).** Repetir la comparación para $n$ de 30 a 287 y $\lambda\in\{1,3\}$ toma unos 15 minutos (el MILP tiene un límite de 120 s por instancia),
así que aquí se leen los resultados ya calculados, los mismos de la Tabla II y la Fig. 1 del artículo.
""")

code(r"""
res = json.loads((RAIZ / "resultados" / "experimentos_e1_e2.json").read_text(encoding="utf-8"))
e2 = pd.DataFrame(res["e2"])
e2["SA en el mejor"] = [f"{sum(v >= r['mejor_conocido'] - 1e-9 for v in r['sa_valores'])}/30" for r in res["e2"]]
dif = lambda col: 100 * (e2["mejor_conocido"] - e2[col]) / e2["mejor_conocido"]
esc = pd.DataFrame({
    "λ": e2["lam"], "n": e2["n"], "|P|": e2["pares"],
    "MILP f": e2["milp"], "MILP t (s)": e2["milp_t"],
    "¿óptimo certificado?": ["sí" if r["milp_estado"] == 0 else "no (límite de 120 s)" for r in res["e2"]],
    "Voraz dif. (%)": dif("greedy"), "SA media dif. (%)": dif("sa_media"), "SA en el mejor": e2["SA en el mejor"],
    "mejor conocido": e2["mejor_conocido"],
}).sort_values(["λ", "n"]).reset_index(drop=True)
display(esc)
print("Entorno de esos experimentos:", res["entorno"]["cpu"], "con", res["entorno"]["nucleos"], "núcleos | SciPy", res["entorno"]["scipy"])

fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
for lam, ls in ((1.0, "-"), (3.0, "--")):
    s = e2[e2["lam"] == lam].sort_values("n")
    ax[0].plot(s["n"], s["milp_t"], color=AZUL, ls=ls, marker="o", label=f"MILP, λ={lam:g}")
    ax[0].plot(s["n"], s["sa_t"], color=NARANJA, ls=ls, marker="s", label=f"Recocido, λ={lam:g}")
    ax[0].plot(s["n"], s["greedy_t"], color=MORADO, ls=ls, marker="^", label=f"Voraz, λ={lam:g}")
    for col, c, mk in (("milp", AZUL, "o"), ("sa_media", NARANJA, "s"), ("greedy", MORADO, "^")):
        d = 100 * (s["mejor_conocido"] - s[col]) / s["mejor_conocido"]
        ax[1].plot(s["n"], d, color=c, ls=ls, marker=mk)
ax[0].axhline(120, color="gray", ls=":", lw=1); ax[0].text(31, 135, "límite del MILP (120 s)", fontsize=8, color="gray")
ax[0].set(yscale="log", xlabel="candidatos n", ylabel="tiempo (s)", title="Tiempo de cómputo")
ax[0].legend(frameon=False, fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.18))
ax[1].set(xlabel="candidatos n", ylabel="diferencia con el mejor conocido (%)", title="Calidad (menos es mejor)")
fig.tight_layout()
""")

md(r"""
**Lectura.** El MILP certifica el óptimo hasta $n=200$ y también con $n=287$ cuando $\lambda=1$ (casi en el límite de tiempo). Con $n=287$ y $\lambda=3$
llega al límite de 120 s sin cerrar la brecha y su mejor solución queda por debajo de la del recocido y del voraz. El recocido es robusto y tarda segundos.
El voraz pierde mucho desde $n=100$ porque es miope: elige por cobertura inmediata y no ve la sinergia que se forma después.

### 5.3 Pruebas estadísticas

Siguiendo a Derrac et al. (2011), se aplica la prueba de Friedman a los tres métodos sobre las 12 instancias y luego la de Wilcoxon por pares.
Las instancias comparten el metajuego y están anidadas, así que los valores $p$ son orientativos.
""")

code(r"""
from scipy import stats
M = np.array([[r["milp"], r["sa_media"], r["greedy"]] for r in res["e2"]])
fr = stats.friedmanchisquare(*M.T)
print(f"Friedman: χ² = {fr.statistic:.2f}, p = {fr.pvalue:.3f}  (k = 3 métodos, N = {len(M)} instancias)")
for nombre, a, b in (("recocido vs voraz", 1, 2), ("MILP vs recocido", 0, 1), ("MILP vs voraz", 0, 2)):
    print(f"Wilcoxon, {nombre:17s}: p = {stats.wilcoxon(M[:, a], M[:, b]).pvalue:.3f}")
""")

md(r"""
### 5.4 Facilidad de uso

La comparación también pide facilidad de uso. Se mide con lo que costó cada método en este proyecto: cuánto código, cuántos parámetros hubo que
calibrar, qué hay que tocar para agregar una regla y qué garantías entrega.
""")

code(r"""
lineas = lambda archivo: sum(1 for _ in open(RAIZ / "src" / "champions_opt" / archivo, encoding="utf-8"))
uso = pd.DataFrame({
    "MILP": [lineas("milp.py"), "ninguno (límite de tiempo y brecha)", "una restricción lineal", "óptimo certificado y cota",
             "precios sombra", "difícil de anticipar"],
    "Recocido": [lineas("sa.py"), "6 (T0, enfriamiento, movimientos por nivel, paciencia, Tmin, semillas)",
                 "cambiar el chequeo de vecinos y el arranque", "ninguna", "historial de convergencia", "predecible"],
    "Voraz": [lineas("greedy.py"), "ninguno", "cambiar el chequeo de factibilidad", "ninguna", "—", "inmediato"],
}, index=["Líneas de código", "Parámetros a calibrar", "Agregar una regla", "Garantía", "Información extra", "Tiempo"])
display(uso)
""")

# =====================================================================================================
md(r"""
## 6. Por qué el MILP se vuelve lento: la relajación lineal

La literatura de la mochila cuadrática (Pisinger, 2007; Galli et al., 2025) advierte que la linealización estándar del término cuadrático da cotas
débiles. Para comprobarlo se resuelve la **relajación lineal** de (P): las mismas restricciones, pero con $x_i\in[0,1]$. Su valor es una cota superior
del óptimo; cuanto más lejos esté y más variables queden fraccionarias, más tiene que ramificar el solver.
""")

code(r"""
lp = solve_milp(inst, relajar=True)
frac = int(((lp["x_frac"] > 1e-6) & (lp["x_frac"] < 1 - 1e-6)).sum())
print(f"n = 100, λ = 1: cota de la relajación = {lp['cota_lp']:.4f} | óptimo = {m_exp['obj']:.4f} "
      f"| brecha en la raíz = {100 * (lp['cota_lp'] - m_exp['obj']) / m_exp['obj']:.1f} % | x fraccionarias: {frac} de {inst.n}")

rel = pd.DataFrame(json.loads((RAIZ / "resultados" / "relajacion_lp.json").read_text(encoding="utf-8")))
rel["brecha raíz (%)"] = 100 * rel["brecha_raiz"]
display(rel[["lam", "n", "cota_lp", "mejor", "brecha raíz (%)", "x_fraccionarias", "t_lp"]]
        .rename(columns={"lam": "λ", "cota_lp": "cota LP", "mejor": "mejor conocido", "x_fraccionarias": "x fracc.", "t_lp": "t LP (s)"}))

fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
for lam, ls in ((1.0, "-"), (3.0, "--")):
    s = rel[rel["lam"] == lam]
    ax[0].plot(s["n"], s["brecha raíz (%)"], color=AZUL, ls=ls, marker="o", label=f"λ = {lam:g}")
    ax[1].plot(s["n"], s["x_fraccionarias"], color=NARANJA, ls=ls, marker="s", label=f"λ = {lam:g}")
ax[0].set(xlabel="candidatos n", ylabel="(cota LP − mejor) / mejor (%)", title="Brecha de la relajación en la raíz")
ax[1].set(xlabel="candidatos n", ylabel="variables x fraccionarias", title="Qué tan fraccionaria es la relajación")
for a in ax:
    a.legend(frameon=False)
fig.tight_layout()
""")

md(r"""
**Lectura.** Con $n\le150$ la relajación queda cerca del óptimo y casi entera (8 a 14 variables fraccionarias), y el MILP cierra en segundos.
Con $n=287$ y $\lambda=3$ la cota queda 9,4 % arriba y 244 de las 287 variables son fraccionarias. La relajación se resuelve en segundos,
así que el tiempo se va en ramificar: por eso el MILP no converge en 120 s en esa instancia.
""")

# =====================================================================================================
md(r"""
## 7. Equipo recomendado, ficha y precios sombra

Equipo óptimo de la instancia por defecto, con el objeto, la habilidad, la naturaleza, los Stat Points y los movimientos más frecuentes de cada miembro
(Smogon los reporta por separado, así que se asume independencia entre ellos).
""")

code(r"""
team = m_exp["equipo"]
nombres = [inst.names[i] for i in team]
cob, sin = evaluate_parts(inst, team)
print("Equipo:", ", ".join(nombres))
print(f"f = {f_team(inst, team):.4f} | cobertura ponderada = {cob:.3f} | sinergia normalizada = {sin / p.syn_norm:.3f}")

hoja = build_sheet(dex, meta, nombres)
ficha = pd.DataFrame([{
    "Pokémon": h["pokemon"], "Objeto": h["objeto"], "Habilidad": h["habilidad"], "Naturaleza": h["naturaleza"],
    "Stat Points": " / ".join(f"{v} {k}" for k, v in h["stat_points"].items() if v),
    "Movimientos": ", ".join(h["movimientos"])} for h in hoja])
display(ficha)
print("Objetos distintos (Item Clause):", len({h["objeto"] for h in hoja}) == len(hoja))
print("Cada miembro lleva su objeto más frecuente:", all(h["objeto"] == h["objeto_favorito"] for h in hoja))
print()
print(to_showdown_paste(hoja))
""")

md(r"""
**Precios sombra.** Con el equipo fijo, la restricción (4) de cada amenaza no saturada ($z_j<1$) tiene un precio $\pi_j=\omega_j/r$: lo que subiría el objetivo
por cada unidad de respuesta adicional. Las amenazas saturadas ($z_j=1$) tienen precio cero. Es un indicador **local**: no asegura que cambiar a alguien por
la mejor respuesta externa mejore $f$, porque eso depende de lo que se pierda en cobertura y sinergia.
""")

code(r"""
z = np.minimum(1.0, inst.A[team].sum(axis=0) / p.r)
pi = np.where(z < 1.0, inst.omega / p.r, 0.0)
print(f"{int((z >= 1.0 - 1e-12).sum())} de {inst.T} amenazas están saturadas (z_j = 1, precio cero).")

en_equipo = set(inst.species[team])
afuera = [i for i in range(inst.n) if i not in team and inst.species[i] not in en_equipo]
orden = np.argsort(-pi)[:6]
precios = pd.DataFrame({
    "Amenaza": [inst.threat_names[j] for j in orden], "ω_j": inst.omega[orden], "z_j": z[orden], "π_j": pi[orden],
    "Mejor respuesta fuera del equipo": [inst.names[afuera[int(np.argmax(inst.A[afuera, j]))]] for j in orden]})
display(precios)
""")

md(r"""
**Comprobación con el solver.** Los precios de arriba salen de la fórmula $\pi_j=\omega_j/r$. Para verificarlos se fija el equipo, se resuelve el
problema lineal que queda en $z$ con HiGHS (`scipy.optimize.linprog`) y se leen sus variables duales. Deben coincidir con la fórmula.
""")

code(r"""
from scipy.optimize import linprog
cov = inst.A[team].sum(axis=0)                     # respuesta total del equipo a cada amenaza
lp_z = linprog(-inst.omega, A_ub=p.r * np.eye(inst.T), b_ub=cov, bounds=[(0, 1)] * inst.T, method="highs")
pi_highs = -lp_z.ineqlin.marginals                 # linprog minimiza: el dual del máximo es el negativo
print(f"Cobertura con el equipo fijo: {-lp_z.fun:.4f} (la cobertura ponderada del equipo es {cob:.4f})")
print(f"Máxima diferencia entre π_j de la fórmula y los duales de HiGHS: {np.abs(pi - pi_highs).max():.1e}")
""")

# =====================================================================================================
md(r"""
## 8. Análisis de sensibilidad

### 8.1 Peso de la sinergia $\lambda$

Se resuelve el MILP para varios valores de $\lambda$ y se cuenta cuántos Pokémon del equipo base ($\lambda=1$) cambian.
""")

code(r"""
base = set(team)
filas = []
for lam in (0, 0.05, 0.1, 0.25, 0.5, 1, 2, 3):
    ins = inst.with_(lam=lam)
    r_ = solve_milp(ins, time_limit=60)
    c_, s_ = evaluate_parts(ins, r_["equipo"])
    filas.append({"λ": lam, "f": r_["obj"], "Cobertura": c_, "Sinergia": s_ / p.syn_norm,
                  "Cambian": len(set(r_["equipo"]) - base),
                  "Entran": ", ".join(sorted(inst.names[i] for i in set(r_["equipo"]) - base)) or "—",
                  "t (s)": r_["tiempo"]})
sens = pd.DataFrame(filas)
display(sens)

fig, ax = plt.subplots(figsize=(6.4, 3.8))
x = np.arange(len(sens))
ax.plot(x, sens["Cobertura"], color=AZUL, marker="o", label="cobertura")
ax.plot(x, sens["Sinergia"], color=NARANJA, marker="s", ls="--", label="sinergia (normalizada)")
ax.set_xticks(x, [f"{l:g}\n[{c}]" for l, c in zip(sens["λ"], sens["Cambian"])])
ax.set(xlabel="λ   [Pokémon que cambian frente a λ = 1]", ylim=(0, 1.05), title="Cobertura y sinergia del equipo óptimo")
ax.legend(frameon=False)
fig.tight_layout()
""")

md(r"""
**Lectura.** $\lambda$ es el parámetro que más mueve la decisión: con $\lambda=0$ el equipo cubre más pero casi sin sinergia y cambian cuatro miembros;
entre $0{,}25$ y $0{,}5$ cambia uno; desde $\lambda=1$ el equipo es el mismo. La zona de transición queda entre $0{,}1$ y $1$.

### 8.2 Los demás parámetros

Se varía un parámetro a la vez desde la configuración base y se resuelve con el MILP. Interesa la **decisión**: cuántos Pokémon del equipo
base cambian y cuáles entran. También se mide qué fracción de las parejas candidato-amenaza supera el umbral $\tau$, porque explica por qué
algunos parámetros casi no mueven el equipo.
""")

code(r"""
variaciones = {"m": (20, 35, 50, 75, 100), "r": (1.0, 2.0, 3.0), "tau": (0.0, 0.5, 0.75, 0.9),
               "beta": (0.25, 0.5, 0.75), "mu": (1, 2, 6), "n": (30, 60, 100, 150, 200)}
filas, apariciones = [], {}
for par, valores in variaciones.items():
    for v in valores:
        ins = build_instance(dex, meta, Params(**{par: v}))
        r_ = solve_milp(ins, time_limit=120)
        eq = [ins.names[i] for i in r_["equipo"]]
        for x in eq:
            apariciones[x] = apariciones.get(x, 0) + 1
        c_, s_ = evaluate_parts(ins, r_["equipo"])
        filas.append({"Parámetro": par, "Valor": v, "f": r_["obj"], "Cobertura": c_, "Sinergia": s_ / ins.params.syn_norm,
                      "Pares sobre τ": (ins.A > 0).mean(), "Cambian": len(set(eq) - set(nombres)),
                      "Entran": ", ".join(sorted(set(eq) - set(nombres))) or "—", "t (s)": r_["tiempo"]})
otros = pd.DataFrame(filas)
display(otros)

total = len(otros)
print(f"Apariciones en los {total} equipos óptimos del barrido:")
for x, k in sorted(apariciones.items(), key=lambda t: -t[1])[:9]:
    print(f"  {x:18s} {k:2d}/{total}" + ("   (equipo base)" if x in nombres else ""))
""")

md(r"""
**Lectura.** El equipo es estable frente a $m$ y $\tau$, pero por una razón poco halagadora: con $\tau=0{,}9$ casi ninguna pareja supera el umbral,
la cobertura se desploma y el equipo lo decide la sinergia. Que la recomendación no cambie no prueba que sea buena, solo que el modelo es insensible allí.
En cambio, $r=3$, $\beta=0{,}75$, el límite de megas y $n$ sí cambian uno o dos miembros; el más sensible es Grimmsnarl.

### 8.3 Mes de los datos

Se repite la instancia por defecto con las estadísticas de **septiembre** de 2026 (mismo corte de 1630) para ver si el equipo depende del mes.
""")

code(r"""
meta_sep = load_chaos(RAIZ / "data" / "smogon" / "2026-09-1630.json")
ins_sep = build_instance(dex, meta_sep, Params())
r_sep = solve_milp(ins_sep, time_limit=120)
eq_sep = [ins_sep.names[i] for i in r_sep["equipo"]]
print(f"Septiembre: {miles(meta_sep.batallas)} batallas | f = {r_sep['obj']:.4f}")
print("Equipo:", ", ".join(eq_sep))
print("Comparte con octubre:", ", ".join(sorted(set(eq_sep) & set(nombres))))
print("Entran:", ", ".join(sorted(set(eq_sep) - set(nombres))), "| Salen:", ", ".join(sorted(set(nombres) - set(eq_sep))))
""")

# =====================================================================================================
md(r"""
## 9. Costo de las reglas

Cada variante cambia una regla del modelo y se resuelve de nuevo. $\Delta f$ es la diferencia con el equipo base. Son diferencias **en el objetivo del modelo**,
no en tasa de victorias.
""")

code(r"""
from dataclasses import replace
variantes = [("Equipo óptimo (base)", inst),
             ("Sin regla de especie", replace(inst, species=np.arange(inst.n))),   # cada candidato es su propia especie
             ("Una sola mega (μ = 1)", inst.with_(mu=1)), ("Sin límite de megas (μ = 6)", inst.with_(mu=6)),
             ("5 Pokémon (K = 5)", inst.with_(K=5)), ("7 Pokémon (K = 7)", inst.with_(K=7))]
filas = []
for nombre, ins in variantes:
    r_ = solve_milp(ins, time_limit=60)
    filas.append({"Variante": nombre, "f": r_["obj"], "Δf": round(r_["obj"] - m_exp["obj"], 8) + 0.0,
                  "Entran": ", ".join(sorted(inst.names[i] for i in set(r_["equipo"]) - base)) or "—",
                  "Salen": ", ".join(sorted(inst.names[i] for i in base - set(r_["equipo"]))) or "—"})
g_ = greedy(inst)
filas.append({"Variante": "Heurística voraz", "f": g_["obj"], "Δf": round(g_["obj"] - m_exp["obj"], 8) + 0.0,
              "Entran": ", ".join(sorted(inst.names[i] for i in set(g_["equipo"]) - base)) or "—",
              "Salen": ", ".join(sorted(inst.names[i] for i in base - set(g_["equipo"]))) or "—"})
display(pd.DataFrame(filas))
""")

md(r"""
La regla de especie y la de objetos no restringen el óptimo en estos datos (arriba, sin la de especie el equipo es el mismo; en la sección 7, cada miembro lleva su objeto
más frecuente y son todos distintos). El límite de megas y el tamaño del equipo sí cuestan.
""")

# =====================================================================================================
md(r"""
## 10. Modo rival

Si se conoce el equipo rival, el parámetro $\alpha\in[0,1]$ reparte el peso de las amenazas entre el metajuego ($1-\alpha$) y ese rival ($\alpha$).
Aquí los rivales son **sintéticos**: un Pokémon ancla y sus cinco compañeros más frecuentes, con sus cuatro movimientos más usados. Para cada equipo recomendado se
mide la cobertura del rival y la del metajuego.
""")

code(r"""
filas = []
for ancla in ("Sneasler", "Charizard-Mega-Y", "Archaludon"):
    rival = rival_desde_ancla(dex, meta, ancla)
    inst_rival = build_instance(dex, meta, Params(alpha=1.0), rival=rival)      # solo amenazas del rival
    for alpha in (0.0, 0.5, 1.0):
        ins = inst if alpha == 0 else build_instance(dex, meta, Params(alpha=alpha), rival=rival)
        r_ = solve_milp(ins, time_limit=60)
        filas.append({"Rival (ancla)": ancla, "α": alpha,
                      "Cobertura del rival": evaluate_parts(inst_rival, r_["equipo"])[0],
                      "Cobertura del metajuego": evaluate_parts(inst, r_["equipo"])[0],
                      "Entran": ", ".join(sorted(inst.names[i] for i in set(r_["equipo"]) - base)) or "—"})
display(pd.DataFrame(filas))
""")

# =====================================================================================================
md(r"""
## 11. Usarlo con tus propias condiciones

La función `recomendar` arma la instancia con los parámetros que elijas y devuelve el equipo óptimo. `fijar` obliga a incluir Pokémon y `excluir` los prohíbe.
También acepta cualquier parámetro de `Params` (`n`, `m`, `r`, `tau`, `beta`, `lam`, `mu`, `alpha`, `K`). Ejemplo: el mejor equipo que **incluya a Sneasler** y
**no use a Archaludon**.
""")

code(r"""
def recomendar(fijar=(), excluir=(), rival=None, limite=120.0, **parametros):
    ins = build_instance(dex, meta, Params(**parametros), rival=rival, fixed=tuple(fijar), excluded=tuple(excluir))
    r_ = solve_milp(ins, time_limit=limite)
    cob_, sin_ = evaluate_parts(ins, r_["equipo"])
    return {"equipo": [ins.names[i] for i in r_["equipo"]], "f": r_["obj"], "cobertura": cob_,
            "sinergia": sin_ / ins.params.syn_norm, "tiempo_s": r_["tiempo"]}

out = recomendar(fijar=("Sneasler",), excluir=("Archaludon",))
for k, v in out.items():
    print(f"{k:10s}", v if not isinstance(v, float) else round(v, 4))
""")

md(r"""
## Límites del modelo

- La cobertura usa **tipos y movimientos frecuentes**; no simula batallas ni considera velocidad, habilidades o clima.
- El uso en Smogon mide **popularidad**, no fuerza; la muestra son jugadores con calificación de 1630 o más.
- La sinergia es **co-ocurrencia** en equipos reales y puede reproducir modas.
- $\tau$, $\beta$ y $r$ son decisiones de modelado sin datos para calibrarlas; la sensibilidad muestra su efecto, no cuál es el correcto.
- Los rivales del modo rival son sintéticos y solo se probó un corte de calificación (1630) en dos meses.
- No se validó contra resultados de torneos: los resultados valen **dentro del modelo**.

Código fuente: `src/champions_opt/` · artículo: `articulo/main.tex` · reproducir todo: `README.md`.

## 12. Conclusiones

1. **El modelo se resuelve de forma exacta.** El MILP coincide con la enumeración en las seis configuraciones de validación y, con $n=100$,
   certifica el óptimo en menos de un segundo. Los precios sombra de la fórmula coinciden con los duales de HiGHS.
2. **Cada método tiene su lugar.** El MILP es el más fácil de escribir y de modificar, y da certificado y precios sombra, pero su tiempo crece mucho
   con $n$ y $\lambda$ porque la relajación lineal se vuelve muy fraccionaria. El recocido no certifica nada, pero queda a menos de 1 % del óptimo
   en promedio y tarda segundos. El voraz solo sirve como línea base: no ve el valor de un par hasta tener a sus dos miembros.
3. **La recomendación es estable donde importa.** Para octubre de 2026 el equipo es de lluvia (Archaludon, Pelipper, Golisopod-Mega, Grimmsnarl,
   Basculegion-F y Swampert-Mega) y se mantiene para $\lambda\ge1$; cambia con el peso de la sinergia, el límite de megas y un rival concreto.
4. **Frente a la literatura.** Como en los trabajos sobre MOBA y Pokémon, la sinergia cambia el equipo. A diferencia de los trabajos sobre Pokémon GO,
   aquí hay un óptimo certificado contra el cual medir la metaheurística.
5. **Falta validarlo por fuera del modelo**, con resultados de torneos o con simulación de batallas.
""")


# =====================================================================================================
# Ejecución de las celdas (sin Jupyter) y escritura del .ipynb
# =====================================================================================================
def _texto(s: str) -> list[str]:
    return s.splitlines(keepends=True) if s else []


class Ejecutor:
    def __init__(self):
        self.ns: dict = {"__name__": "__main__"}
        self.salidas: list[dict] = []
        self.buf_out = io.StringIO()
        self.buf_err = io.StringIO()
        self.cuenta = 0
        self.ns["display"] = self.display

    def _vaciar(self):
        for nombre, buf in (("stdout", self.buf_out), ("stderr", self.buf_err)):
            txt = buf.getvalue()
            if txt:
                self.salidas.append({"output_type": "stream", "name": nombre, "text": _texto(txt)})
                buf.seek(0); buf.truncate(0)

    def _datos(self, obj) -> dict:
        d = {"text/plain": _texto(repr(obj))}
        if hasattr(obj, "_repr_html_"):
            html = obj._repr_html_()
            if html:
                d["text/html"] = _texto(html)
        return d

    def display(self, obj):
        self._vaciar()
        self.salidas.append({"output_type": "display_data", "data": self._datos(obj), "metadata": {}})

    def _figuras(self):
        for num in plt.get_fignums():
            fig = plt.figure(num)
            b = io.BytesIO()
            fig.savefig(b, format="png", dpi=110, bbox_inches="tight")
            self._vaciar()
            self.salidas.append({"output_type": "display_data", "metadata": {},
                                 "data": {"image/png": base64.b64encode(b.getvalue()).decode(),
                                          "text/plain": [f"<Figure size {int(fig.get_figwidth()*110)}x{int(fig.get_figheight()*110)}>"]}})
            plt.close(fig)

    def correr(self, fuente: str):
        self.cuenta += 1
        self.salidas = []
        arbol = ast.parse(fuente)
        ultima = None
        if arbol.body and isinstance(arbol.body[-1], ast.Expr):
            ultima = ast.Expression(arbol.body.pop().value)
        with contextlib.redirect_stdout(self.buf_out), contextlib.redirect_stderr(self.buf_err):
            exec(compile(arbol, "<celda>", "exec"), self.ns)
            valor = eval(compile(ultima, "<celda>", "eval"), self.ns) if ultima is not None else None
        if valor is not None:
            self._vaciar()
            self.salidas.append({"output_type": "execute_result", "execution_count": self.cuenta,
                                 "data": self._datos(valor), "metadata": {}})
        self._figuras()
        self._vaciar()
        return self.salidas, self.cuenta


def main():
    DESTINO.parent.mkdir(exist_ok=True)
    os.chdir(DESTINO.parent)          # se prueba abriendo el cuaderno desde notebooks/
    ej = Ejecutor()
    celdas = []
    t_total = time.perf_counter()
    for k, (tipo, fuente) in enumerate(CELDAS):
        cid = f"c{k:03d}a{zlib.crc32(fuente.encode()) % 10**4:04d}"
        if tipo == "markdown":
            celdas.append({"cell_type": "markdown", "id": cid, "metadata": {}, "source": _texto(fuente)})
            continue
        t0 = time.perf_counter()
        try:
            salidas, n = ej.correr(fuente)
        except Exception:
            print(f"--- falló la celda {k} ---\n{fuente}\n", file=sys.stderr)
            traceback.print_exc()
            sys.exit(1)
        print(f"celda {k:2d} ({tipo}) ok en {time.perf_counter() - t0:5.1f} s", file=sys.stderr)
        celdas.append({"cell_type": "code", "id": cid, "metadata": {}, "execution_count": n,
                       "outputs": salidas, "source": _texto(fuente)})
    nb = {"cells": celdas,
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                       "language_info": {"name": "python", "version": sys.version.split()[0]}},
          "nbformat": 4, "nbformat_minor": 5}
    DESTINO.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"escrito {DESTINO.relative_to(RAIZ)} ({DESTINO.stat().st_size / 1e3:.0f} kB) en {time.perf_counter() - t_total:.0f} s",
          file=sys.stderr)


if __name__ == "__main__":
    main()
