"""
Main Website Application for Achievement Hub

This module contains the routes and functions responsible
for running the Achievement Hub website.

Functions:
- backend_get(): Sends GET requests to the backend.
- backend_put(): Sends PUT requests to the backend.
- state_payload(): Converts website state into JSON data.
- save_state(): Saves website information to the backend.
- load_state(): Retrieves previously saved website information.
- get_achievements_from_backend(): Retrieves achievements for a game.
- index(): Loads the homepage and saved information.
- Home(): Displays the website homepage.
- Profile(): Displays the user's profile.
- save_profile(): Saves updated profile information.
- Settings(): Displays the website settings.
- save_settings(): Saves the user's sorting preference.
- library(): Displays Steam game search.
- search_games(): Searches Steam for games.
- add_game(): Adds a selected game to the library.
- individual_game(): Displays an individual game's achievements.
- edit_game_achievements(): Displays achievement editing controls.
- save_achievement(): Updates an achievement's completion status.
- view_Games(): Displays the user's saved games.
- remove_game(): Removes a game from the library.
- view_Achievements(): Displays all saved achievements.

The frontend communicates with the FastAPI backend.
The backend handles Steam requests and permanent database storage.
"""

from drafter import *
import requests

from models import (
    Achievement,
    Game,
    State,
    add_game_to_library,
    game_completion_percentage,
    refresh_completed_game_count
)

from design import page_start, panel

# Address of the deployed FastAPI backend.
BACKEND_URL = "https://achievement-hub-backend.onrender.com"

# Maximum time to wait for a backend response.
REQUEST_TIMEOUT = 20

def backend_get(path: str, params: dict | None = None) -> dict:
    """
    Send a GET request to the Achievement Hub backend.

    Used to retrieve information such as Steam search results,
    achievement definitions, and previously saved user data.

    Args:
        path (str): The backend endpoint being requested.
        params (dict): Optional URL parameters for the request.

    Returns:
        dict: The JSON response converted into a Python dictionary.

    Raises:
        requests.exceptions.RequestException: If the request fails.
    """

    # Construct the complete backend URL.
    url = BACKEND_URL + path

    # Send the GET request with the optional parameters.
    response = requests.get(
        url,
        params=params,
        timeout=REQUEST_TIMEOUT
    )

    # Raise an exception if the backend returns an error.
    response.raise_for_status()

    # Convert the response into a Python dictionary.
    return response.json()

def backend_put(path: str, payload: dict) -> dict:
    """
    Send a PUT request to the backend.

    Used to send updated profile, game library, and achievement
    information to the database storage endpoints.

    Args:
        path (str): The backend endpoint receiving the information.
        payload (dict): The information being sent to the backend.

    Returns:
        dict: The JSON response returned by the backend.

    Raises:
        requests.exceptions.RequestException: If the request fails.
    """

    # Construct the complete backend URL.
    url = BACKEND_URL + path

    # Send the information as JSON to the backend.
    response = requests.put(
        url,
        json=payload,
        timeout=REQUEST_TIMEOUT
    )

    # Check whether the backend successfully processed the request.
    response.raise_for_status()

    # Return the backend's response.
    return response.json()

def state_payload(state: State) -> dict:
    """
    Convert the current website state into JSON-compatible data.

    The Drafter State contains Game and Achievement objects.
    These objects must be converted into dictionaries before
    they can be sent to the backend database.

    Args:
        state (State): The current website state.

    Returns:
        dict: A dictionary containing the user's profile,
        game library, settings, and achievement information.
    """

    # Convert the user's games into dictionaries.
    games = []

    for game in state.Games:
        games.append({
            "name": game.name,
            "appid": game.appid,
            "image": game.image,
            "priority": game.priority
        })

    # Convert the user's achievements into dictionaries.
    achievements = []

    for achievement in state.Achievements:
        achievements.append({
            "name": achievement.name,
            "game_name": achievement.Game_name,
            "achievement_type": achievement.achievement_type,
            "description": achievement.Description,
            "completed": achievement.Completed,
            "steam_name": achievement.steam_name,
            "icon": achievement.icon
        })

    # Combine the profile, games, settings, and achievements.
    return {
        "username": state.Username,
        "profile_description": state.Profile_description,
        "consoles_played": state.Consoles_played,
        "sort_order": state.Sort_order,
        "games": games,
        "achievements": achievements
    }

