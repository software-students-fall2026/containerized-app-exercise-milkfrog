"""Photos and scans"""

from datetime import datetime
from datetime import timedelta
from datetime import timezone

from io import BytesIO

import requests

from PIL import Image

from inventory.repository import object_id

MAX_REQUEST_BYTES = 10_000_000

IMAGE_TYPES = {
    "JPEG": ("package.jpg", "image/jpeg"),
    "PNG": ("package.png", "image/png"),
}


class ScanUnavailable(Exception):
    """ML client failed"""


def validate_photo(photo):
    """Check photo"""
    if photo is None:
        raise ValueError("Take a photo or choose a JPEG or PNG to upload.")
    content = photo.read()
    if not content:
        raise ValueError(
            "The photo is empty. Take another photo or choose a different file."
        )
    try:
        with Image.open(BytesIO(content), formats=list(IMAGE_TYPES)) as image:
            if image.width * image.height > 40_000_000:
                raise ValueError(
                    "This photo has too many pixels. Resize it or take another photo."
                )
            image.load()
            return content, {
                "width": image.width,
                "height": image.height,
                "size": len(content),
                "format": image.format,
            }
    except (OSError, SyntaxError, Image.DecompressionBombError) as error:
        raise ValueError("Choose a readable JPEG or PNG photo.") from error


def scan_with_ml(base_url, content, image_format):
    """Send photo to ML client"""
    name, mimetype = IMAGE_TYPES[image_format]
    try:
        reply = requests.post(
            f"{base_url.rstrip('/')}/scan",
            files={"photo": (name, content, mimetype)},
            timeout=30,
            allow_redirects=False,
        )
        if reply.status_code != 200:
            raise ScanUnavailable(f"ML returned HTTP {reply.status_code}")
        key = object_id(reply.json()["id"])
    except (requests.RequestException, KeyError, TypeError, ValueError) as error:
        raise ScanUnavailable("ML request failed or returned invalid JSON") from error
    if key is None:
        raise ScanUnavailable("ML response did not have a valid scan ID")
    return str(key)


def create_demo_scan(db, photo, user):
    """Save demo scan"""
    now = datetime.now(timezone.utc)
    example_date = (now.date() + timedelta(days=5)).isoformat()
    document = {
        "time": now,
        "status": "done",
        "engine": "demo",
        "text": f"BEST BY {example_date}",
        "dates": [{"date": example_date, "label": "best", "raw": example_date}],
        "problems": [],
        "lines": [],
        "photo": photo,
        "user": user,
    }
    return str(db.scans.insert_one(document).inserted_id)


def assign_scan(db, scan_id, user):
    """Give scan to user"""
    db.scans.update_one(
        {"_id": object_id(scan_id), "user": {"$exists": False}},
        {"$set": {"user": user}},
    )


def save_photo(db, scan_id, user, content, image_format):
    """Save photo"""
    db.photos.insert_one(
        {
            "_id": object_id(scan_id),
            "user": user,
            "data": content,
            "type": IMAGE_TYPES[image_format][1],
        }
    )


def get_photo(db, scan_id, user):
    """Get photo"""
    key = object_id(scan_id)
    return db.photos.find_one({"_id": key, "user": user}) if key is not None else None


def get_scan(db, scan_id, user):
    """Get scan"""
    key = object_id(scan_id)
    return db.scans.find_one({"_id": key, "user": user}) if key is not None else None


def recent_scans(db, user):
    """Recent scans"""
    return list(
        db.scans.find({"user": user}).sort([("time", -1), ("_id", -1)]).limit(50)
    )
