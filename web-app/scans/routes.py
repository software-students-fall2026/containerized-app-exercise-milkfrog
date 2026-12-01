"""Scan pages"""

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from inventory import repository

from inventory.routes import get_db, save_new_food

from scans import service

scans = Blueprint("scans", __name__, url_prefix="/scans")
MESSAGES = {
    "no_text": "No text could be read",
    "no_date": "No date could be read. Enter it below or try another photo",
    "many": "More than one date was found",
    "no_year": "The year was estimated",
    "no_day": "The day was estimated as last day of the month",
    "swap": "The month and day are ambiguous",
    "bad_date": "Some of the detected dates are invalid.",
    "blurry": "Some text was unclear",
}
UNAVAILABLE = "The recognition service is temporarily unavailable, add food manually."


@scans.route("/new", methods=["GET", "POST"])
def capture():
    """Upload photo"""
    if request.method == "GET":
        return render_template("capture.html")
    try:
        content, photo = service.validate_photo(request.files.get("photo"))
    except ValueError as error:
        return render_template("capture.html", error=str(error)), 400

    db = get_db()
    user = session["user"]
    if current_app.config["MOCK_OCR"]:
        scan_id = service.create_demo_scan(db, photo, user)
    else:
        try:
            scan_id = service.scan_with_ml(
                current_app.config["ML_URL"], content, photo["format"]
            )
        except service.ScanUnavailable as error:
            current_app.logger.warning("OCR unavailable: %s", error)
            return render_template("capture.html", error=UNAVAILABLE), 503
        service.assign_scan(db, scan_id, user)
        if service.get_scan(db, scan_id, user) is None:
            current_app.logger.warning("ML did not store scan %s", scan_id)
            return render_template("capture.html", error=UNAVAILABLE), 503
    service.save_photo(db, scan_id, user, content, photo["format"])
    return redirect(url_for("scans.confirm", scan_id=scan_id), code=303)


@scans.get("/<scan_id>/photo")
def image(scan_id):
    """Send photo"""
    saved = service.get_photo(get_db(), scan_id, session["user"])
    if saved is None:
        abort(404, "This photo could not be found.")
    return Response(saved["data"], mimetype=saved["type"])


@scans.route("/<scan_id>/confirm", methods=["GET", "POST"])
def confirm(scan_id):
    """Confirm scan"""
    db = get_db()
    scan = service.get_scan(db, scan_id, session["user"])
    if scan is None or scan["status"] != "done":
        abort(
            404, "This scan could not be found. Take a new photo or add food manually."
        )
    candidates = [item for item in scan["dates"] if item["label"] in repository.LABELS]
    values = candidates[0] if len(candidates) == 1 else {}
    error = None
    if request.method == "POST":
        values = request.form.to_dict()
        values["scan"] = str(scan["_id"])
        try:
            return save_new_food(values, request_id=values["scan"])
        except ValueError as failure:
            error = str(failure)

    return render_template(
        "confirm.html",
        scan=scan,
        candidates=candidates,
        values=values,
        error=error,
        messages=MESSAGES,
    ), (400 if error else 200)


@scans.get("/")
def activity():
    """Scan activity"""
    return render_template(
        "scans.html",
        records=service.recent_scans(get_db(), session["user"]),
        messages=MESSAGES,
    )
