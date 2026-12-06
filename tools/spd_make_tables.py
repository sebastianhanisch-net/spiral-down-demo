"""Eingefrorene Tabellen `spd_tabellen.json` erzeugen oder prüfen.

    python tools/spd_make_tables.py                 alle Teile neu rechnen und schreiben
    python tools/spd_make_tables.py --nur TEIL ...  nur diese Teile neu rechnen und in die Datei einsetzen
    python tools/spd_make_tables.py --check         alle Teile neu rechnen und mit der Datei vergleichen (Toleranz 0,05; schreibt nichts)
    python tools/spd_make_tables.py --check --nur TEIL ...
"""

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import spd_tables as T  # noqa: E402

TOLERANZ = 0.05


def abweichungen(neu, alt, pfad="") -> list:
    if isinstance(neu, dict):
        if not isinstance(alt, dict) or set(neu) != set(alt):
            return [f"{pfad}: andere Schlüssel"]
        return [a for k in neu for a in abweichungen(neu[k], alt[k], f"{pfad}/{k}")]
    if isinstance(neu, list):
        if not isinstance(alt, list) or len(neu) != len(alt):
            return [f"{pfad}: andere Länge"]
        return [a for i, (x, y) in enumerate(zip(neu, alt)) for a in abweichungen(x, y, f"{pfad}/{i}")]
    if isinstance(neu, float) or isinstance(alt, float):
        return [] if abs(float(neu) - float(alt)) <= TOLERANZ else [f"{pfad}: {alt} -> {neu}"]
    return [] if neu == alt else [f"{pfad}: {alt} -> {neu}"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nur", nargs="+", choices=list(T.TEILE), help="nur diese Teile")
    ap.add_argument("--check", action="store_true", help="vergleichen statt schreiben")
    args = ap.parse_args()
    teile = args.nur or list(T.TEILE)
    daten = T.lade()
    fehler = []
    for teil in teile:
        t0 = time.time()
        neu = T.rechne(teil)
        if args.check:
            gefunden = abweichungen(neu, daten.get(teil), teil)
            fehler += gefunden
            print(f"{teil}: {len(gefunden)} Abweichungen ({time.time() - t0:.0f} s)", flush=True)
        else:
            daten[teil] = neu
            geordnet = {k: daten[k] for k in T.TEILE if k in daten}
            T.DATEI.write_text(json.dumps(geordnet, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
            print(f"{teil}: geschrieben ({time.time() - t0:.0f} s)", flush=True)
    if args.check:
        for f in fehler[:40]:
            print("  ", f)
        print(f"GESAMT: {len(teile)} Teile, {len(fehler)} Abweichungen")
        return 1 if fehler else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
