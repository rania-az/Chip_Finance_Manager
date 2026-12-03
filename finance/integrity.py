"""Έλεγχος ακεραιότητας των προστατευμένων αρχείων με SHA-256.

Το αρχείο `checksums.sha256` περιέχει γραμμές της μορφής
`<sha256>  <όνομα αρχείου>`. Αν οποιοδήποτε αρχείο λείπει ή έχει αλλάξει,
η εφαρμογή σταματά.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

CHECKSUM_FILE = "checksums.sha256"


class IntegrityError(RuntimeError):
    """Τα προστατευμένα δεδομένα έχουν τροποποιηθεί ή λείπουν."""


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:  # μόνο ανάγνωση
        for chunk in iter(lambda: fh.read(65_536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_checksums(data_dir: Path) -> dict[str, str]:
    checksum_path = data_dir / CHECKSUM_FILE
    if not checksum_path.is_file():
        raise IntegrityError(f"Λείπει το αρχείο ελέγχου: {checksum_path}")
    expected: dict[str, str] = {}
    for line in checksum_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, name = line.split(maxsplit=1)
            expected[name.strip()] = digest.lower()
    return expected


def verify_integrity(data_dir: Path) -> list[str]:
    """Επαληθεύει όλα τα αρχεία. Επιστρέφει τη λίστα των αρχείων που ελέγχθηκαν."""
    problems: list[str] = []
    expected = read_checksums(data_dir)
    for name, digest in expected.items():
        path = data_dir / name
        if not path.is_file():
            problems.append(f"λείπει: {name}")
        elif sha256_of(path) != digest:
            problems.append(f"τροποποιήθηκε: {name}")
    if problems:
        raise IntegrityError("Αποτυχία ελέγχου ακεραιότητας -> " + "; ".join(problems))
    return sorted(expected)
