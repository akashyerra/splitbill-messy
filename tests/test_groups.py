import os

from fastapi.testclient import TestClient

from app.main import create_app


def test_creates_a_group(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    response = client.post(
        "/groups",
        json={"name": "Friday dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )
    assert response.status_code == 201
    assert response.json() == {
        "id": response.json()["id"],
        "name": "Friday dinner",
        "participants": ["Dev", "Rhea", "Asha"],
    }


def test_missing_group_returns_404(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    assert client.get("/groups/999/settlement").status_code == 404
    assert client.post("/groups/999/expenses", json={}).status_code == 404


def test_blank_group_name_and_blank_participant_return_400(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    blank_name = client.post("/groups", json={"name": "  ", "participants": ["Asha"]})
    blank_participant = client.post("/groups", json={"name": "Trip", "participants": [" "]})

    assert blank_name.status_code in (400, 422)
    assert blank_participant.status_code in (400, 422)


def test_names_with_apostrophes_are_preserved(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    response = client.post("/groups", json={"name": "Family", "participants": ["O'Brien", "Asha"]})

    assert response.status_code == 201
    assert response.json()["participants"] == ["O'Brien", "Asha"]
    retrieved = client.get(f"/groups/{response.json()['id']}")
    assert retrieved.json()["participants"] == ["O'Brien", "Asha"]


def test_omitted_participants_uses_group_order(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    group = client.post("/groups", json={"name": "Trip", "participants": ["Dev", "Rhea", "Asha"]})
    group_id = group.json()["id"]

    expense = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "100.00", "description": "Dinner"},
    )

    assert expense.status_code == 201
    assert expense.json()["participants"] == ["Dev", "Rhea", "Asha"]


def test_group_payload_is_stored_as_created(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    created = client.post("/groups", json={"name": "  Trip  ", "participants": ["Dev", "Asha"]})
    retrieved = client.get(f"/groups/{created.json()['id']}")

    assert created.status_code == 201
    assert retrieved.status_code == 200
    assert retrieved.json()["name"] == "  Trip  "
    assert retrieved.json()["participants"] == ["Dev", "Asha"]
