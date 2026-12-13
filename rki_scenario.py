"""Szenario: erfundene Frachtaufträge für einen Lkw (Rucksack) in vier Erlösfamilien, dazu zwei feste Lehrinstanzen.

Alle Daten sind erfunden. Ein Auftrag hat ein Ladevolumen w (ganz, 1 bis 30) und einen Erlös p. Der Lkw hat das Ladevolumen `cap` = ⌊0,4 · Σw⌋
(nur diese Einstellung ist gemessen). Zufall nur über SplitMix64 (`rki_rng`), nie über `hash()` oder `random`."""

from dataclasses import dataclass

import rki_constants as C
from rki_rng import SplitMix64


@dataclass(frozen=True)
class Instance:
    w: tuple[int, ...]    # Ladevolumen je Auftrag
    p: tuple[int, ...]    # Erlös je Auftrag
    cap: int              # Ladevolumen des Lkw
    family: str           # Name der Erlösfamilie oder der Lehrinstanz

    @property
    def n(self) -> int:
        return len(self.w)


def auftrag_name(i: int) -> str:
    """Auftrag 0 heißt A, 1 heißt B usw. (höchstens 26 Aufträge)."""
    return chr(ord("A") + i)


def capacity_of(w) -> int:
    """⌊0,4 · Σw⌋ in ganzer Rechnung (kein Gleitkomma-Rest)."""
    return (2 * sum(w)) // 5


def instance_state(seed: int, n: int, family: str) -> int:
    """Zustand des Generators für (Zufalls-Seed, n, Familie): verschiedene n und Familien teilen keine Folge."""
    return seed * 1_000_000 + n * 100 + C.FAMILIES.index(family)


def make_instance(n: int, family: str, seed: int) -> Instance:
    """Deterministisch aus (n, Familie, Zufalls-Seed). Ladevolumen U{1..30}; Erlös je Familie:
    unkorreliert U{1..30}; schwach korreliert w + U{-5..5} (mindestens 1); stark korreliert w + 10; Teilsumme w."""
    if family not in C.FAMILIES:
        raise ValueError(f"unbekannte Familie: {family}")
    rng = SplitMix64(instance_state(seed, n, family))
    w = [1 + rng.below(30) for _ in range(n)]
    if family == "unkorreliert":
        p = [1 + rng.below(30) for _ in range(n)]
    elif family == "schwach korreliert":
        p = [max(1, wi + rng.below(11) - 5) for wi in w]
    elif family == "stark korreliert":
        p = [wi + 10 for wi in w]
    else:
        p = list(w)
    return Instance(tuple(w), tuple(p), capacity_of(w), family)


def hand_instance() -> Instance:
    """Handbeispiel: sechs Aufträge A bis F, Ladevolumen des Lkw 9 (von Hand nachrechenbar)."""
    return Instance(C.HAND_W, C.HAND_P, C.HAND_CAP, C.QUELLE_LABELS[C.QUELLE_HAND])


def equal_instance() -> Instance:
    """Vier gleiche Aufträge (Volumen 1, Erlös 3), Lkw fasst 2: der Wert ist eindeutig, die optimale Sperrmenge nicht."""
    return Instance((1, 1, 1, 1), (3, 3, 3, 3), 2, C.QUELLE_LABELS[C.QUELLE_GLEICH])


def build_instance(quelle: str, family: str, n: int, seed: int) -> Instance:
    """Die Instanz der Seitenleiste: Zufallsinstanz der Familie oder eine der beiden festen Lehrinstanzen."""
    if quelle == C.QUELLE_HAND:
        return hand_instance()
    if quelle == C.QUELLE_GLEICH:
        return equal_instance()
    return make_instance(n, family, seed)
