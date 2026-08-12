"""
db.py

This file's ONLY job is to create and manage the connection to CognoDB.
Keeping this separate (instead of connecting inside main.py) means:
  - We only write connection logic once
  - If CognoDB is down, we handle that error in one place
  - Every other file just imports 'get_driver()' and doesn't worry about *how* we connect
"""

import os
from neo4j import GraphDatabase
from dotenv import load_dotenv

# load_dotenv() reads the .env file and makes those values available
# via os.getenv() below - this is how secrets stay out of our code
load_dotenv()

URI = os.getenv("COGNODB_URI")
USER = os.getenv("COGNODB_USER")
PASSWORD = os.getenv("COGNODB_PASSWORD")

# This will hold our single shared connection ("driver") to the database.
# We create it once and reuse it, instead of reconnecting on every request.
_driver = None


def get_driver():
    """
    Returns a working connection to CognoDB.
    If we don't have one yet, create it. If credentials are missing
    or the database is unreachable, raise a clear error instead of
    letting the app crash with a confusing message later.
    """
    global _driver

    if not URI or not USER or not PASSWORD:
        raise RuntimeError(
            "Missing database credentials. Did you create a .env file "
            "from .env.example and fill in your CognoDB details?"
        )

    if _driver is None:
        _driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

    return _driver


def verify_connection():
    """
    Actually tests the connection by asking the database to verify itself.
    We call this once when the app starts, so we find out immediately
    if something's wrong, instead of failing later on a random request.
    """
    try:
        driver = get_driver()
        driver.verify_connectivity()
        return True, "Connected to CognoDB successfully."
    except Exception as e:
        return False, f"Could not connect to CognoDB: {e}"


def close_driver():
    """Cleanly closes the connection when the app shuts down."""
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None
