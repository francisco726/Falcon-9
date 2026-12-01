"""Ponto de entrada do projeto. Correr sempre a partir da raiz.

    python main.py                    # abre a interface gráfica (GUI)
    python main.py --cli              # análise em linha de comandos + gráficos
    python main.py --cli --no-show    # idem, só grava os PNG em results/
"""

import argparse

parser = argparse.ArgumentParser(description="Simulação da subida do 1.º andar do Falcon 9")
parser.add_argument("--cli", action="store_true", help="correr a análise em linha de comandos em vez da GUI")
parser.add_argument("--no-show", action="store_true", help="(com --cli) não abrir as janelas dos gráficos")
args = parser.parse_args()


if args.cli:
    import matplotlib

    if args.no_show:
        matplotlib.use("Agg")

    import cli

    cli.main(show=not args.no_show)
else:
    from gui.main_window import main

    main()
