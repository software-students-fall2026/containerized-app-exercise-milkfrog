"""Inventory tests"""

import pytest

from bson import ObjectId

from inventory import repository

from tests.helpers import FOOD, USER, hidden


def test_repository_contract(db):
    """Repository functions"""
    scan = str(ObjectId())
    key = repository.add(
        db,
        {**FOOD, "name": "  Plain Yogurt  ", "scan": scan, "status": "discarded"},
        user=USER,
    )
    assert repository.get(db, key, user=USER) == {
        **FOOD,
        "scan": scan,
        "id": key,
        "status": "active",
        "user": USER,
    }
    assert repository.edit(
        db,
        key,
        {"name": "Greek yogurt", "status": "discarded", "scan": None},
        user=USER,
    )
    assert repository.edit(db, key, {}, user=USER)
    assert repository.mark(db, key, "consumed", user=USER)
    assert repository.find(db, user=USER) == []
    assert (
        repository.find(db, status="consumed", place="fridge", word="GREEK", user=USER)[
            0
        ]["id"]
        == key
    )
    assert repository.get(db, key, user=USER)["scan"] == scan
    assert repository.mark(db, key, "discarded", user=USER)
    assert repository.mark(db, key, "active", user=USER)
    for missing in (str(ObjectId()), "missing"):
        assert repository.get(db, missing, user=USER) is None
        assert not repository.edit(db, missing, {"name": "Jam"}, user=USER)
        assert not repository.mark(db, missing, "active", user=USER)


@pytest.mark.parametrize(
    "fields",
    [
        {"name": ""},
        {"name": "x" * 101},
        {"date": "2026-02-30"},
        {"date": "20261203"},
        {"date": "2026-12-3"},
        {"label": "made"},
        {"place": "shelf"},
        {"scan": "missing"},
    ],
)
def test_reject_invalid_fields(db, fields):
    """Bad fields refused"""
    with pytest.raises(ValueError):
        repository.add(db, {**FOOD, **fields}, user=USER)
    assert db.foods.count_documents({}) == 0


def test_invalid_repository_parameters(db):
    """Bad parameters refused"""
    with pytest.raises(ValueError, match="status"):
        repository.find(db, "unknown", user=USER)
    with pytest.raises(ValueError, match="storage"):
        repository.find(db, place="unknown", user=USER)
    with pytest.raises(ValueError, match="status"):
        repository.mark(db, str(ObjectId()), "unknown", user=USER)
    with pytest.raises(ValueError, match="submission"):
        repository.add(db, FOOD, user=USER, request_id="unknown")


def test_manual_workflow(client, db):
    """Add and edit by hand"""
    landing = client.get("/", follow_redirects=True)
    assert b"Your inventory is empty" in landing.data
    page = client.get("/foods/new")
    form = {
        **FOOD,
        "csrf_token": hidden(page, "csrf_token"),
        "submission": hidden(page, "submission"),
    }
    assert (
        client.post("/foods/new", data={**form, "date": "2026-02-30"}).status_code
        == 400
    )
    assert (
        client.post("/foods/new", data={**form, "submission": "bad"}).status_code == 400
    )
    result = client.post("/foods/new", data=form, follow_redirects=True)
    assert b"Food added" in result.data
    assert b"Plain Yogurt" in result.data
    assert (
        client.post("/foods/new", data={**form, "name": "Duplicate"}).status_code == 303
    )
    assert db.foods.count_documents({}) == 1
    item = repository.find(db, user=USER)[0]
    assert "scan" not in item
    edit_url = f"/foods/{item['id']}/edit"
    edit = client.get(edit_url)
    assert b"2026-12-03" in edit.data
    change = {**form, "name": "Greek Yogurt", "place": "freezer"}
    assert client.post(edit_url, data={**change, "label": "bad"}).status_code == 400
    assert client.post(edit_url, data=change).status_code == 303
    assert b"Greek Yogurt" in client.get("/foods/").data
    assert repository.get(db, item["id"], user=USER)["place"] == "freezer"
    assert client.get("/foods/bad/edit").status_code == 404
    assert client.post(edit_url, data=FOOD).status_code == 400


def test_filters(client, db):
    """Search, filter and sort"""
    repository.add(db, {**FOOD, "name": "Apple", "date": "2026-10-01"}, user=USER)
    repository.add(
        db, {**FOOD, "name": "Apple [Frozen]", "place": "freezer"}, user=USER
    )
    page = client.get("/foods/?order=desc")
    assert page.data.index(b"Apple [Frozen]") < page.data.index(b">Apple</")
    page = client.get("/foods/?q=%5Bfrozen%5D&place=freezer")
    assert b"Apple [Frozen]" in page.data and b">Apple</" not in page.data
    assert b"No foods match" in client.get("/foods/?q=none").data
    assert client.get("/foods/?place=unknown").status_code == 400
    assert client.get("/foods/?order=unknown").status_code == 400
