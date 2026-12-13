"""Gemeinsame Fixtures: die Mini-Instanzen, an denen jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import rki_constants as C  # noqa: E402
from rki_rng import SplitMix64  # noqa: E402
from rki_scenario import Instance, hand_instance  # noqa: E402


@pytest.fixture
def hand():
    """Handbeispiel: Aufträge A bis F, Ladevolumen 2 5 3 6 1 4, Erlös 5 8 6 4 4 3, Lkw fasst 9, k = 2 (Handrechnung in tests/test_algorithm.py)."""
    return hand_instance()


@pytest.fixture
def equal4():
    """Vier gleiche Aufträge (Volumen 1, Erlös 3), Lkw fasst 2."""
    return Instance((1, 1, 1, 1), (3, 3, 3, 3), 2, "gleich")


def random_small(rng: SplitMix64, n: int, wmax: int = 6, pmax: int = 9):
    """Kleine Zufallsinstanz für die Orakel-Tests (Ladevolumen 1 bis wmax, Erlös 1 bis pmax, Lkw 30 bis 60 % des Gesamtvolumens)."""
    w = [1 + rng.below(wmax) for _ in range(n)]
    p = [1 + rng.below(pmax) for _ in range(n)]
    return w, p, max(1, sum(w) * (3 + rng.below(4)) // 10)


@pytest.fixture
def small_instances():
    """200 reproduzierbare Mini-Instanzen (n = 4 bis 9) als Liste (w, p, cap)."""
    rng = SplitMix64(2026121306)
    return [random_small(rng, 4 + rng.below(6)) for _ in range(200)]


ALL_FAMILIES = C.FAMILIES
