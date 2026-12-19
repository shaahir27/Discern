"""Constants shared by the lab tests and the `lab` fixture (kept out of conftest so tests can import them)."""
from __future__ import annotations

SECRET = b"test-secret-key-that-is-long-enough-0123456789"
DATA_KEY = bytes(range(32))
USERS = {
    "technician": ("tina_tech", "Tech-Pass-2026!"),
    "reviewer": ("rhea_reviewer", "Review-Pass-2026!"),
    "admin": ("adam_admin", "Admin-Pass-2026!"),
}
PROBE_SAMPLES = {
    "samples": [
        {"sample_id": "LAB-R1", "variants": [{"gene": "Rv0678", "mutation": "141_ins_c", "frs": 1.0}]},
        {"sample_id": "LAB-U1", "variants": [{"gene": "pepQ", "mutation": "G197R", "frs": 1.0}]},
        {"sample_id": "LAB-U2", "variants": [{"gene": "Rv0678", "mutation": "c-11a", "frs": 1.0}]},
        {"sample_id": "LAB-S1", "variants": []},
    ]
}


class FakeClock:
    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds
