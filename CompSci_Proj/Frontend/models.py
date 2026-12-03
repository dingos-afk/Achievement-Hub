"""
Data Models and Helper Functions for Achievement Hub

This module contains the dataclasses and helper functions
used to manage the user's game library, achievements,
and website state.

Classes:
- Game: Stores information about a video game.
- Achievement: Stores information about a game achievement.
- State: Stores information shared between website pages.

Functions:
- game_completion_percentage(): Calculates the completion
  percentage for a specific game.
- refresh_completed_game_count(): Updates the number of
  fully completed games.
- add_game_to_library(): Adds a game to the user's library
  if it has not already been added.
"""

from dataclasses import dataclass, field

@dataclass
class Game:
    """
    Store information about a video game in the user's library.

    Attributes:
        name (str): The display name of the game.
        appid (int): The unique Steam application ID.
        image (str): The URL of the game's thumbnail image.
        priority (int): The user's priority rating for the game.
    """

    name: str
    appid: int
    image: str = ""
    priority: int = 3

@dataclass
class Achievement:
    """
    Store information about an individual game achievement.

    Attributes:
        name (str): The display name of the achievement.
        Game_name (str): The game associated with the achievement.
        achievement_type (str): The category of the achievement.
        Description (str): A description of the achievement.
        Completed (bool): Whether the user completed it.
        steam_name (str): The internal Steam achievement identifier.
        icon (str): The URL of the achievement's icon.
    """

    name: str
    Game_name: str
    achievement_type: str = "Unspecified"
    Description: str = ""
    Completed: bool = False
    steam_name: str = ""
    icon: str = ""

@dataclass
class State:
    """
    Store information shared between the website's pages.

    Attributes:
        Username (str): The user's display name.
        Games (list[Game]): Games saved in the user's library.
        Achievements (list[Achievement]): Saved achievements.
        Total_completed_games (int): Number of fully completed games.
        Profile_description (str): The user's profile description.
        Consoles_played (list[str]): Consoles used by the user.
        Sort_order (str): The selected game sorting preference.
        Search_results (list[dict]): Results returned by Steam search.
        Search_priority (int): Priority assigned to newly added games.
        Message (str): A message displayed to the user.
    """

    Username: str
    Games: list[Game] = field(default_factory=list)
    Achievements: list[Achievement] = field(default_factory=list)
    Total_completed_games: int = 0
    Profile_description: str = ""
    Consoles_played: list[str] = field(default_factory=list)
    Sort_order: str = "Highest Priority"
    Search_results: list[dict] = field(default_factory=list)
    Search_priority: int = 3
    Message: str = ""

def game_completion_percentage(
    game_name: str,
    achievements: list[Achievement]
) -> int:
    """
    Calculate the percentage of completed achievements for a game.

    Searches through the achievement list and counts how many
    achievements belong to the specified game. It then calculates
    the percentage that have been marked as completed.

    Args:
        game_name (str): The name of the game being checked.
        achievements (list[Achievement]): All saved achievements.

    Returns:
        int: The whole-number completion percentage.
        Returns 0 if the game has no recorded achievements.
    """

    # Find every achievement associated with the selected game.
    selected = [
        achievement
        for achievement in achievements
        if achievement.Game_name == game_name
    ]

    # Prevent division by zero when no achievements exist.
    if not selected:
        return 0

    # Count the achievements that have been completed.
    completed = sum(
        achievement.Completed
        for achievement in selected
    )

    # Calculate and return the completion percentage.
    return round(completed / len(selected) * 100)

def refresh_completed_game_count(state: State) -> None:
    """
    Recalculate the number of fully completed games.

    A game counts as completed when it has at least one
    recorded achievement and every recorded achievement
    has been marked as completed.

    Args:
        state (State): The current website state.

    Returns:
        None: Updates Total_completed_games directly.
    """
    # Start the completed game counter at zero.
    count = 0

    # Examine every game in the user's library.
    for game in state.Games:

        # Find the achievements belonging to the current game.
        selected = [
            achievement
            for achievement in state.Achievements
            if achievement.Game_name == game.name
        ]

        # Check that achievements exist and all are completed.
        if selected and all(
            achievement.Completed for achievement in selected
        ):
            count += 1

    # Update the total stored in the website state.
    state.Total_completed_games = count

def add_game_to_library(state: State, game: Game) -> bool:
    """
    Add a game to the user's library if it is not already saved.

    Uses the Steam App ID to determine whether a game
    already exists. This prevents duplicate games from
    being added to the library.

    Args:
        state (State): The current website state.
        game (Game): The game that the user wants to add.

    Returns:
        bool: True if the game was successfully added.
        False if the game already exists in the library.
    """

    # Check every saved game for a matching Steam App ID.
    for saved_game in state.Games:

        # Prevent the same game from being added twice.
        if saved_game.appid == game.appid:
            return False

    # Add the game if no duplicate was found.
    state.Games.append(game)

    return True
