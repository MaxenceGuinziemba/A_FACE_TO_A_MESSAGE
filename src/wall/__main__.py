"""Le mur en une commande : python -m src.wall <étape>."""

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m src.wall", description="A Face to a Message : le mur.")
    steps = parser.add_subparsers(dest="step", required=True, metavar="étape")
    steps.add_parser("vendor", help="télécharger MediaPipe pour le mode hors ligne (une fois)")
    steps.add_parser("sculpt", help="sculpter le buste depuis data/models/mpfb.glb")
    choose = steps.add_parser("select", help="choisir les témoignages")
    choose.add_argument("--count", type=int, default=100)
    choose.add_argument("--add", type=int, default=0, metavar="N", help="ajouter N témoignages sans toucher aux relectures")
    choose.add_argument("--seed", type=int, default=7)
    choose.add_argument("--force", action="store_true", help="remplacer la sélection existante")
    voices = steps.add_parser("voices", help="générer voix et synchronisation (Internet requis)")
    voices.add_argument("--limit", type=int, help="ne traiter que les N premiers")
    run = steps.add_parser("serve", help="ouvrir le mur")
    run.add_argument("--port", type=int, default=8000)
    run.add_argument("--kiosk", action="store_true", help="plein écran, pour l'installation")
    run.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    if args.step == "vendor":
        from src.wall.vendor import fetch
        fetch()
    elif args.step == "sculpt":
        from src.wall.sculpt import build
        print(build())
    elif args.step == "select":
        from src.wall.select import select
        select(args.count, args.seed, args.force, args.add)
    elif args.step == "voices":
        from src.wall.build import build
        build(args.limit)
    else:
        from src.wall.serve import serve
        serve(args.port, args.kiosk, not args.no_browser)


if __name__ == "__main__":
    main()
