"""Compose the original web application with the reminder subsystem."""

from app import create_app as create_base_app
from reminders.routes import reminders


def create_app(config=None):
    """Create the complete application without changing the base factory."""
    application = create_base_app(config)
    application.register_blueprint(reminders)
    return application