def save_state(state: State) -> None:
    """
    Save the current website state to the backend database.

    Converts the current State into JSON-compatible information
    and sends it to the backend's /data endpoint.

    Args:
        state (State): The current website state.

    Returns:
        None: Updates the website message to indicate
        whether the save operation succeeded.
    """

    # Convert the current state into a dictionary.
    payload = state_payload(state)

    try:
        # Send the information to the database endpoint.
        backend_put("/data", payload)

        # Inform the user that their information was saved.
        state.Message = "Your changes have been saved."

    except requests.exceptions.RequestException:
        # Display an error if the backend cannot save the data.
        state.Message = (
            "Could not save your information. "
            "Check the backend connection and try again."
        )

def load_state(state: State) -> State:
    """
    Retrieve previously saved information from the database.

    Requests the saved profile, games, and achievements
    from the backend and restores them into the Drafter State.

    Args:
        state (State): The current website state.

    Returns:
        State: The updated state containing the saved information.
    """

    try:
        # Request the saved information from the backend.
        data = backend_get("/data")

        # Restore the user's profile information.
        state.Username = data.get("username") or state.Username
        state.Profile_description = data.get(
            "profile_description", ""
        )
        state.Consoles_played = data.get("consoles_played", [])
        state.Sort_order = data.get(
            "sort_order",
            "Highest Priority"
        )

        # Rebuild the Game objects from the saved dictionaries.
        state.Games = []

        for game in data.get("games", []):
            state.Games.append(
                Game(
                    game["name"],
                    int(game["appid"]),
                    game.get("image", ""),
                    int(game.get("priority", 3))
                )
            )

        # Rebuild the Achievement objects from the saved dictionaries.
        state.Achievements = []

        for achievement in data.get("achievements", []):
            state.Achievements.append(
                Achievement(
                    achievement.get("name", "Unnamed achievement"),
                    achievement.get("game_name", ""),
                    achievement.get("achievement_type", "Unspecified"),
                    achievement.get("description", ""),
                    bool(achievement.get("completed", False)),
                    achievement.get("steam_name", ""),
                    achievement.get("icon", "")
                )
            )

        # Update the number of completed games.
        refresh_completed_game_count(state)

    except (
        requests.exceptions.RequestException,
        ValueError,
        KeyError,
        TypeError
    ):
        # Keep the website usable if loading fails.
        state.Message = (
            "Saved data could not be loaded. "
            "Check the backend connection."
        )

    return state

def get_achievements_from_backend(appid: int) -> list[dict]:
    """
    Retrieve achievement definitions for a Steam game.

    Sends the game's Steam App ID to the backend and retrieves
    the achievement information returned by Steam.

    Args:
        appid (int): The Steam application ID of the selected game.

    Returns:
        list[dict]: A list of achievement dictionaries.
    """

    # Request the achievement information from the backend.
    data = backend_get(
        f"/games/{appid}/achievements"
    )

    # Return the list of achievements.
    return data.get("achievements", [])

def index(state: State):
    """
    Display the homepage and load previously saved information.

    This is the main entry route for the Achievement Hub website.
    It retrieves the user's information before displaying
    the homepage.

    Args:
        state (State): The current website state.

    Returns:
        Page: The Achievement Hub homepage.
    """

    # Load saved profile, games, and achievements.
    load_state(state)

    # Display the homepage.
    return Home(state)

