"""Test helpers"""

import re

USER = "tester"
FOOD = {
    "name": "Plain Yogurt",
    "date": "2026-12-03",
    "label": "best",
    "place": "fridge",
}


def hidden(page, name):
    """Hidden field value"""
    return re.search(f'name="{name}" value="([^"]+)"', page.get_data(as_text=True))[1]
