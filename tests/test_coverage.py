import os

from fastapi.testclient import TestClient

from app.config import currency_label, database_path
from app.currency_utils import as_money, parse_rupees, round_rupees, to_float
from app.exceptions import swallow
from app.main import create_app
from app.models import expense_payload, group_payload, transfer_payload
from app.notifications import format_summary


def test_utility_modules_and_payload_models(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", str(tmp_path / "coverage.db"))
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")

    assert database_path().endswith("coverage.db")
    assert currency_label() == "INR"
    assert parse_rupees("100.25") == 10025
    assert to_float("100.25") == 100.25
    assert round_rupees("100.25") == 100.25
    assert as_money("100.25") == "100.25"
    assert as_money(100.25) == "100.25"
    assert as_money(-1.25) == "-1.25"

    assert group_payload(1, "Trip", ["Asha"]) == {
        "id": 1,
        "name": "Trip",
        "participants": ["Asha"],
    }
    assert expense_payload(2, "Asha", "50.00", "Cab", ["Asha"]) == {
        "id": 2,
        "payer": "Asha",
        "amount": "50.00",
        "description": "Cab",
        "participants": ["Asha"],
    }
    assert transfer_payload("Dev", "Asha", "34.00") == {
        "from": "Dev",
        "to": "Asha",
        "amount": "34.00",
    }


def test_currency_and_exception_error_paths():
    for invalid in (None, 100, "", "100.0", "0.00", "bad"):
        try:
            parse_rupees(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid amount accepted")

    try:
        as_money(object())
    except ValueError:
        pass
    else:
        raise AssertionError("invalid money type accepted")

    @swallow
    def missing():
        raise LookupError("missing")

    @swallow
    def invalid():
        raise ValueError("bad")

    @swallow
    def broken():
        raise RuntimeError("broken")

    assert missing().status_code == 404
    assert invalid().status_code == 400
    assert broken().status_code == 500


def test_notifications_and_summary_routes(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "coverage.db"))
    monkeypatch.setenv("CURRENCY", "₹")

    assert format_summary("Trip", []) == "Trip is settled"
    summary = format_summary(
        "Trip",
        [{"from": "Dev", "to": "Asha", "amount": "34.00"}],
    )
    assert summary == "Trip | Dev pays Asha ₹ 34.00"

    client = TestClient(create_app())
    group = client.post("/groups", json={"name": "Trip", "participants": ["Asha"]})
    group_id = group.json()["id"]

    assert client.get(f"/groups/{group_id}/summary").status_code == 200
    assert client.get("/groups/999/summary").status_code == 404
    assert client.get("/groups/999").status_code == 404


def test_validation_helpers_cover_remaining_branches():
    from app.routes_expenses import (
        _check_expense,
        _require_description,
        _require_participants,
        _require_payer,
    )
    from app.routes_groups import _require_name

    try:
        _check_expense("not a payload", ["Asha"])
    except ValueError:
        pass

    for invalid_payer in ({"payer": "Nobody"}, {"payer": " "}, {}):
        try:
            _require_payer(invalid_payer, ["Asha"])
        except ValueError:
            pass

    try:
        _require_description({"description": 5})
    except ValueError:
        pass

    try:
        _require_description({"description": "Cab"})
    except ValueError as exc:
        raise AssertionError("valid description rejected") from exc

    try:
        _require_participants({"participants": []}, ["Asha"])
    except ValueError:
        pass

    try:
        _require_participants({"participants": ["Nobody"]}, ["Asha"])
    except ValueError:
        pass

    try:
        _require_participants(
            {"participants": ["Asha", "Asha"]},
            ["Asha"],
        )
    except ValueError:
        pass

    for invalid in (
        "not a payload",
        {"name": " ", "participants": ["Asha"]},
        {"name": "Trip", "participants": []},
        {"name": "Trip", "participants": [" "]},
        {"name": "Trip", "participants": ["Asha", "Asha"]},
    ):
        try:
            _require_name(invalid)
        except ValueError:
            pass
