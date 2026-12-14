#!/usr/bin/env python3
"""Genera articulo/referencias.tex (orden de primera cita, estilo IEEE) y articulo/anexo_matriz.tex
a partir de las claves \\cite{...} de articulo/main.tex y de scripts/refs_data.py."""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from refs_data import REFS  # noqa: E402

texto = (RAIZ / "articulo/main.tex").read_text(encoding="utf-8")
cuerpo = texto.split(r"\begin{thebibliography}")[0].split(r"\input{referencias}")[0]
orden = []
for m in re.finditer(r"\\cite\{([^}]*)\}", cuerpo):
    for k in (x.strip() for x in m.group(1).split(",")):
        if k not in REFS:
            sys.exit(f"clave desconocida: {k}")
        if k not in orden:
            orden.append(k)
sin_citar = [k for k in REFS if k not in orden]
if sin_citar:
    print("AVISO, definidas pero no citadas:", sin_citar)

def esc(t):
    return re.sub(r"(?<!\\)%", r"\\%", t)


lin = [r"\begin{thebibliography}{%d}" % len(orden)]
for k in orden:
    lin.append(rf"\bibitem{{{k}}} {REFS[k]['ieee']}")
lin.append(r"\end{thebibliography}")
(RAIZ / "articulo/referencias.tex").write_text("\n".join(lin) + "\n", encoding="utf-8")

# Anexo A: matriz de literatura (solo referencias de literatura citadas, con su número IEEE)
cab = ["Ref.", "Problema", "Modelo", "Método", "Datos", "Conclusión"]
filas = []
for k in orden:
    mt = REFS[k]["matriz"]
    if mt is None:
        continue
    n = orden.index(k) + 1
    filas.append(" & ".join([rf"[{n}]"] + [esc(c) for c in mt]) + r" \\ \hline")
cabecera = [r"\centering\scriptsize", r"\renewcommand{\arraystretch}{1.1}",
            r"\begin{tabular}{|p{0.05\textwidth}|p{0.16\textwidth}|p{0.16\textwidth}|p{0.16\textwidth}|p{0.12\textwidth}|p{0.20\textwidth}|}",
            r"\hline", " & ".join(rf"\textbf{{{c}}}" for c in cab) + r" \\ \hline"]
mitad = (len(filas) + 1) // 2
anexo = []
for k, trozo in enumerate((filas[:mitad], filas[mitad:]), 1):
    anexo += [r"\begin{table}[!ht]", rf"\caption{{Matriz de literatura ({k}/2).}}"] + cabecera + trozo + [r"\end{tabular}", r"\end{table}", ""]
(RAIZ / "articulo/anexo_matriz.tex").write_text("\n".join(anexo) + "\n", encoding="utf-8")
print(len(orden), "referencias;", len(filas), "filas en la matriz")
