"""Reminder rules"""

from datetime import date as date_type


def _to_date(value):
    """Turn text into date"""

    if isinstance(value, date_type):
        return value

    if isinstance(value, str):
        try:
            return date_type.fromisoformat(value)
        except ValueError as error:
            raise ValueError("Invalid date format. Use YYYY-MM-DD.") from error

    raise ValueError("Date must be a date object or YYYY-MM-DD string.")


def left(date, today):
    """Days left"""

    package_date = _to_date(date)
    current_date = _to_date(today)

    return (package_date - current_date).days


def state(date, today, ahead=3):
    """Reminder state"""

    if not isinstance(ahead, int) or isinstance(ahead, bool) or ahead < 0:
        raise ValueError("Reminder days must be a non-negative integer.")

    days = left(date, today)

    if days < 0:
        return "past"

    if days == 0:
        return "today"

    if days <= ahead:
        return "soon"

    return "fine"
