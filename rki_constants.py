"""Konstanten: Regler-Grenzen, feste Annahmen, Farben, Presets, Messraster (DEMO-PLAYBOOK §1c: Komplexität am Regler-Maximum als Kommentar).

Zähleinheiten (nie vermischen): Knoten der Verzweigung = gelöste Folger-DP; DP der Aufzählung = genau C(n, k); Runden der Zeilenerzeugung =
Master-MILP-Aufrufe = Folger-DP = Zeilen; Sperrmengen; Sekunden nur als Verteilung."""

FAMILIES = ("unkorreliert", "schwach korreliert", "stark korreliert", "Teilsumme")
FAMILY_SHORT = {"unkorreliert": "unk", "schwach korreliert": "schw", "stark korreliert": "stark", "Teilsumme": "TS"}
QUELLE_ZUFALL, QUELLE_HAND, QUELLE_GLEICH = "zufall", "hand", "gleich"   # Kurzcodes (Permalink); die Beschriftung steht in QUELLE_LABELS
QUELLEN = (QUELLE_ZUFALL, QUELLE_HAND, QUELLE_GLEICH)
QUELLE_LABELS = {QUELLE_ZUFALL: "Zufallsinstanz (Familie, n, Zufalls-Seed)", QUELLE_HAND: "Handbeispiel (sechs Aufträge)", QUELLE_GLEICH: "Vier gleiche Aufträge"}
TIE_ZUFALL, TIE_INDEX = "zufall", "index"
TIE_MODES = (TIE_ZUFALL, TIE_INDEX)
TIE_LABELS = {TIE_ZUFALL: "Zufallsordnung (aus dem Zufalls-Seed)", TIE_INDEX: "nach Index (A, B, C ...)"}

# Handbeispiel: Aufträge A bis F, Ladevolumen / Erlös (von Hand nachrechenbar, tests/test_algorithm.py)
HAND_W = (2, 5, 3, 6, 1, 4)
HAND_P = (5, 8, 6, 4, 4, 3)
HAND_CAP = 9
HAND_K = 2

# Regler der Seitenleiste. Ein Lauf der Verzweigung hat höchstens LIVE_BUDGET Knoten (je Knoten ein DP mit O(n · cap)); darüber steht "nicht gelöst".
N_MIN, N_MAX, DEFAULT_N = 4, 20, 12        # Aufzählung C(20, 5) = 15 504 DP; Verzweigung lokal meist unter 5 000 Knoten
K_MIN, K_MAX, DEFAULT_K = 1, 5, 3          # k >= n heißt: alle Aufträge fallen weg (Wert 0), das ist ein Randfall und kein Fehler
SEED_MAX, DEFAULT_SEED = 999999, 35
DEFAULT_FAMILY = "unkorreliert"
LIVE_BUDGET = 20000                        # Knoten je Verzweigungslauf in der App (lokal etwa 1 bis 2 s, Cloud nicht gemessen)
ENUM_LIMIT = 6000                          # so viele DP darf die Aufzählung in der Hauptansicht höchstens machen (C(n, k) darüber: nur Verzweigung)

# Experimente (live): Zahl der Instanzen und Reglergrenzen. Frozen: die Tabellen aus rki_frozen.json.
LIVE_INSTANCES = 20                        # Experiment 1: Instanzen je Lauf, Zufalls-Seeds LIVE_SEED_BASE + 0 ... 19
LIVE_SEED_BASE = 500000
E1_N_MAX = 16                              # n bis 16 live (Median Knoten: unk 43, schw 128, stark etwa 700 bei k = n/4); darüber eingefroren
E2_ROWS_N_MAX = 12                         # Zeilenerzeugung live nur bis n = 12 (n = 16 schwach korreliert: Median einige Sekunden)
E2_N_MAX = 16
E4_N_MAX = 16                              # MILP der Relaxation + Aufzählung der Dantzig-Werte (C(16, 4) = 1 820 Mengen)
ROWS_MAX_ROUNDS = 400                      # Rundengrenze der Zeilenerzeugung in der App
ROWS_MAX_SECONDS = 12.0                    # Wanduhr-Netz der App (kein Messwert, nur Schutz); Ergebnisse hängen nie an ihm, wenn es nicht greift
MILP_TIME_LIMIT = 20.0                     # Sekunden je HiGHS-Aufruf in der App

