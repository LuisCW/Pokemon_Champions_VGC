# Recomendador de equipos para Pokémon Champions VGC (Reglamento M-C)

Proyecto final de Optimización (Universidad Nacional de Colombia, sede Bogotá), «De la literatura al modelo».

**Autores:** Brayan Camilo Gamba Herrera, Diego Alejandro Herrera Cortés y Luis Gabriel Peraza Muñoz.  
**Repositorio:** <https://github.com/LuisCW/Pokemon_Champions_VGC>
El programa elige 6 Pokémon que maximizan la cobertura ponderada de las amenazas del metajuego más un término de
sinergia, respetando las reglas del formato (cláusula de especie, límite de megaevoluciones, objetos distintos).

- **Método exacto:** programación lineal entera mixta con `scipy.optimize.milp` (solver HiGHS).
- **Método heurístico:** recocido simulado (30 semillas) y heurística voraz como línea base.
- **Verificación:** enumeración exhaustiva con n = 30 candidatos (593.775 equipos).
- **Datos:** estadísticas de uso de Smogon (octubre y septiembre de 2026, corte 1630) y datos del simulador
  Pokémon Showdown (commit `c7fa6f1`).

El artículo está en `articulo/` (`main.tex`; compilar en Overleaf con IEEEtran y babel español).
El modelo, paso a paso y con sus salidas, está en el cuaderno `notebooks/modelo_vgc.ipynb` ([abrir en Colab](https://colab.research.google.com/github/LuisCW/Pokemon_Champions_VGC/blob/main/notebooks/modelo_vgc.ipynb)).

## Instalación

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Se probó con Python 3.13, NumPy 2.5.3 y SciPy 1.18.1. PuLP no es necesario.

## Uso rápido

```bash
# Equipo recomendado para el metajuego de octubre (n=100, m=50, λ=1, μ=2)
python scripts/recomendar.py --meta data/smogon/2026-10-1630.json

# Contra un rival concreto (equipo en formato de exportación de Showdown), con α = 0.5
python scripts/recomendar.py --meta data/smogon/2026-10-1630.json --rival rival.txt --alpha 0.5

# Fijar o excluir Pokémon y guardar el equipo en formato Showdown
python scripts/recomendar.py --meta data/smogon/2026-10-1630.json --fijar Archaludon --excluir Incineroar --paste equipo.txt
```

## Cuaderno del modelo

`notebooks/modelo_vgc.ipynb` formula el modelo, lo escribe como MILP con `scipy.optimize.milp`, lo valida contra la enumeración
(n = 30), implementa el recocido paso a paso, lo compara con el MILP y el voraz (con pruebas estadísticas y facilidad de uso), explica con la relajación lineal por qué el MILP se vuelve lento, verifica los precios sombra con los duales de HiGHS y repite la sensibilidad (λ, los demás parámetros y el mes de los datos), el costo de las reglas y el modo rival.
Ábrelo con Jupyter desde la raíz o desde `notebooks/` (`pip install notebook`, luego `jupyter notebook`) y usa «Run All» (unos 3 minutos). En Colab, la primera celda clona el repositorio.
Las salidas guardadas son reales: `python scripts/make_notebook.py` ejecuta las celdas y vuelve a escribir el archivo.

## Reproducir el artículo

```bash
python -m pytest tests/                                   # 27 pruebas (con SMOGON_JSON=data/smogon/2026-10-1630.json)
python scripts/piloto_sa.py data/smogon/2026-10-1630.json && python scripts/piloto_sa.py data/smogon/2026-10-1630.json ronda2   # calibración del recocido
python scripts/run_experimentos.py --datos oct1630=data/smogon/2026-10-1630.json --solo e1,e2
python scripts/run_experimentos.py --datos oct1630=data/smogon/2026-10-1630.json sep1630=data/smogon/2026-09-1630.json --solo e3,e4,e5,e6
python scripts/figuras.py
python scripts/relajacion_lp.py data/smogon/2026-10-1630.json   # cota de la relajación lineal (Discusión), ~15 s
python scripts/gen_bib.py                                  # referencias y anexo A a partir de scripts/refs_data.py
```

Los resultados quedan en `resultados/*.json`, las tablas en `articulo/tablas/` y las figuras en `articulo/figuras/`.
El experimento E2 (comparación a gran escala) tarda unos 15 minutos en un equipo de 2 núcleos.

## Estructura

| Ruta | Contenido |
|---|---|
| `src/champions_opt/` | modelo (`params.py`, `objective.py`), MILP (`milp.py`), recocido (`sa.py`), voraz (`greedy.py`), enumeración (`bruteforce.py`), objetos (`items.py`), ficha y exportación (`export.py`), rivales (`rivales.py`), lectura de datos (`smogon.py`, `dex.py`) |
| `scripts/` | experimentos, figuras, extracción de datos de Showdown (`extraer_showdown.mjs`), generador de bibliografía |
| `data/` | `showdown_champions.json` (especies, tipos, movimientos, aprendizajes) y `smogon/*.json` |
| `tests/` | pruebas: el MILP coincide con la enumeración, factibilidad de recocido y voraz, reglas, lectura de datos |
| `resultados/` | salidas de los experimentos (JSON y registros) |
| `articulo/` | LaTeX del artículo, tablas, figuras y anexos |

## Parámetros del modelo (valores por defecto)

`n=100` candidatos, `m=50` amenazas, `r=2` redundancia, `τ=0.75` umbral de respuesta, `β=0.5` peso defensa/ofensa,
`λ=1` peso de la sinergia, `μ=2` megas por equipo, `α=0` (sin rival), `K=6`.

## Limitaciones

- La cobertura usa solo tipos y movimientos frecuentes; no hay simulación de batallas.
- La sinergia es co-ocurrencia en equipos reales, no causalidad.
- Los rivales del análisis son sintéticos (un ancla y sus compañeros más frecuentes).
- No se validó contra torneos (por ejemplo, Limitless) ni se probaron otros cortes de ranking que 1630.
- El formato de «Stat Points» del archivo exportado sigue el ejemplo de `poke-env`; no se verificó en el Teambuilder.
- El script `descargar_datos.py` no se ejecutó (sin red en el entorno); los datos incluidos se bajaron a mano.