def Home(state: State):
    """
    Display the Achievement Hub homepage.

    Shows a summary of the user's library, completed games,
    and recently added games. Provides navigation buttons
    to the main website sections.

    Args:
        state (State): The current website state.

    Returns:
        Page: The completed homepage.
    """

    # Update the completed game count before displaying it.
    refresh_completed_game_count(state)

    # Create the page heading and navigation.
    page = page_start(
        "Welcome to Achievement Hub",
        "Track your Steam game achievements in one place."
    )

    # Display a summary of the user's library.
    page.append(
        panel([
            Paragraph(f"Welcome, {state.Username}!"),
            Paragraph(f"Games in your library: {len(state.Games)}"),
            Paragraph(
                f"Fully completed games: "
                f"{state.Total_completed_games}"
            ),
            Button("Browse Steam games", "library"),
            Button("View my games", "view_Games"),
            Button("View achievements", "view_Achievements")
        ], "Your hub")
    )

    # Prepare the recently added games section.
    recent = []

    # Display the four most recently added games.
    for game in state.Games[-4:]:
        percentage = game_completion_percentage(
            game.name,
            state.Achievements
        )

        recent.append(
            Paragraph(
                f"{game.name} — {percentage}% complete"
            )
        )

    # Display a message if the user has not added any games.
    if not recent:
        recent = [
            Paragraph(
                "Your library is empty. "
                "Browse Steam to add your first game."
            )
        ]

    page.append(panel(recent, "Recently added"))

    # Display any messages generated by other routes.
    if state.Message:
        page.append(Paragraph(state.Message))

    return Page(page)


def Profile(state: State):
    """
    Display the user's editable profile information.

    Allows the user to change their username, profile
    description, and consoles they play.

    Args:
        state (State): The current website state.

    Returns:
        Page: The profile editing page.
    """

    # Create the page heading.
    page = page_start(
        "My Profile",
        "Update the information displayed in your hub."
    )

    # Create the profile editing form.
    page.append(
        panel([
            "Username",
            TextBox("username", state.Username),

            "Profile description",
            TextArea("description", state.Profile_description),

            "Consoles (separate with commas)",
            TextBox(
                "consoles",
                ", ".join(state.Consoles_played)
            ),

            Button("Save profile", "save_profile")
        ], "Profile details")
    )

    # Display any success or error messages.
    if state.Message:
        page.append(Paragraph(state.Message))

    return Page(page)

def save_profile(
    state: State,
    username: str,
    description: str,
    consoles: str
):
    """
    Validate and save the user's profile information.

    Updates the username, description, and list of consoles.
    The updated profile is then saved to the backend database.

    Args:
        state (State): The current website state.
        username (str): The username entered by the user.
        description (str): The user's profile description.
        consoles (str): A comma-separated list of consoles.

    Returns:
        Page: The updated profile page.
    """

    # Remove unnecessary whitespace from the username.
    username = (username or "").strip()

    # Prevent the user from submitting an empty username.
    if not username:
        state.Message = "Please enter a username."
        return Profile(state)

    # Limit the username to 30 characters.
    if len(username) > 30:
        state.Message = (
            "Your username must be 30 characters or fewer."
        )
        return Profile(state)

    # Update the user's profile information.
    state.Username = username
    state.Profile_description = (description or "").strip()[:500]

    # Convert the comma-separated console text into a list.
    state.Consoles_played = [
        console.strip()
        for console in (consoles or "").split(",")
        if console.strip()
    ]

    # Save the updated profile to the database.
    save_state(state)

    return Profile(state)

def Settings(state: State):
    """
    Display the website settings page.

    Allows the user to select how their game library
    should be sorted.

    Args:
        state (State): The current website state.

    Returns:
        Page: The settings page.
    """

    # Create the page heading.
    page = page_start(
        "Settings",
        "Choose how your saved games are organized."
    )

    # Create the sorting preference form.
    page.append(
        panel([
            "Default library sorting",

            SelectBox(
                "sort_order",
                [
                    "Highest Priority",
                    "Lowest Priority",
                    "Alphabetical"
                ]
            ),

            Button("Save settings", "save_settings")
        ], "Preferences")
    )

    # Display any messages.
    if state.Message:
        page.append(Paragraph(state.Message))

    return Page(page)