# Messraster (eingefroren in rki_frozen.json; Erzeuger tools/rki_make_tables.py, Prüfung --check). Zufalls-Seeds: Basis + Instanznummer.
SEED_BASE = {"tail": 100000, "greedy": 200000, "methods": 300000, "dual": 400000}
TAIL_BUDGET = 300000
TAIL_CELLS = (   # (Familie, n, Instanzen); k = round(n / 4)
    ("unkorreliert", 24, 100), ("unkorreliert", 28, 100), ("unkorreliert", 32, 100), ("unkorreliert", 36, 100), ("unkorreliert", 40, 100),
    ("schwach korreliert", 24, 100), ("schwach korreliert", 28, 100), ("schwach korreliert", 32, 100),
    ("schwach korreliert", 36, 40), ("schwach korreliert", 40, 30),
    ("stark korreliert", 16, 50), ("stark korreliert", 20, 50), ("stark korreliert", 24, 50),
    ("Teilsumme", 16, 50), ("Teilsumme", 20, 50), ("Teilsumme", 24, 50),
)
GREEDY_SIZES = ((12, 3), (16, 4), (20, 3), (20, 5), (24, 6))   # (n, k)
GREEDY_INSTANCES = 100
GREEDY_BUDGET = 300000
METHODS_CELLS = (   # (Familie, n, Instanzen); k = round(n / 4)
    ("unkorreliert", 12, 20), ("schwach korreliert", 12, 20), ("unkorreliert", 16, 20), ("schwach korreliert", 16, 20),
    ("unkorreliert", 20, 6), ("schwach korreliert", 20, 6),
)
METHODS_MAX_ROUNDS = 3000
DUAL_SIZES = {"unkorreliert": (12, 16, 20, 24, 28), "schwach korreliert": (12, 16, 20, 24, 28),   # k = round(n / 4); n = 28 stark korreliert und Teilsumme
               "stark korreliert": (12, 16, 20, 24), "Teilsumme": (12, 16, 20, 24)}         # braucht für OPT zu viele Knoten (nicht gemessen)
DUAL_INSTANCES = 50
DUAL_ENUM_N_MAX = 16                 # Aufzählung der Dantzig-Werte nur bis hier (C(16, 4) = 1 820)

COLOR_PACKED = "#2F6B65"
COLOR_BLOCKED = "#c0392b"
COLOR_OTHER = "rgba(150,150,150,0.55)"
COLOR_LINE = "#4c78a8"
COLOR_RULES = {"g1": "#9c755f", "g2": "#b6992d", "g3": "#4c78a8", "g4": "#bab0ac"}

PRESETS = {
    "Unkorreliert": {"quelle": QUELLE_ZUFALL, "family": "unkorreliert", "n": DEFAULT_N, "k": DEFAULT_K, "seed": DEFAULT_SEED, "ties": TIE_ZUFALL},
    "Handbeispiel (sechs Aufträge)": {"quelle": QUELLE_HAND, "family": DEFAULT_FAMILY, "n": 6, "k": HAND_K, "seed": DEFAULT_SEED, "ties": TIE_ZUFALL},
    "Stark korreliert (größter Erlös trifft ins Leere)": {"quelle": QUELLE_ZUFALL, "family": "stark korreliert", "n": 16, "k": 4, "seed": 1, "ties": TIE_ZUFALL},
    "Teilsumme, n = 12 (Angriff wirkt)": {"quelle": QUELLE_ZUFALL, "family": "Teilsumme", "n": 12, "k": 3, "seed": 7, "ties": TIE_ZUFALL},
    "Teilsumme, n = 20 (Angriff wirkungslos)": {"quelle": QUELLE_ZUFALL, "family": "Teilsumme", "n": 20, "k": 5, "seed": 11, "ties": TIE_ZUFALL},
    "Vier gleiche Aufträge (Gleichstand)": {"quelle": QUELLE_GLEICH, "family": DEFAULT_FAMILY, "n": 4, "k": 3, "seed": DEFAULT_SEED, "ties": TIE_ZUFALL},
}
PRESET_HELP = {
    "Handbeispiel (sechs Aufträge)": "Sechs erfundene Aufträge A bis F, Lkw fasst 9, höchstens 2 Aufträge fallen weg. Zum Nachrechnen von Hand: bester Angriff {A, C} mit Wert 12.",
    "Unkorreliert": "Zufallsinstanz mit unkorreliertem Erlös: 12 Aufträge, höchstens 3 fallen weg.",
    "Stark korreliert (größter Erlös trifft ins Leere)": "Erlös = Ladevolumen + 10: die größten Erlöse liegen nicht in der besten Ladung, die Regel „größter Erlös“ trifft daneben.",
    "Teilsumme, n = 12 (Angriff wirkt)": "Erlös = Ladevolumen, 12 Aufträge: Der Lkw füllt sich nach einer Sperrung meist wieder auf; hier wirkt der Angriff trotzdem (Wert 82 auf 80), und keine der Regeln g1 bis g3 findet ihn.",
    "Teilsumme, n = 20 (Angriff wirkungslos)": "Erlös = Ladevolumen, 20 Aufträge, 5 Sperrungen: der Lkw füllt die Ladung wieder auf, der beste Angriff ändert den Wert nicht.",
    "Vier gleiche Aufträge (Gleichstand)": "Vier gleiche Aufträge, Lkw fasst 2, 3 fallen weg: der Wert ist eindeutig (3), die optimale Sperrmenge nicht (vier gleich gute).",
}
