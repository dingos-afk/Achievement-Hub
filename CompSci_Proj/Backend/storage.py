"""
Database Storage for Achievement Hub

This module contains functions that manage permanent
storage of the user's profile, game library, and
achievement completion information.

Functions:
- connect(): Connects to the SQLite database and creates
  the required database table.
- load_data(): Retrieves previously saved user information.
- save_data(): Saves the user's information to the database.

The SQLite database allows user information to remain
saved when the website is refreshed or restarted.

The database location can be configured through the
ACHIEVEMENT_HUB_DB environment variable.
"""

import json
import os
import sqlite3

from pathlib import Path
from typing import Any

# Determine where the SQLite database should be stored.
# Render can provide a persistent disk location through
# the ACHIEVEMENT_HUB_DB environment variable.
DB_PATH = Path(
    os.getenv(
        "ACHIEVEMENT_HUB_DB",
        str(Path(__file__).with_name("achievement_hub.sqlite3"))
    )
)

# Create the database directory if it does not already exist.
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

def connect() -> sqlite3.Connection:
    """
    Connect to the Achievement Hub SQLite database.

    Opens the database file and creates the user_data table
    if it does not already exist.

    The table stores the user's information as a JSON string.

    Returns:
        sqlite3.Connection: An active database connection.
    """

    # Open a connection to the SQLite database.
    connection = sqlite3.connect(DB_PATH)

    # Create the database table if it does not exist.
    connection.execute("""
        CREATE TABLE IF NOT EXISTS user_data (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            payload TEXT NOT NULL
        )
    """)

    return connection

def load_data() -> dict[str, Any]:
    """
    Retrieve the user's saved information from the database.

    Searches the database for the saved profile, games,
    settings, and achievements.

    If no information has been saved yet, a default profile
    is returned instead.

    Returns:
        dict: A dictionary containing the user's saved data.
        Includes username, profile description, consoles,
        sorting preference, games, and achievements.
    """

    # Open the database and retrieve the saved JSON information.
    with connect() as connection:
        row = connection.execute(
            "SELECT payload FROM user_data WHERE id = 1"
        ).fetchone()

    # Return a default profile if the database is empty.
    if row is None:
        return {
            "username": "Player",
            "profile_description": "",
            "consoles_played": [],
            "sort_order": "Highest Priority",
            "games": [],
            "achievements": []
        }

    # Convert the stored JSON string into a Python dictionary.
    return json.loads(row[0])

def save_data(payload: dict[str, Any]) -> None:
    """
    Save the user's information to the SQLite database.

    Converts the supplied Python dictionary into JSON and
    stores it in the database.

    If a previous record exists, it is replaced with
    the updated information.

    Args:
        payload (dict): The profile, game library, settings,
        and achievement information to save.

    Returns:
        None: The information is saved directly to the database.
    """

    # Open a database connection.
    with connect() as connection:

        # Insert the new information or update the existing record.
        connection.execute(
            """
            INSERT INTO user_data (id, payload)
            VALUES (1, ?)
            ON CONFLICT(id)
            DO UPDATE SET payload = excluded.payload
            """,

            # Convert the Python dictionary into a JSON string.
            (json.dumps(payload),)
        )
