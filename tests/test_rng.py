"""rki_rng.py ist eine unveränderte Kopie der Vorlage `tools/templates/rng_splitmix64_exact.py` des Website-Repos (SplitMix64, plattformfest).

Der Text-Hash prüft, dass die Kopie nicht verändert wurde (Zeilenenden auf LF normiert); die festen Ausgaben prüfen, dass sie auf dieser Plattform dieselben
Bits liefert wie die Vorlage. Wer die Vorlage ändert, ändert alle Messreihen: dann Hash und eingefrorene Tabellen bewusst neu erzeugen."""

import hashlib
from pathlib import Path

import rki_rng

VORLAGE_SHA256 = "d69b2b2fd67c1234cc0d79249676a662a2189d02803eea7d2edfb04b7a505a3f"
ROOT = Path(__file__).resolve().parent.parent


def test_kopie_der_vorlage_ist_unveraendert():
    text = (ROOT / "rki_rng.py").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(text).hexdigest() == VORLAGE_SHA256


def test_feste_folgen_bitgleich():
    r = rki_rng.SplitMix64(0)
    assert [r.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]
    assert [rki_rng.SplitMix64(42).random().hex()] == ["0x1.7bae644c5fd6dp-1"]


def test_below_und_shuffle_sind_ganzzahlig_und_deterministisch():
    a, b = rki_rng.SplitMix64(7), rki_rng.SplitMix64(7)
    assert [a.below(30) for _ in range(5)] == [b.below(30) for _ in range(5)]
    items = list(range(10))
    rki_rng.SplitMix64(3).shuffle(items)
    again = list(range(10))
    rki_rng.SplitMix64(3).shuffle(again)
    assert items == again and sorted(items) == list(range(10)) and items != list(range(10))
