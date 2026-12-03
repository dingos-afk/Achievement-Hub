"""
Steam API functions for Achievement Hub.

This module connects to the Steam and Steam Store APIs to search for games
and retrieve achievement information.

The Steam API key is loaded from an environment variable so that it is
not exposed in the source code.

Functions:
    get_game_achievements: Retrieves achievements for a Steam game.
    search_steam_games: Searches the Steam Store for games by name.
"""

import os
import requests
from dotenv import load_dotenv

# Load environment variables from the .env file.
load_dotenv()

# Retrieve the Steam API key without hardcoding it.
STEAM_API_KEY = os.getenv("STEAM_API_KEY")

def get_game_achievements(appid: int) -> list[dict]:
    """
    Retrieve the achievements available for a Steam game.

    This function uses the Steam GetSchemaForGame API endpoint to
    retrieve the achievement names, descriptions, and icons.

    Args:
        appid: The unique Steam application ID for the game.

    Returns:
        A list of dictionaries containing achievement information.
        Returns an empty list if the request fails or no achievements
        are available.
    """
    # Check whether the Steam API key is available.
    if not STEAM_API_KEY:
        print("Error: Steam API key was not found.")
        return []

    # Build the URL for the Steam achievement schema request.
    url = "https://api.steampowered.com/ISteamUserStats/GetSchemaForGame/v2/"

    # Provide the API key and game ID as request parameters.
    params = {
        "key": STEAM_API_KEY,
        "appid": appid
    }

    try:
        # Send the request to Steam.
        response = requests.get(url, params=params, timeout=15)

        # Check whether Steam returned a successful response.
        response.raise_for_status()

        # Convert the response into a Python dictionary.
        data = response.json()

        # Access the game information in the response.
        game_data = data.get("game", {})

        # Retrieve the achievement list.
        achievements = game_data.get("availableGameStats", {}).get(
            "achievements", []
        )

        # Create a cleaned list containing the information needed
        # by Achievement Hub.
        results = []

        for achievement in achievements:
            results.append({
                "name": achievement.get("displayName", "Unnamed Achievement"),
                "description": achievement.get("description", ""),
                "icon": achievement.get("icon", ""),
                "hidden": achievement.get("hidden", 0)
            })

        return results

    except requests.exceptions.RequestException as error:
        # Handle connection errors and unsuccessful HTTP responses.
        print(f"Error retrieving Steam achievements: {error}")
        return []

    except (ValueError, KeyError, TypeError) as error:
        # Handle unexpected or invalid response data.
        print(f"Error processing Steam achievement data: {error}")
        return []

def search_steam_games(game_name: str) -> list[dict]:
    """
    Search the Steam Store for games matching a name.

    This function uses the Steam Store search endpoint to find games.
    It returns the game's name, Steam application ID, and image URL.

    Args:
        game_name: The name or partial name of the game to search for.

    Returns:
        A list of dictionaries containing game information.
        Returns an empty list if the search fails or no games are found.
    """
    # Prevent an unnecessary API request if the search is empty.
    if not game_name or not game_name.strip():
        return []

    # Build the Steam Store search URL.
    url = "https://store.steampowered.com/api/storesearch/"

    # Provide the search term and country/language settings.
    params = {
        "term": game_name.strip(),
        "l": "english",
        "cc": "US"
    }

    try:
        # Send the search request to Steam.
        response = requests.get(url, params=params, timeout=15)

        # Check whether the request was successful.
        response.raise_for_status()

        # Convert the response into a Python dictionary.
        data = response.json()

        # Retrieve the list of matching games.
        games = data.get("items", [])

        # Create a cleaned list of search results.
        results = []

        for game in games:
            results.append({
                "name": game.get("name", "Unknown Game"),
                "appid": game.get("id"),
                "image": game.get("tiny_image", "")
            })

        return results

    except requests.exceptions.RequestException as error:
        # Handle connection errors and unsuccessful HTTP responses.
        print(f"Error searching Steam games: {error}")
        return []

    except (ValueError, KeyError, TypeError) as error:
        # Handle unexpected or invalid response data.
        print(f"Error processing Steam search results: {error}")
        return []
