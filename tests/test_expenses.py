import os

from fastapi.testclient import TestClient

from app.main import create_app


def test_stores_an_expense(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post("/groups", json={"name": "Trip", "participants": ["Asha", "Dev"]})
    group_id = created.json()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "50.00", "description": "cab"},
    )
    assert response.status_code == 201
    assert response.json()["payer"] == "Asha"


def test_settlement_assigns_remaining_rupee_to_earlier_names(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    group = client.post("/groups", json={"name": "Dinner", "participants": ["Dev", "Rhea", "Asha"]})
    group_id = group.json()["id"]

    response = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "100.00",
            "description": "Dinner",
            "participants": ["Dev", "Rhea", "Asha"],
        },
    )

    assert response.status_code == 201
    settlement = client.get(f"/groups/{group_id}/settlement")
    assert settlement.status_code == 200
    assert settlement.json() == {
        "transfers": [
            {"from": "Dev", "to": "Asha", "amount": "34.00"},
            {"from": "Rhea", "to": "Asha", "amount": "33.00"},
        ]
    }


def test_bad_amount_unknown_payer_and_missing_description_are_rejected(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    group = client.post("/groups", json={"name": "Trip", "participants": ["Asha", "Dev"]})
    group_id = group.json()["id"]

    bad_amount = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "50.0", "description": "cab"},
    )
    unknown_payer = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Nobody", "amount": "50.00", "description": "cab"},
    )
    missing_description = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "50.00"},
    )

    assert bad_amount.status_code in (400, 422)
    assert unknown_payer.status_code in (400, 422)
    assert missing_description.status_code in (400, 422)


def test_unknown_participant_and_self_only_expense(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    group = client.post("/groups", json={"name": "Trip", "participants": ["Asha", "Dev"]})
    group_id = group.json()["id"]

    unknown_participant = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "50.00", "description": "cab", "participants": ["Nobody"]},
    )
    self_only = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "20.00",
            "description": "own meal",
            "participants": ["Asha"],
        },
    )

    assert unknown_participant.status_code in (400, 422)
    assert self_only.status_code == 201
    assert client.get(f"/groups/{group_id}/settlement").json() == {"transfers": []}
