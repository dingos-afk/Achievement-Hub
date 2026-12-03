"""
FastAPI Backend for Achievement Hub

This module creates the backend server used by the
Achievement Hub frontend.

Functions:
- home(): Confirms that the backend is running.
- search_games(): Searches the Steam Store for games.
- game_achievements(): Retrieves achievement definitions
  for a selected Steam game.
- get_saved_data(): Retrieves the user's saved information.
- put_saved_data(): Validates and saves the user's information.

Classes:
- SavedData: Defines the information accepted by the
  database-saving endpoint.

The Steam integration is handled by steam.py.
Permanent user information is handled by storage.py.
"""

import requests

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from steam import search_steam_games, get_game_achievements
from storage import load_data, save_data

# Create the FastAPI application.
app = FastAPI(title="Achievement Hub Backend")

# Allow the frontend to communicate with the backend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "PUT"],
    allow_headers=["*"]
)

@app.get("/")
def home():
    """
    Confirm that the Achievement Hub backend is running.

    Returns:
        dict: A message identifying the backend application.
    """

    return {
        "message": "Achievement Hub Steam Backend"
    }

@app.get("/games/search")
def search_games(name: str):
    """
    Search Steam's Store for games matching a name.

    Sends the supplied search term to the Steam search
    function and returns the matching game information.

    Args:
        name (str): The game name entered by the user.

    Returns:
        dict: A dictionary containing a list of matching games.

    Raises:
        HTTPException: If the search term is empty or
        Steam cannot be reached.
    """

    # Prevent searches with an empty game name.
    if not name.strip():
        raise HTTPException(
            status_code=400,
            detail="Please enter a game name."
        )

    try:
        # Retrieve matching games from Steam.
        games = search_steam_games(name)

        # Return the results to the frontend.
        return {
            "games": games
        }

    except requests.exceptions.RequestException:
        # Return an error if Steam cannot be reached.
        raise HTTPException(
            status_code=502,
            detail="Unable to search Steam games."
        )

@app.get("/games/{appid}/achievements")
def game_achievements(appid: int):
    """
    Retrieve achievement definitions for a Steam game.

    Uses the Steam API integration to retrieve achievement
    names, descriptions, identifiers, and icon information.

    Args:
        appid (int): The Steam application ID of the game.

    Returns:
        dict: The game's App ID, achievement list,
        and total number of achievements.

    Raises:
        HTTPException: If Steam cannot be reached or
        the achievement request fails.
    """

    try:
        # Retrieve the achievement definitions from Steam.
        game_list = get_game_achievements(appid)

        # Create a list for the formatted achievements.
        achievements = []

        # Process every achievement returned by Steam.
        for achievement in game_list:

            # Store only the information needed by the frontend.
            achievements.append({
                "id": achievement.get("name", ""),
                "name": achievement.get("displayName", ""),
                "description": achievement.get("description", ""),
                "icon": achievement.get("icon", "")
            })

        # Return the formatted achievement information.
        return {
            "appid": appid,
            "achievements": achievements,
            "total": len(achievements)
        }

    except requests.exceptions.RequestException:
        # Return an error if the Steam request fails.
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve achievements from Steam."
        )

class SavedData(BaseModel):
    """
    Define and validate the information saved by Achievement Hub.

    Attributes:
        username (str): The user's display name.
        profile_description (str): The user's profile description.
        consoles_played (list[str]): Consoles used by the user.
        sort_order (str): The selected game sorting preference.
        games (list[dict]): The user's saved games.
        achievements (list[dict]): The user's saved achievements.
    """

    username: str = Field(
        default="Player",
        max_length=30
    )

    profile_description: str = Field(
        default="",
        max_length=500
    )

    consoles_played: list[str] = Field(
        default_factory=list
    )

    sort_order: str = "Highest Priority"

    games: list[dict] = Field(
        default_factory=list
    )

    achievements: list[dict] = Field(
        default_factory=list
    )

@app.get("/data")
def get_saved_data():
    """
    Retrieve the user's saved information from SQLite.

    Calls the storage module to load the user's profile,
    game library, settings, and achievement progress.

    Returns:
        dict: The saved user information.
    """

    # Retrieve the saved information from the database.
    return load_data()

@app.put("/data")
def put_saved_data(data: SavedData):
    """
    Validate and save the user's information to SQLite.

    Checks the selected sorting preference and converts
    the submitted information into a dictionary before
    passing it to the storage module.

    Args:
        data (SavedData): The profile, game, and achievement
        information submitted by the frontend.

    Returns:
        dict: A message confirming that the information
        was successfully saved.

    Raises:
        HTTPException: If the sorting preference is invalid
        or the database cannot save the information.
    """

    # List the sorting preferences supported by the website.
    allowed_orders = [
        "Highest Priority",
        "Lowest Priority",
        "Alphabetical"
    ]

    # Prevent unsupported sorting preferences.
    if data.sort_order not in allowed_orders:
        raise HTTPException(
            status_code=400,
            detail="Invalid sort order."
        )

    # Convert the validated Pydantic model into a dictionary.
    payload = data.model_dump()

    try:
        # Save the information using the storage module.
        save_data(payload)

        # Confirm that the information was saved.
        return {
            "saved": True,
            "message": "Data saved successfully."
        }

    except (OSError, ValueError):
        # Return an error if the database cannot save the data.
        raise HTTPException(
            status_code=500,
            detail="Unable to save data."
        )
