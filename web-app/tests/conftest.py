"""Test fixtures"""

import mongomock

import pytest

from app import create_app

from tests.helpers import USER


@pytest.fixture(name="app")
def make_app():
    """App with fake database"""
    return create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-only",
            "DATABASE": mongomock.MongoClient().expirymate_test,
            "MOCK_OCR": True,
        }
    )


@pytest.fixture
def client(app):
    """Logged in client"""
    browser = app.test_client()
    with browser.session_transaction() as session:
        session["user"] = USER
        session["name"] = USER
    return browser


@pytest.fixture
def db(app):
    """App database"""
    return app.extensions["expirymate_db"]
