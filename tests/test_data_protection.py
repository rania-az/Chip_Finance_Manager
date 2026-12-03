"""Έλεγχοι για τις δικλείδες ασφαλείας των δεδομένων.

Οι δοκιμές παραποίησης γίνονται σε ΑΝΤΙΓΡΑΦΑ μέσα σε προσωρινό φάκελο,
ποτέ στα πραγματικά αρχεία.
"""
import dataclasses
import os
import shutil
import stat

import pytest

from finance import data_loader
from finance.data_loader import DEFAULT_DATA_DIR, ReadOnlyRepository
from finance.integrity import IntegrityError, verify_integrity


@pytest.fixture
def data_copy(tmp_path):
    dest = tmp_path / "protected"
    shutil.copytree(DEFAULT_DATA_DIR, dest)
    os.chmod(dest, 0o755)  # στο Linux ο φάκελος είναι 0555 στο container
    for f in dest.iterdir():  # τα αντίγραφα κληρονομούν το read-only
        os.chmod(f, stat.S_IWRITE | stat.S_IREAD)
    return dest


def test_real_data_passes_integrity_check():
    assert verify_integrity(DEFAULT_DATA_DIR) == ["customers.csv", "invoices.csv"]


def test_real_data_files_are_read_only_on_disk():
    for f in DEFAULT_DATA_DIR.iterdir():
        assert not os.access(f, os.W_OK), f"{f.name} δεν είναι read-only"


def test_tampered_invoice_is_detected(data_copy):
    path = data_copy / "invoices.csv"
    path.write_text(path.read_text(encoding="utf-8").replace("175000.00", "999.00", 1),
                    encoding="utf-8")
    with pytest.raises(IntegrityError, match="invoices.csv"):
        ReadOnlyRepository(data_copy)


def test_missing_file_is_detected(data_copy):
    (data_copy / "customers.csv").unlink()
    with pytest.raises(IntegrityError, match="λείπει"):
        ReadOnlyRepository(data_copy)


def test_loaded_records_are_immutable():
    repo = ReadOnlyRepository()
    with pytest.raises(dataclasses.FrozenInstanceError):
        repo.invoices[0].net_amount = 0
    with pytest.raises(TypeError):
        repo.customers["CUST-IE-001"] = None  # MappingProxyType
    assert isinstance(repo.invoices, tuple)


def test_loader_exposes_no_write_api():
    names = [n.lower() for n in dir(data_loader) + dir(ReadOnlyRepository)]
    for forbidden in ("write", "save", "update", "delete", "insert"):
        assert not any(forbidden in n for n in names)


def test_invoices_match_calculated_production():
    repo = ReadOnlyRepository()
    for inv in repo.invoices:
        assert inv.chips == inv.pallets * 350
        assert inv.net_amount == inv.chips * inv.unit_price
        assert inv.vat_rate == 0.0  # ενδοκοινοτική παράδοση
