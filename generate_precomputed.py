"""Erzeugt und prüft die gefrorenen Messdateien der Demo (`pfd_tab_*.json`). Die App liest nur diese Dateien.

    python generate_precomputed.py regeln-teil <A|B> <k> <start> <stop>   # Teil des Regelrasters rechnen -> _teile/ (je Menge und k in Stücken, parallel möglich)
    python generate_precomputed.py regeln                                 # die Teile zu pfd_tab_regeln.json zusammensetzen
    python generate_precomputed.py spueler                                # Spüler-Raster (Fassung, Spülzeit) -> pfd_tab_spueler.json
    python generate_precomputed.py zeitlagen                              # acht Zeitlagen -> pfd_tab_zeitlagen.json
    python generate_precomputed.py sim                                    # Simulationsprobe gegen die Kette (braucht das Regelraster) -> pfd_tab_sim.json
    python generate_precomputed.py --check <ziel> [--stichprobe n]        # nachrechnen und mit der Datei vergleichen (kein Schreiben); regeln, spueler, zeitlagen, sim
                                                                          # --stichprobe n: nur n Instanzen je Menge und k (regeln) bzw. n Zeilen (sim); spueler und zeitlagen rechnen immer vollständig

Einstellung: OMP_NUM_THREADS=1, ein Rechenkern je Aufruf. Rund 11 Minuten je Menge für k = 8 (120 Instanzen), rund 2 Minuten für k = 1."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pfd_constants as C  # noqa: E402
import pfd_frozen as F  # noqa: E402

TEILE = Path(__file__).resolve().parent / "_teile"
TOLERANZ = 1e-9


def vergleich(a, b, pfad="", tol=TOLERANZ, bad=None):
    """Rekursiver Vergleich zweier JSON-Bäume; Zahlen mit relativer Toleranz."""
    bad = [] if bad is None else bad
    if isinstance(a, dict):
        for k in a:
            if k not in b:
                bad.append(f"{pfad}/{k} fehlt")
            else:
                vergleich(a[k], b[k], f"{pfad}/{k}", tol, bad)
    elif isinstance(a, list):
        if len(a) != len(b):
            bad.append(f"{pfad}: Länge {len(a)} gegen {len(b)}")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                vergleich(x, y, f"{pfad}[{i}]", tol, bad)
    elif isinstance(a, bool) or isinstance(a, str) or a is None:
        if a != b:
            bad.append(f"{pfad}: {a!r} gegen {b!r}")
    elif abs(a - b) > tol * max(1.0, abs(a), abs(b)):
        bad.append(f"{pfad}: {a} gegen {b}")
    return bad


def regeln_zusammensetzen() -> dict:
    aus = {"seed": C.SEED_MENGE, "n_instanzen": C.N_INSTANZEN, "ziel": 0.02}
    for menge in "AB":
        aus[menge] = {}
        for k in (1, 8):
            zeilen = []
            for datei in sorted(TEILE.glob(f"regeln_{menge}_k{k}_*.json")):
                zeilen += json.loads(datei.read_text(encoding="utf-8"))
            zeilen.sort(key=lambda z: z["idx"])
            if [z["idx"] for z in zeilen] != list(range(C.N_INSTANZEN)):
                raise SystemExit(f"Menge {menge}, k = {k}: Teile unvollständig ({len(zeilen)} von {C.N_INSTANZEN} Instanzen)")
            aus[menge][str(k)] = zeilen
    return aus


def sim_rechnen(zeilen_b8: list) -> dict:
    return {"abende": C.SIM_ABENDE, "fenster": C.SIM_FENSTER, "seed": C.SEED_SIM, "zeilen": [F.sim_zeile(z) for z in zeilen_b8]}


def main(argv):
    check = "--check" in argv
    stich = None
    if "--stichprobe" in argv:
        stich = int(argv[argv.index("--stichprobe") + 1])
    args = [a for i, a in enumerate(argv) if not a.startswith("--") and not (i > 0 and argv[i - 1] == "--stichprobe")]
    if not args:
        print(__doc__)
        return 2
    t0 = time.time()
    ziel = args[0]
    if ziel == "regeln-teil":
        menge, k, start, stop = args[1], int(args[2]), int(args[3]), int(args[4])
        zeilen = F.regeln_teil(menge, k, start, stop)
        TEILE.mkdir(exist_ok=True)
        (TEILE / f"regeln_{menge}_k{k}_{start}.json").write_text(json.dumps(zeilen, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"regeln-teil {menge} k={k} {start}..{stop}: {len(zeilen)} Instanzen, {time.time() - t0:.0f} s")
        return 0
    if ziel == "regeln":
        if check:
            alt = F.laden_regeln()
            bad = []
            for menge in "AB":
                for k in (1, 8):
                    n = stich or C.N_INSTANZEN
                    neu = F.regeln_teil(menge, k, 0, n)
                    vergleich(neu, alt[menge][str(k)][:n], f"{menge}/k{k}", bad=bad)
            print(f"regeln: {len(bad)} Abweichungen ({time.time() - t0:.0f} s)", *bad[:10], sep="\n  ")
            return 1 if bad else 0
        F.schreiben(F.DATEI_REGELN, regeln_zusammensetzen())
        print(f"regeln geschrieben ({time.time() - t0:.0f} s)")
        return 0
    if ziel in ("spueler", "zeitlagen", "sim"):
        rechnen = {"spueler": F.spueler_rechnen, "zeitlagen": F.zeitlagen_rechnen,
                   "sim": lambda: sim_rechnen(F.laden_regeln()["B"]["8"])}[ziel]
        datei = {"spueler": F.DATEI_SPUELER, "zeitlagen": F.DATEI_ZEITLAGEN, "sim": F.DATEI_SIM}[ziel]
        if check:
            alt = F.laden_regeln()["B"]["8"] if ziel == "sim" else None
            if ziel == "sim" and stich:
                neu = sim_rechnen(alt[:stich])
                gespeichert = F._laden(datei)
                gespeichert["zeilen"] = gespeichert["zeilen"][:stich]
            else:
                neu = rechnen()
                gespeichert = F._laden(datei)
            bad = vergleich(neu, gespeichert)
            print(f"{ziel}: {len(bad)} Abweichungen ({time.time() - t0:.0f} s)", *bad[:10], sep="\n  ")
            return 1 if bad else 0
        F.schreiben(datei, rechnen())
        print(f"{ziel} geschrieben ({time.time() - t0:.0f} s)")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
