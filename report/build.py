"""Build the course PDFs from the repository root."""

import argparse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", choices=("proposal", "report", "all"))
    target = parser.parse_args().document
    if target in ("proposal", "all"):
        from .proposal import build
        build()
    if target in ("report", "all"):
        from .paper import build
        build()


if __name__ == "__main__":
    main()