def save_settings(state: State, sort_order: str):
    """
    Validate and save the selected game sorting preference.

    Checks that the selected option is supported before
    updating the website state and saving it to the database.

    Args:
        state (State): The current website state.
        sort_order (str): The selected sorting preference.

    Returns:
        Page: The updated settings page.
    """

    # List the supported sorting options.
    allowed_orders = [
        "Highest Priority",
        "Lowest Priority",
        "Alphabetical"
    ]

    # Reject invalid sorting options.
    if sort_order not in allowed_orders:
        state.Message = "Please choose a valid sorting option."
        return Settings(state)

    # Update the sorting preference.
    state.Sort_order = sort_order

    # Save the updated settings.
    save_state(state)

    return Settings(state)

def library(state: State):
    """
    Display the Steam game search page.

    Allows users to search for games using the Steam Store
    and select a priority before adding a game to their library.

    Args:
        state (State): The current website state.

    Returns:
        Page: The Steam game search page.
    """

    # Create the page heading.
    page = page_start(
        "Browse Steam",
        "Search Steam's store and add games to your library."
    )

    # Create the game search form.
    page.append(
        panel([
            "Game name",
            TextBox("search_name", ""),

            "Library priority (1 = low, 5 = high)",
            SelectBox(
                "priority",
                [5, 4, 3, 2, 1]
            ),

            Button("Search Steam", "search_games")
        ], "Find a game")
    )

    # Display the search status.
    if state.Message:
        page.append(Paragraph(state.Message))

    # Display every game returned by the search.
    for game in state.Search_results:
        page.append(
            panel([
                Paragraph(game.get("name", "Unknown game")),

                Button(
                    "Add to my games",
                    "add_game",
                    appid=game.get("appid"),
                    game_name=game.get("name", ""),
                    image=game.get("image", "")
                )
            ])
        )

    return Page(page)

def search_games(
    state: State,
    search_name: str = "",
    priority: int = 3
):
    """
    Search the Steam Store for games matching the user's input.

    Validates the search term, sends it to the backend,
    and stores the returned game information in the website state.

    Args:
        state (State): The current website state.
        search_name (str): The name of the game being searched.
        priority (int): The priority assigned to a new game.

    Returns:
        Page: The Steam search page containing the results
        or an appropriate error message.
    """

    # Remove unnecessary whitespace.
    name = (search_name or "").strip()

    # Prevent searches with an empty game name.
    if not name:
        state.Message = "Enter a game name before searching."
        return library(state)

    # Limit the length of the search term.
    if len(name) > 100:
        state.Message = "Please keep the search under 100 characters."
        return library(state)

    try:
        # Request matching games from the backend.
        data = backend_get(
            "/games/search",
            {"name": name}
        )

        # Store the search results.
        state.Search_results = data.get("games", [])

        # Convert the selected priority into an integer.
        state.Search_priority = max(
            1,
            min(5, int(priority))
        )

        # Display the number of results.
        if state.Search_results:
            state.Message = (
                f"Found {len(state.Search_results)} result(s)."
            )
        else:
            state.Message = "No matching games were found."

    except (
        requests.exceptions.RequestException,
        ValueError,
        TypeError
    ):
        # Clear the results if the search fails.
        state.Search_results = []

        state.Message = (
            "Steam search is temporarily unavailable. "
            "Please try again."
        )

    return library(state)

