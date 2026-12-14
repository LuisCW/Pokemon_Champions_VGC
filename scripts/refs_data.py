"""Referencias del artículo: texto IEEE y fila de la matriz de literatura (anexo).

Las filas de la matriz salen del banco de referencias del grupo y de la matriz del Hito 1.
Las referencias 28 y 29 (software y datos) no llevan fila en la matriz.
"""

V = "—"

REFS = {
    "reis2024": dict(
        ieee="S. Reis, R. Novais, L. P. Reis, and N. Lau, ``An adversarial approach for automated Pok\\'emon team building and metagame balance,'' \\emph{IEEE Trans. Games}, vol. 16, no. 2, pp. 365--375, 2024, doi: 10.1109/TG.2023.3273157.",
        matriz=["Automatizar la construcción de equipos y el balance del metajuego.",
                "Enfoque adversarial entre constructores de equipos y un agente balanceador.",
                "Constructores por fuerza individual o con sinergia (metajuego, optimización lineal, búsqueda evolutiva); aprendizaje profundo para predecir resultados.",
                "Simulaciones en el entorno de la VGC AI Competition.",
                "Enfrentan al mejor constructor con el balanceador para medir la diversidad del metajuego."]),
    "angliss2026": dict(
        ieee="C. L. Angliss, J. Cui, J. Hu, A. Rahman, and P. Stone, ``VGC-Bench: Towards mastering diverse team strategies in competitive Pok\\'emon,'' in \\emph{Proc. 25th Int. Conf. Autonomous Agents and Multiagent Systems (AAMAS)}, 2026. [Online]. Available: https://ifaamas.org/Proceedings/aamas2026/pdfs/BOUG5148.pdf",
        matriz=["Lograr agentes que se adapten a equipos y estrategias muy distintos sin reentrenarse.",
                "Banco de pruebas (\\emph{benchmark}) para Pok\\'emon VGC con protocolos de evaluación estandarizados.",
                "Agentes de referencia.",
                "Más de 700.000 registros de batallas humanas; estiman del orden de $10^{139}$ configuraciones de equipo.",
                "Con un solo equipo fijo sus métodos le ganan a un jugador profesional; generalizar entre equipos diversos sigue abierto y la construcción de equipos queda como reto abierto."]),
    "reis2021": dict(
        ieee="S. Reis, L. P. Reis, and N. Lau, ``VGC AI Competition -- A new model of meta-game balance AI competition,'' in \\emph{Proc. IEEE Conf. Games (CoG)}, 2021, pp. 1--8, doi: 10.1109/CoG52621.2021.9618985.",
        matriz=["El balance depende del diseñador y faltan marcos formales para competencias de diseño de juegos.",
                "Marco de competencia con equipos de 6 sin repetidos y fases de selección, batalla, construcción de equipos y balance.",
                "Motor de batalla propio y tres pistas (batalla, VGC y balance); el balance se evalúa con distribuciones de uso y de tasa de victoria.",
                "Sin experimentos: entregan la implementación abierta.",
                "Anuncian la competencia en CoG 2022 con \\emph{baselines}; dejan como trabajo futuro la optimización multiobjetivo y la teoría de juegos evolutiva."]),
    "guimaraes2026": dict(
        ieee="G. B. Guimar\\~aes, R. Contreras, A. Gorg\\^onio, and A. de P. Canuto, ``Pok\\'emon GO team optimization: A comparative study of classic metaheuristic algorithms,'' \\emph{J. Interact. Syst.}, vol. 17, no. 1, pp. 310--324, 2026, doi: 10.5753/jis.2026.6773.",
        matriz=["Elegir el equipo de 3 Pokémon que mejor contrarresta a un rival conocido (Pokémon GO) y ver qué metaheurística rinde mejor.",
                "Optimización combinatoria con \\emph{fitness} de batalla simulada.",
                "Recocido simulado, búsqueda tabú, VNS, genético, colonia de hormigas y búsqueda cuco.",
                "1.000 equipos rivales.",
                "VNS dio el mejor \\emph{fitness} medio; las variantes de recocido simulado fueron las más rápidas con \\emph{fitness} competitivo."]),
    "oliveira2020": dict(
        ieee="S. da Silva Oliveira, G. Silva, A. Gorg\\^onio, C. A. S. Barreto, A. de P. Canuto, and B. Carvalho, ``Team recommendation for the Pok\\'emon GO game using optimization approaches,'' in \\emph{Proc. 19th Brazilian Symp. Comput. Games Digit. Entertain. (SBGames)}, 2020, pp. 163--170, doi: 10.1109/SBGames51465.2020.00030.",
        matriz=["Recomendar un equipo de 3 Pokémon contra un rival conocido (jugador contra el Team Rocket, Pokémon GO).",
                "\\emph{Fitness} por enfrentamiento: CP por la mejor efectividad de tipo, propia menos la del rival.",
                "ILS, algoritmo genético y memético (genético + ILS); pruebas de Friedman y Nemenyi.",
                "651 especies; 1.000 equipos rivales aleatorios.",
                "El memético da la mejor calidad (50.366 frente a 43.113 del genético y 31.224 de ILS) pero es el más lento (13,41 s frente a unos 1,5 s). ILS si importa el tiempo; memético si importa la calidad."]),
    "crane2021": dict(
        ieee="D. Crane, Z. Holmes, T. T. Kosiara, M. J. Nickels, and M. Spradling, ``Team counter-selection games,'' in \\emph{Proc. IEEE Conf. Games (CoG)}, 2021, pp. 1--8, doi: 10.1109/CoG52621.2021.9619157.",
        matriz=["Seleccionar un equipo robusto frente a un meta observado sin quedar vulnerable a contras.",
                "Enfrentamientos equipo contra equipo con tamaño limitado y un conjunto abierto de candidatos; el meta son los de alta tasa de victoria.",
                "Algoritmos para armar equipos a partir del meta observado y de resultados de enfrentamientos por pares.",
                "Matrices de enfrentamientos de PvPoke y uso de GO Battle Log (Pokémon GO, ligas Great, Kanto Cup y Premier Cup).",
                "Con equipos de 2 la fuerza bruta cubre más del meta y el generador ponderado aleatorio gana más; con equipos de 3 ambos rinden parecido. Resultados limitados a grupos pequeños."]),
    "saravanan2024": dict(
        ieee="A. Saravanan and M. Guzdial, ``A framework for predicting the impact of game balance changes through meta discovery,'' \\emph{IEEE Trans. Games}, vol. 16, no. 4, pp. 821--830, 2024, doi: 10.1109/TG.2024.3457822.",
        matriz=["Predecir el efecto de un cambio de balance en el metajuego antes de lanzarlo.",
                "Marco de descubrimiento del meta: agente de batalla, constructor de equipos (tasas de elección y estadísticas base) y simulador.",
                "Aprendizaje por refuerzo.", "Pokémon Showdown.",
                "El marco predice con alta precisión el resultado de los cambios de balance."]),
    "wang2020": dict(
        ieee="L. Wang, Y.-F. Zeng, B. Chen, Y.-H. Pan, and L.-C. Cao, ``Team recommendation using order-based fuzzy integral and NSGA-II in StarCraft,'' \\emph{IEEE Access}, vol. 8, pp. 59559--59570, 2020, doi: 10.1109/ACCESS.2020.2982647.",
        matriz=["Recomendar composiciones fuertes contra un enemigo sin usar más unidades de las necesarias (StarCraft).",
                "Multiobjetivo; una integral difusa normalizada por tamaño mide la fuerza del equipo.",
                "Algoritmo genético para aprender la medida difusa y NSGA-II para recomendar.",
                "Repeticiones de partidas; pruebas en SparCraft.",
                "Alta precisión; los equipos recomendados suelen no ser más grandes que el del enemigo."]),
    "zeng2019": dict(
        ieee="Y.-F. Zeng, G. Shen, B. Chen, and J. Tang, ``Team composition in PES2018 using submodular function optimization,'' \\emph{IEEE Access}, vol. 7, pp. 76194--76202, 2019, doi: 10.1109/ACCESS.2019.2919447.",
        matriz=["Elegir jugadores que juntos cubran bien las habilidades necesarias (PES2018).",
                "Función de cobertura de habilidades, demostrada submodular.",
                "Algoritmo voraz refinado.", "Videojuego PES2018.",
                "El voraz refinado arma buenos equipos."]),
    "garcia2018": dict(
        ieee="P. Garc\\'ia-S\\'anchez, A. Tonda, A. M. Mora, G. Squillero, and J. J. Merelo, ``Automated playtesting in collectible card games using evolutionary algorithms: A case study in HearthStone,'' \\emph{Knowl.-Based Syst.}, vol. 153, pp. 133--146, 2018, doi: 10.1016/j.knosys.2018.04.030.",
        matriz=["Automatizar el \\emph{playtesting} y la construcción de mazos competitivos (HearthStone).",
                "Mazos evaluados jugando contra mazos humanos.",
                "Algoritmo evolutivo con una mutación heurística inspirada en cómo los jugadores modifican sus mazos.",
                "Los 9 héroes; mazos humanos; revisión de un experto.",
                "Los mazos evolucionados superan a los humanos y el operador heurístico mejora las soluciones."]),
    "chen2018": dict(
        ieee="Z. Chen, T.-H. D. Nguyen, Y. Xu, C. Amato, S. Cooper, Y. Sun, and M. Seif El-Nasr, ``The art of drafting: A team-oriented hero recommendation system for multiplayer online battle arena games,'' in \\emph{Proc. 12th ACM Conf. Recommender Syst. (RecSys)}, 2018, pp. 200--208, doi: 10.1145/3240323.3240345.",
        matriz=["Recomendar qué héroe elegir en el draft de un MOBA para maximizar la probabilidad de victoria del equipo.",
                "Draft entre dos equipos como juego combinatorio; recompensa dada por un predictor de victoria (red neuronal).",
                "Búsqueda de árbol Monte Carlo (UCT) frente a reglas de asociación, mayor tasa de victoria y elección aleatoria.",
                "3.056.596 partidas de DOTA 2 (Ranked All Pick, 2016), 111 héroes.",
                "Los equipos armados con MCTS tienen mayor tasa de victoria predicha que las líneas base; el mejor parámetro de exploración depende del número de iteraciones."]),
    "lee2022": dict(
        ieee="H. Lee, D. Hwang, H. Kim, B. Lee, and J. Choo, ``DraftRec: Personalized draft recommendation for winning in multi-player online battle arena games,'' in \\emph{Proc. ACM Web Conf. (WWW)}, 2022, pp. 3428--3439, doi: 10.1145/3485447.3512278.",
        matriz=["Recomendar personajes en el draft de un MOBA teniendo en cuenta las preferencias de cada jugador y la composición del equipo.",
                "Modelo jerárquico: red del jugador (preferencias) y red de la partida (relaciones entre jugadores y personajes).",
                "Aprendizaje profundo secuencial; recomendación combinada con la predicción del resultado.",
                "Unas 280.000 partidas de League of Legends y 50.000 de DOTA 2.",
                "Mejor desempeño que las líneas base en recomendación y en predicción del resultado; una encuesta a usuarios valora bien las recomendaciones."]),
    "hanke2017": dict(
        ieee="L. Hanke and L. Chaimowicz, ``A recommender system for hero line-ups in MOBA games,'' in \\emph{Proc. AAAI Conf. Artif. Intell. Interact. Digit. Entertain. (AIIDE)}, vol. 13, no. 1, 2017, pp. 43--49, doi: 10.1609/aiide.v13i1.12938.",
        matriz=["Sugerir héroes para completar la alineación de un equipo de DOTA 2 frente a un rival.",
                "Reglas de asociación entre héroes de equipos ganadores (aliados) y entre héroes rivales (contras).",
                "Algoritmo Apriori (soporte mínimo 0,01\\,\\%); una red neuronal (perceptrón multicapa) evalúa si la alineación gana.",
                "Partidas de DOTA 2 de alto nivel del parche 7.06d (unas 54.000 de entrenamiento y 23.000 de prueba).",
                "La red predice el ganador con 88,6\\,\\% de exactitud; la mejor combinación de métricas gana 76,4\\,\\% de los drafts simulados. La tasa de victoria es mejor criterio de aliados que el soporte."]),
    "pendurkar2023": dict(
        ieee="S. Pendurkar, C. Chow, L. Jie, and G. Sharon, ``Bilevel entropy based mechanism design for balancing meta in video games,'' in \\emph{Proc. 22nd Int. Conf. Autonomous Agents and Multiagent Systems (AAMAS)}, 2023, pp. 2134--2142, doi: 10.5555/3545946.3598887.",
        matriz=["Ajustar parámetros de un juego para que el meta sea diverso y ninguna estrategia domine.",
                "Problema binivel: maximizar la entropía de la estrategia mixta del equilibrio de Nash.",
                "CMA-ES en el nivel externo; RL Monte Carlo para el equilibrio en el interno.",
                "Piedra-papel-tijera extendido, Workshop Warfare y Pokémon VGC (207 parámetros).",
                "Resultados comparables a métodos previos y mejor escalabilidad; limitado a juegos simétricos de suma cero de dos jugadores y con alto costo de muestreo."]),
    "hernandez2020": dict(
        ieee="D. Hernandez, C. T. T. Gbadamosi, J. Goodman, and J. A. Walker, ``Metagame autobalancing for competitive multiplayer games,'' in \\emph{Proc. IEEE Conf. Games (CoG)}, 2020, pp. 275--282, doi: 10.1109/CoG47356.2020.9231762.",
        matriz=["El balance se hace a mano, por prueba y error, y no escala.",
                "Grafo del meta deseado: cuánto debería rendir cada estrategia frente a otra.",
                "Optimización basada en simulación que minimiza la distancia a ese grafo.",
                "Variantes de piedra-papel-tijera y un juego de pelea asimétrico.",
                "Permite metas de balance más ricas que exigir igual probabilidad de ganar."]),
    "bonomo2013": dict(
        ieee="F. Bonomo, G. Dur\\'an, and J. Marenco, ``Programaci\\'on matem\\'atica para asesorar a un entrenador de f\\'utbol: un juego de fantas\\'ia como caso de estudio,'' \\emph{Rev. Ing. Sist.}, vol. 27, 2013. [Online]. Available: https://core.ac.uk/download/52476423.pdf",
        matriz=["Armar y ajustar un equipo de fútbol de fantasía (El Gran DT, Argentina) para maximizar puntos.",
                "Programación lineal entera: presupuesto, 11 titulares, límites por posición, máximo 3 jugadores por club y 4 cambios.",
                "Modelos descriptivos (equipo fijo y equipo perfecto por fecha) y uno prescriptivo con un índice de rendimiento pronosticado.",
                "Puntajes de jugadores del Gran DT.",
                "El equipo fijo casi empata con el ganador real; el perfecto lo supera entre 50 % y 70 %; el prescriptivo quedó en el puesto 530 de 343.017 (0,2 % superior)."]),
    "becker2016": dict(
        ieee="A. Becker and X. A. Sun, ``An analytical approach for fantasy football draft and lineup management,'' \\emph{J. Quant. Anal. Sports}, vol. 12, no. 1, pp. 17--30, 2016, doi: 10.1515/jqas-2013-0009.",
        matriz=["Decidir a quién reclutar y a quién alinear cada semana para maximizar puntos en fantasy football.",
                "Optimización entera mixta para el draft y las alineaciones semanales de una temporada.",
                "Predicción del rendimiento de los jugadores con datos históricos, que alimenta el modelo entero.",
                "Datos históricos de la NFL; pruebas con las temporadas 2004--2006.",
                "Las pruebas numéricas son prometedoras."]),
    "pantuso2017": dict(
        ieee="G. Pantuso, ``The football team composition problem: A stochastic programming approach,'' \\emph{J. Quant. Anal. Sports}, vol. 13, no. 3, pp. 113--129, 2017, doi: 10.1515/jqas-2017-0030.",
        matriz=["Decidir qué jugadores compra, vende y mantiene un club bajo incertidumbre.",
                "Programación estocástica: maximizar el valor esperado del equipo con mezcla de habilidades, reglas y presupuesto.",
                "Programación estocástica multietapa con árbol de escenarios para el valor futuro de los jugadores.",
                "Caso de estudio con datos de la Premier League inglesa.",
                "El crecimiento del valor del equipo se apoya en invertir en jóvenes promesas."]),
    "church1974": dict(
        ieee="R. Church and C. ReVelle, ``The maximal covering location problem,'' \\emph{Pap. Reg. Sci. Assoc.}, vol. 32, no. 1, pp. 101--118, 1974, doi: 10.1007/BF01942293.",
        matriz=["Ubicar un número fijo de instalaciones de servicio para cubrir la mayor población posible dentro de una distancia de servicio.",
                "Cubrimiento máximo: elegir $p$ instalaciones para cubrir la mayor demanda ponderada posible.",
                "Programación lineal (con ramificación cuando la solución es fraccionaria) y heurísticas de adición voraz y de intercambio.",
                "Red de 55 nodos usada como ejemplo en la literatura de localización.",
                "Pocas instalaciones cubren buena parte de la demanda y cada instalación adicional aporta menos; el modelo permite ver el compromiso entre cobertura y número de instalaciones."]),
    "murray2016": dict(
        ieee="A. T. Murray, ``Maximal coverage location problem: Impacts, significance, and evolution,'' \\emph{Int. Reg. Sci. Rev.}, vol. 39, no. 1, pp. 5--27, 2016, doi: 10.1177/0160017615600222.",
        matriz=["Revisar el impacto y la evolución del problema de cubrimiento máximo desde 1974.",
                "Cubrimiento máximo y sus extensiones (cobertura de respaldo, capacidades, espacio continuo).",
                "Revisión de métodos de solución: programación entera, relajaciones, heurísticas e implementaciones en SIG.",
                "No aplica (revisión).",
                "El modelo sigue vigente, se extendió en muchas direcciones y está incorporado en SIG comerciales como ArcGIS y TransCAD."]),
    "pisinger2007": dict(
        ieee="D. Pisinger, ``The quadratic knapsack problem---a survey,'' \\emph{Discrete Appl. Math.}, vol. 155, no. 5, pp. 623--648, 2007, doi: 10.1016/j.dam.2006.08.007.",
        matriz=["Organizar el conocimiento sobre la mochila cuadrática.",
                "Mochila cuadrática: objetivo cuadrático con una restricción de capacidad.",
                "Revisión: cotas por linealización, relajación lagrangiana y semidefinida, heurísticas, reducción, ramificación y acotamiento, aproximación y desigualdades válidas.",
                "No aplica (revisión); resume resultados sobre instancias de prueba aleatorias de la literatura.", "Sintetiza los métodos de cota y solución disponibles hasta comienzos de los 2000."]),
    "galli2025": dict(
        ieee="L. Galli, S. Martello, and P. Toth, ``The quadratic knapsack problem,'' \\emph{Eur. J. Oper. Res.}, vol. 326, no. 1, pp. 1--12, 2025, doi: 10.1016/j.ejor.2024.12.032.",
        matriz=["Actualizar el estado del arte de la mochila cuadrática.",
                "Mochila cuadrática; linealizaciones y reformulaciones.",
                "Revisión de cotas, métodos exactos, heurísticas y metaheurísticas, con comparación computacional.",
                "Instancias de prueba de la literatura.",
                "El problema es NP-difícil; comparan computacionalmente los enfoques existentes."]),
    "glover1974": dict(
        ieee="F. Glover and E. Woolsey, ``Converting the 0-1 polynomial programming problem to a 0-1 linear program,'' \\emph{Oper. Res.}, vol. 22, no. 1, pp. 180--182, 1974, doi: 10.1287/opre.22.1.180.",
        matriz=["Resolver programas con productos de variables binarias ($x_i x_k$) con programación lineal entera.",
                "Programa polinomial 0-1.",
                "Reglas para reemplazar cada producto por una variable continua con restricciones lineales.",
                "No aplica (trabajo teórico).",
                "Los productos pueden sustituirse por variables continuas, no enteras, con restricciones lineales, lo que mantiene el problema más pequeño."]),
    "kirkpatrick1983": dict(
        ieee="S. Kirkpatrick, C. D. Gelatt, Jr., and M. P. Vecchi, ``Optimization by simulated annealing,'' \\emph{Science}, vol. 220, no. 4598, pp. 671--680, 1983, doi: 10.1126/science.220.4598.671.",
        matriz=["Encontrar buenas soluciones en problemas combinatorios grandes sin quedarse en óptimos locales.",
                "Analogía con el enfriamiento de sólidos (mecánica estadística).",
                "Recocido simulado.", "Problema del viajante y diseño de circuitos.",
                "El método da buenas soluciones en el viajante y en el diseño de chips."]),
    "huangfu2018": dict(
        ieee="Q. Huangfu and J. A. J. Hall, ``Parallelizing the dual revised simplex method,'' \\emph{Math. Program. Comput.}, vol. 10, no. 1, pp. 119--142, 2018, doi: 10.1007/s12532-017-0130-5.",
        matriz=["Acelerar el método símplex en computadores con varios núcleos.",
                "Programación lineal grande y dispersa.",
                "Símplex dual revisado en paralelo: PAMI (entre iteraciones) y SIP (dentro de una iteración). Es la base del solver HiGHS.",
                "Problemas de programación lineal grandes y dispersos de conjuntos de prueba públicos.", "PAMI supera al principal solver símplex de código abierto y SIP lo complementa; las técnicas pasaron a FICO Xpress."]),
    "derrac2011": dict(
        ieee="J. Derrac, S. Garc\\'ia, D. Molina, and F. Herrera, ``A practical tutorial on the use of nonparametric statistical tests as a methodology for comparing evolutionary and swarm intelligence algorithms,'' \\emph{Swarm Evol. Comput.}, vol. 1, no. 1, pp. 3--18, 2011, doi: 10.1016/j.swevo.2011.02.002.",
        matriz=["Comparar algoritmos estocásticos de forma confiable.",
                "No aplica (tutorial metodológico).",
                "Pruebas estadísticas no paramétricas, por pares y múltiples.", "Resultados de algoritmos evolutivos y de enjambre sobre funciones de prueba (CEC 2005) como ejemplo.",
                "Recomendaciones para elegir y aplicar bien estas pruebas al contrastar resultados experimentales."]),
    "bertsimas2004": dict(
        ieee="D. Bertsimas and M. Sim, ``The price of robustness,'' \\emph{Oper. Res.}, vol. 52, no. 1, pp. 35--53, 2004, doi: 10.1287/opre.1030.0065.",
        matriz=["Los enfoques robustos clásicos son demasiado conservadores (el precio de la robustez).",
                "Optimización lineal robusta con datos inciertos y un nivel de conservadurismo ajustable; se extiende a optimización discreta.",
                "Contraparte robusta lineal: el problema robusto se reformula como un programa lineal (o entero) del mismo tipo.",
                "Ejemplos numéricos: un portafolio y un problema de mochila con datos inciertos.",
                "El conservadurismo se ajusta de forma flexible, con mejor equilibrio entre protección ante la incertidumbre y calidad de la solución."]),
    "lee2017": dict(
        ieee="S. Lee and J. Togelius, ``Showdown AI competition,'' in \\emph{Proc. IEEE Conf. Comput. Intell. Games (CIG)}, 2017, pp. 191--198, doi: 10.1109/CIG.2017.8080435.",
        matriz=["Ofrecer un banco de pruebas para agentes en juegos por turnos con información incompleta.",
                "Competencia de IA sobre un clon de Pokémon con observabilidad parcial.", "Agentes de ejemplo basados en reglas y en búsqueda, enfrentados en el simulador.", "Batallas simuladas en el clon de Pokémon de la competencia.",
                "El juego plantea un reto distinto a los existentes y la competencia sirve para comparar agentes."]),
    "showdown": dict(
        ieee="Pok\\'emon Showdown, ``Pok\\'emon Showdown source repository (mod \\emph{champions}), commit c7fa6f1,'' GitHub, Nov. 25, 2026. [Online]. Available: https://github.com/smogon/pokemon-showdown",
        matriz=None),
    "smogon": dict(
        ieee="Smogon University, ``Usage statistics, format gen9championsvgc2026regmc, rating cutoff 1630, September and October 2026.'' [Online]. Available: https://www.smogon.com/stats/",
        matriz=None),
}
