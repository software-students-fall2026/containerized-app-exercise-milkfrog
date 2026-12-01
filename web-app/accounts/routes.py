"""Account pages"""

from flask import Blueprint
from flask import redirect
from flask import render_template
from flask import request
from flask import session
from flask import url_for


from werkzeug.security import check_password_hash
from werkzeug.security import generate_password_hash

from inventory.routes import get_db

accounts = Blueprint("accounts", __name__, url_prefix="/account")


def sign_in(key, name):
    """Log user in"""
    session.clear()
    session["user"] = str(key)
    session["name"] = name
    return redirect(url_for("inventory.index"), code=303)


@accounts.route("/register", methods=["GET", "POST"])
def register():
    """Register"""
    error = None
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        password = request.form.get("password", "")
        if not 3 <= len(name) <= 30:
            error = "Choose a username of 3-30 characters."
        elif len(password) < 8:
            error = "Use a password > 8 characters."
        elif get_db().users.find_one({"name": name}):
            error = "That username is already taken."
        else:
            hashed = generate_password_hash(password)
            saved = get_db().users.insert_one({"name": name, "password": hashed})
            return sign_in(saved.inserted_id, name)
    page = render_template(
        "account.html", title="Create an account", page="register", error=error
    )
    return page, (400 if error else 200)


@accounts.route("/login", methods=["GET", "POST"])
def login():
    """Log in"""
    error = None
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        password = request.form.get("password", "")
        user = get_db().users.find_one({"name": name})
        if user and check_password_hash(user["password"], password):
            return sign_in(user["_id"], user["name"])
        error = "Wrong username or password."
    page = render_template("account.html", title="Log in", page="login", error=error)
    return page, (400 if error else 200)


@accounts.post("/logout")
def logout():
    """Log out"""
    session.clear()
    return redirect(url_for("accounts.login"), code=303)