def add_game(
    state: State,
    appid: int,
    game_name: str,
    image: str = ""
):
    """
    Add a selected Steam game to the user's library.

    Creates a Game object using the information returned
    by Steam and checks whether the game already exists.

    Args:
        state (State): The current website state.
        appid (int): The Steam application ID of the game.
        game_name (str): The display name of the selected game.
        image (str): The game's thumbnail image URL.

    Returns:
        Page: The Steam search page with an updated message.
    """

    try:
        # Create a Game object using the selected search result.
        game = Game(
            str(game_name),
            int(appid),
            image or "",
            state.Search_priority
        )

        # Attempt to add the game to the library.
        if add_game_to_library(state, game):

            # Save the updated library.
            save_state(state)

            state.Message = (
                f"{game.name} was added. "
                "Open it to load its achievements."
            )

        else:
            # Inform the user if the game already exists.
            state.Message = (
                "That game is already in your library."
            )

    except (ValueError, TypeError):
        # Handle invalid game information.
        state.Message = (
            "That game could not be added. "
            "Search again and select a valid result."
        )

    return library(state)

def individual_game(state: State, appid: int):
    """
    Display information and achievements for one selected game.

    Searches the user's library for the selected game.
    If its achievements have not already been loaded,
    the function retrieves them from the backend.

    Args:
        state (State): The current website state.
        appid (int): The Steam application ID of the game.

    Returns:
        Page: A page displaying the selected game's achievements.
    """

    # Find the selected game in the user's library.
    selected = next(
        (
            game for game in state.Games
            if game.appid == int(appid)
        ),
        None
    )

    # Return to the library if the game does not exist.
    if selected is None:
        state.Message = "That game is not in your library."
        return view_Games(state)

    # Find achievements already saved for this game.
    existing = [
        achievement
        for achievement in state.Achievements
        if achievement.Game_name == selected.name
    ]

    # Only retrieve achievements if they have not been loaded.
    if not existing:

        try:
            # Request the achievement information from Steam.
            items = get_achievements_from_backend(selected.appid)

            # Convert the returned information into Achievement objects.
            for item in items:
                state.Achievements.append(
                    Achievement(
                        item.get("name") or "Unnamed achievement",
                        selected.name,
                        "Unspecified",
                        item.get("description", ""),
                        False,
                        item.get("id", ""),
                        item.get("icon", "")
                    )
                )

            # Update the completed game count.
            refresh_completed_game_count(state)

            # Save the newly loaded achievements.
            save_state(state)

        except (
            requests.exceptions.RequestException,
            ValueError,
            KeyError,
            TypeError
        ):
            state.Message = (
                "Could not load achievements from Steam. "
                "Please try again later."
            )

    # Create the selected game's page.
    page = page_start(
        selected.name,
        "Your achievement progress for this game."
    )

    # Calculate the game's completion percentage.
    percentage = game_completion_percentage(
        selected.name,
        state.Achievements
    )

    # Display the game's completion information.
    page.append(
        panel([
            Paragraph(f"Completion: {percentage}%"),

            Button(
                "Edit achievement completion",
                "edit_game_achievements",
                appid=selected.appid
            ),

            Button("Back to my games", "view_Games")
        ], "Game progress")
    )

    # Display every achievement belonging to the selected game.
    for achievement in state.Achievements:

        if achievement.Game_name == selected.name:

            # Determine the displayed completion status.
            if achievement.Completed:
                status = "Completed"
            else:
                status = "Not completed"

            page.append(
                panel([
                    Paragraph(achievement.name),
                    Paragraph(status),
                    Paragraph(
                        achievement.Description
                        or "No description provided."
                    )
                ])
            )

    # Display any messages.
    if state.Message:
        page.append(Paragraph(state.Message))

    return Page(page)

