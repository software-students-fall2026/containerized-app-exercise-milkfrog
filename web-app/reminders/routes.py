"""Reminder and history pages for ExpiryMate."""



from datetime import date

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from inventory import repository
from reminders.rules import left, state


reminders = Blueprint("reminders", __name__, url_prefix="/reminders")






def get_db():
    """Return the shared MongoDB database."""
    return current_app.extensions["expirymate_db"]

def prepare_food(food, today):
    """Add reminder information to a food record."""
    days = left(food["date"], today)
    food["days_remaining"] = days
    food["reminder_state"] = state(food["date"], today)
    return food






@reminders.get("/")
def index():
    """Display active foods and their reminder states."""
    today = date.today()
    foods = repository.find(get_db(), status="active")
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
    """Change a food's status."""
    new_status = request.form.get("status", "")

    if new_status not in {"active", "consumed", "discarded"}:
        abort(400, "Invalid food status.")

    success = repository.mark(get_db(), key, new_status)
    if not success:
        abort(404, "This food could not be found.")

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
    """Display consumed and discarded foods."""
    db = get_db()
    consumed = repository.find(db, status="consumed")
    discarded = repository.find(db, status="discarded")
    foods = sorted(consumed + discarded, key=lambda food: (food["date"], food["id"]))

    return render_template(
        "history.html",
        foods=foods,
        consumed_count=len(consumed),
        discarded_count=len(discarded),
    )

