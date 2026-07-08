"""Permet `python -m ablator …` (équivalent du console-script `ablator`).

Utile sur la bécane sans install éditable : `python3.12 -m ablator parse-obliteratus …`.
Les sous-commandes de parsing/scoring sont pur stdlib (torch importé paresseusement).
"""
from ablator.cli import main

if __name__ == "__main__":
    main()