def edit_game_achievements(state: State, appid: int):
    """
    Display a checkbox editing form for one game's achievements.

    Allows the user to select an achievement and update
    whether it has been completed.

    Args:
        state (State): The current website state.
        appid (int): The Steam application ID of the selected game.

    Returns:
        Page: The achievement editing page.
    """

    # Find the selected game.
    selected = next(
        (
            game for game in state.Games
            if game.appid == int(appid)
        ),
        None
    )

    # Return to the library if the game does not exist.
    if selected is None:
        state.Message = "Game not found."
        return view_Games(state)

    # Create the editing page.
    page = page_start(
        "Update Achievements",
        selected.name
    )

    # Create a list of achievement choices for this game.
    choices = []

    for index, achievement in enumerate(state.Achievements):

        if achievement.Game_name == selected.name:
            choices.append(
                (index, achievement.name)
            )

    # Display a message if no achievements have been loaded.
    if not choices:
        page.append(
            panel([
                Paragraph(
                    "No achievements have been loaded for this game yet."
                )
            ])
        )

    else:
        # Create the achievement editing form.
        page.append(
            panel([
                "Choose an achievement",

                SelectBox(
                    "achievement_choice",
                    choices
                ),

                "Check this box if you completed the achievement",

                CheckBox(
                    "completed",
                    False
                ),

                Button(
                    "Save achievement status",
                    "save_achievement",
                    appid=appid
                )
            ], "Achievement progress")
        )

    # Provide a link back to the selected game.
    page.append(
        Button(
            "Back to game",
            "individual_game",
            appid=appid
        )
    )

    if state.Message:
        page.append(Paragraph(state.Message))

    return Page(page)

def save_achievement(
    state: State,
    appid: int,
    achievement_choice: str,
    completed: bool
):
    """
    Save the selected achievement's completion status.

    Finds the selected achievement, checks that it belongs
    to the selected game, updates its completion status,
    and saves the changes to the database.

    Args:
        state (State): The current website state.
        appid (int): The Steam application ID of the game.
        achievement_choice (str): The index of the selected achievement.
        completed (bool): Whether the achievement is completed.

    Returns:
        Page: The updated achievement editing page.
    """

    try:
        # Find the selected game.
        selected_game = next(
            game for game in state.Games
            if game.appid == int(appid)
        )

        # Convert the selected achievement index into an integer.
        index = int(achievement_choice)

        # Retrieve the selected achievement.
        achievement = state.Achievements[index]

        # Make sure the achievement belongs to this game.
        if achievement.Game_name != selected_game.name:
            raise ValueError(
                "Achievement does not belong to this game."
            )

        # Update the achievement completion status.
        achievement.Completed = bool(completed)

        # Recalculate the completed game count.
        refresh_completed_game_count(state)

        # Save the updated information to the database.
        save_state(state)

    except (
        ValueError,
        IndexError,
        StopIteration,
        TypeError
    ):
        state.Message = (
            "Could not update that achievement. "
            "Please select it again."
        )

    # Return to the achievement editing page.
    return edit_game_achievements(state, appid)

def view_Games(state: State):
    """
    Display all games saved in the user's library.

    Sorts the games using the user's selected preference.
    Each game displays its priority and achievement completion
    percentage, along with buttons to open or remove it.

    Args:
        state (State): The current website state.

    Returns:
        Page: The user's game library page.
    """

    # Create a copy so sorting does not unexpectedly
    # rearrange the original state list.
    games = list(state.Games)

    # Sort games according to the selected preference.
    if state.Sort_order == "Highest Priority":
        games.sort(
            key=lambda game: game.priority,
            reverse=True
        )

    elif state.Sort_order == "Lowest Priority":
        games.sort(
            key=lambda game: game.priority
        )

    else:
        games.sort(
            key=lambda game: game.name.lower()
        )

    # Create the page heading.
    page = page_start(
        "My Games",
        "Your saved Steam games."
    )

    # Display a message if the library is empty.
    if not games:
        page.append(
            panel([
                Paragraph("No games yet."),
                Button("Browse Steam", "library")
            ])
        )

    # Display every game in the sorted library.
    for game in games:

        # Calculate the game's completion percentage.
        percentage = game_completion_percentage(
            game.name,
            state.Achievements
        )

        page.append(
            panel([
                Paragraph(game.name),
                Paragraph(f"Priority: {game.priority}/5"),
                Paragraph(f"Completion: {percentage}%"),

                Button(
                    "Open game",
                    "individual_game",
                    appid=game.appid
                ),

                Button(
                    "Remove game",
                    "remove_game",
                    appid=game.appid
                )
            ])
        )

    if state.Message:
        page.append(Paragraph(state.Message))

    return Page(page)

