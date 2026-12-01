"""Account tests"""

from inventory import repository
from tests.helpers import FOOD, USER, hidden


def register(browser, name, password):
    """Send register form"""
    page = browser.get("/account/register")
    return browser.post(
        "/account/register",
        data={
            "csrf_token": hidden(page, "csrf_token"),
            "name": name,
            "password": password,
        },
    )


def test_pages_need_login(app):
    """Pages need login"""
    browser = app.test_client()
    page = browser.get("/foods/")
    assert page.status_code == 302
    assert page.location.endswith("/account/login")
    login = browser.get("/account/login")
    assert login.status_code == 200
    assert b"Create an account" in login.data
    assert b"Scan activity" not in login.data


def test_register_login_logout(app, db):
    """Register, log out and log in"""
    browser = app.test_client()
    assert register(browser, "ab", "longenough").status_code == 400
    assert register(browser, "kevin", "short").status_code == 400
    created = register(browser, "kevin", "longenough")
    assert created.status_code == 303
    assert created.location.endswith("/foods/")
    assert db.users.find_one({"name": "kevin"})["password"] != "longenough"
    taken = register(app.test_client(), "kevin", "different1")
    assert taken.status_code == 400 and b"already taken" in taken.data

    inventory = browser.get("/foods/")
    assert b"Log out kevin" in inventory.data
    out = browser.post(
        "/account/logout", data={"csrf_token": hidden(inventory, "csrf_token")}
    )
    assert out.status_code == 303
    assert browser.get("/foods/").status_code == 302

    page = browser.get("/account/login")
    form = {"csrf_token": hidden(page, "csrf_token"), "name": "kevin"}
    wrong = browser.post("/account/login", data={**form, "password": "wrongpass"})
    assert wrong.status_code == 400 and b"Wrong username or password" in wrong.data
    right = browser.post("/account/login", data={**form, "password": "longenough"})
    assert right.status_code == 303
    assert browser.get("/foods/").status_code == 200


def test_users_see_only_their_data(client, db):
    """Only own data shown"""
    other = repository.add(db, {**FOOD, "name": "Secret cake"}, user="someone")
    repository.add(db, FOOD, user=USER)
    page = client.get("/foods/")
    assert b"Plain Yogurt" in page.data and b"Secret cake" not in page.data
    assert client.get(f"/foods/{other}/edit").status_code == 404
    status = client.post(
        f"/reminders/{other}/status",
        data={"status": "consumed", "csrf_token": hidden(page, "csrf_token")},
    )
    assert status.status_code == 404
    assert repository.get(db, other, user="someone")["status"] == "active"

    scan = db.scans.insert_one(
        {
            "status": "done",
            "text": "Secret label",
            "dates": [],
            "problems": [],
            "user": "someone",
        }
    )
    assert client.get(f"/scans/{scan.inserted_id}/confirm").status_code == 404
    assert b"Secret label" not in client.get("/scans/").data
    db.photos.insert_one(
        {"_id": scan.inserted_id, "user": "someone", "data": b"x", "type": "image/png"}
    )
    assert client.get(f"/scans/{scan.inserted_id}/photo").status_code == 404
    assert client.get("/scans/bad/photo").status_code == 404
