"""Reminder and history"""

from datetime import date

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from inventory import repository

from reminders.rules import left

from reminders.rules import state

reminders = Blueprint("reminders", __name__, url_prefix="/reminders")


def get_db():
    """Return shared MongoDB"""
    return current_app.extensions["expirymate_db"]


def prepare_food(food, today):
    """Add reminder information"""
    days = left(food["date"], today)
    food["days_remaining"] = days
    food["reminder_state"] = state(food["date"], today)
    return food


@reminders.get("/")
def index():
    """active foods and reminder states"""
    today = date.today()
    foods = repository.find(get_db(), status="active", user=session["user"])
    foods = [prepare_food(food, today) for food in foods]
    urgent_foods = [food for food in foods if food["reminder_state"] != "fine"]

    return render_template(
        "reminders.html",
        foods=foods,
        urgent_foods=urgent_foods,
        today=today.isoformat(),
        total=len(foods),
        urgent_count=len(urgent_foods),
    )


@reminders.post("/<key>/status")
def update_status(key):
    """Change status"""
    new_status = request.form.get("status", "")

    if new_status not in {"active", "consumed", "discarded"}:
        abort(400, "Invalid food status.")

    success = repository.mark(get_db(), key, new_status, user=session["user"])
    if not success:
        abort(404, "food could not be found.")

    messages = {
        "active": "Food restored to your inventory.",
        "consumed": "Food marked as consumed.",
        "discarded": "Food marked as discarded.",
    }
    flash(messages[new_status], "success")

    if new_status == "active":
        return redirect(url_for("reminders.history"), code=303)

    return redirect(url_for("reminders.index"), code=303)


@reminders.get("/history")
def history():
    """Display consumed foods"""
    db = get_db()
    consumed = repository.find(db, status="consumed", user=session["user"])
    discarded = repository.find(db, status="discarded", user=session["user"])
    foods = sorted(consumed + discarded, key=lambda food: (food["date"], food["id"]))

    return render_template(
        "history.html",
        foods=foods,
        consumed_count=len(consumed),
        discarded_count=len(discarded),
    )