def remove_game(state: State, appid: int):
    """
    Remove a game and its associated achievements from the library.

    Searches for the selected game, removes it from the user's
    library, and removes all achievements associated with it.

    Args:
        state (State): The current website state.
        appid (int): The Steam application ID of the game.

    Returns:
        Page: The updated game library page.
    """

    # Find the selected game.
    selected = next(
        (
            game for game in state.Games
            if game.appid == int(appid)
        ),
        None
    )

    if selected:

        # Remove the selected game from the library.
        state.Games = [
            game for game in state.Games
            if game.appid != int(appid)
        ]

        # Remove all achievements associated with that game.
        state.Achievements = [
            achievement
            for achievement in state.Achievements
            if achievement.Game_name != selected.name
        ]

        # Recalculate the completed game count.
        refresh_completed_game_count(state)

        # Save the updated library.
        save_state(state)

    else:
        state.Message = "Game not found."

    return view_Games(state)

def view_Achievements(state: State):
    """
    Display all achievements saved across the user's games.

    Shows each achievement, its associated game, and
    whether it has been completed.

    Provides editing buttons that allow users to update
    achievements belonging to individual games.

    Args:
        state (State): The current website state.

    Returns:
        Page: The user's achievement overview page.
    """

    # Create the page heading.
    page = page_start(
        "My Achievements",
        "Achievements from the games in your library."
    )

    # Display a message if no achievements exist.
    if not state.Achievements:
        page.append(
            panel([
                Paragraph(
                    "No achievements have been loaded yet. "
                    "Open a game from My Games first."
                )
            ])
        )

    # Track which games have already received an editing button.
    shown_games = set()

    # Display all saved achievements.
    for achievement in state.Achievements:

        # Determine the completion status.
        if achievement.Completed:
            status = "Completed"
        else:
            status = "Not completed"

        page.append(
            panel([
                Paragraph(achievement.name),
                Paragraph(f"Game: {achievement.Game_name}"),
                Paragraph(status)
            ])
        )

        # Add one editing button for each game.
        if achievement.Game_name not in shown_games:

            # Find the game associated with the achievement.
            game = next(
                (
                    saved_game
                    for saved_game in state.Games
                    if saved_game.name == achievement.Game_name
                ),
                None
            )

            if game:

                page.append(
                    Button(
                        f"Edit {game.name} achievements",
                        "edit_game_achievements",
                        appid=game.appid
                    )
                )

                # Prevent duplicate editing buttons.
                shown_games.add(achievement.Game_name)

    # Provide a link back to the game library.
    page.append(
        Button(
            "Return to my games",
            "view_Games"
        )
    )

    if state.Message:
        page.append(Paragraph(state.Message))

    return Page(page)

# Configure the website's title and information.
set_website_title("Achievement Hub")

set_site_information(
    author="Achievement Hub",
    description="A Steam achievement tracking hub.",
    sources=[
        "Steam Store Search API",
        "Steamworks Web API"
    ],
    planning=["planning_document.md"],
    links=[
        "https://github.com/dingos-afk/Achievement-Hub"
    ]
)

# Hide Drafter's debugging information from the website.
hide_debug_information()

# Display the website without the default frame.
set_website_framed(False)

# Start the Drafter application.
start_server(
    State("Player"),
    site_title="Achievement Hub",
    port=8001
)
