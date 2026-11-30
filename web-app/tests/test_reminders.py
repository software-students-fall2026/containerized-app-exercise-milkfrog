
"""Test reminder rules, reminder pages and food history."""

from datetime import date, timedelta

import pytest

from inventory import repository
from reminders.rules import left, state
from tests.helpers import FOOD, hidden






@pytest.fixture
def client(app):
    """Create a test client for reminder routes."""
    return app.test_client()


def add_food(db, name, package_date):
    """Add a food item for reminder tests."""
    return repository.add(
        db, {**FOOD, "name": name, "date": package_date}
    )


def test_reminder_rules():
    """Calculate remaining days and determine reminder states."""
    today = date(2026, 11, 30)

    assert left("2026-12-03", today) == 3
    assert left("2026-11-30", today) == 0
    assert left("2026-11-29", today) == -1

    assert state("2026-11-29", today) == "past"
    assert state("2026-11-30", today) == "today"
    assert state("2026-12-02", today) == "soon"
    assert state("2026-12-10", today) == "fine"




@pytest.mark.parametrize(
    "value",
    ["invalid", "2026-02-30", None, 123],
)
def test_invalid_reminder_dates(value):
    """Reject invalid package dates."""
    with pytest.raises(ValueError):
        left(value, date.today())


def test_invalid_reminder_period():
    """Reject invalid reminder periods."""
    for ahead in (-1, 1.5, True):
        with pytest.raises(ValueError):
            state("2026-12-03", date.today(), ahead)


def test_reminders_page(client, db):
    """Display active foods and their reminder states."""
    today = date.today()

    add_food(db, "Apple", today.isoformat())
    add_food(db, "Milk", (today + timedelta(days=2)).isoformat())
    add_food(db, "Bread", (today + timedelta(days=10)).isoformat())

    page = client.get("/reminders/")

    assert page.status_code == 200
    assert b"Food reminders" in page.data
    assert b"Apple" in page.data
    assert b"Milk" in page.data
    assert b"Bread" in page.data
    assert b"Today" in page.data


def test_reminders_only_show_active_foods(client, db):
    """Hide consumed and discarded foods from active reminders."""
    key = add_food(db, "Apple", date.today().isoformat())
    repository.mark(db, key, "consumed")

    page = client.get("/reminders/")

    assert page.status_code == 200
    assert b"Apple" not in page.data


def test_update_food_status(client, db):
    """Mark food as consumed or discarded."""
    key = add_food(db, "Apple", date.today().isoformat())

    page = client.get("/reminders/")
    token = hidden(page, "csrf_token")

    result = client.post(
        f"/reminders/{key}/status",
        data={"status": "consumed", "csrf_token": token},
    )

    assert result.status_code == 303
    assert repository.get(db, key)["status"] == "consumed"

    page = client.get("/reminders/history")
    assert b"Apple" in page.data
    assert b"Consumed" in page.data


def test_restore_food(client, db):
    """Restore a consumed food to active inventory."""
    key = add_food(db, "Apple", date.today().isoformat())
    repository.mark(db, key, "consumed")

    page = client.get("/reminders/history")
    token = hidden(page, "csrf_token")

    result = client.post(
        f"/reminders/{key}/status",
        data={"status": "active", "csrf_token": token},
    )

    assert result.status_code == 303
    assert repository.get(db, key)["status"] == "active"

    page = client.get("/reminders/")
    assert b"Apple" in page.data


def test_history_page(client, db):
    """Display consumed and discarded foods in date order."""
    today = date.today()

    apple = add_food(db, "Apple", today.isoformat())
    milk = add_food(
        db, "Milk", (today + timedelta(days=2)).isoformat()
    )
    bread = add_food(
        db, "Bread", (today - timedelta(days=2)).isoformat()
    )

    repository.mark(db, apple, "consumed")
    repository.mark(db, milk, "discarded")

    page = client.get("/reminders/history")

    assert page.status_code == 200
    assert b"Food history" in page.data
    assert b"Apple" in page.data
    assert b"Milk" in page.data
    assert b"Bread" not in page.data


def test_invalid_status(client, db):
    """Reject invalid food status changes."""
    key = add_food(db, "Apple", date.today().isoformat())

    page = client.get("/reminders/")
    token = hidden(page, "csrf_token")

    result = client.post(
        f"/reminders/{key}/status",
        data={"status": "expired", "csrf_token": token},
    )

    assert result.status_code == 400
    assert repository.get(db, key)["status"] == "active"


def test_missing_food(client):
    """Return 404 when updating a food that does not exist."""
    with client.session_transaction() as session:
        session["csrf_token"] = "test-token"

    result = client.post(
        "/reminders/missing/status",
        data={"status": "consumed", "csrf_token": "test-token"},
    )

    assert result.status_code == 404

