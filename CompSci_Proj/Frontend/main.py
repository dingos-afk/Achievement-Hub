"""
Main Drafter application for Achievement Hub.

This module defines the website routes, displays the user interface,
communicates with the Achievement Hub FastAPI backend, and saves or
loads the user's profile, game library, settings, and achievements.

The frontend uses Steam game search and achievement information
provided by the backend. It does not call Steam directly.

Functions:
    backend_get: Sends GET requests to the FastAPI backend.
    backend_put: Sends PUT requests to save information to the backend.
    state_payload: Converts Drafter State objects into JSON-compatible data.
    save_state: Saves the current profile and library.
    load_state: Loads saved profile and library information.
    get_achievements_from_backend: Retrieves a game's achievements.
    index: Loads saved information and displays the homepage.
    Home: Builds the homepage content.
    Profile: Displays the profile editing page.
    save_profile: Validates and saves profile information.
    Settings: Displays the settings page.
    save_settings: Saves the selected library sorting option.
    library: Displays the Steam game search page.
    search_games: Searches Steam for games through the backend.
    add_game: Adds a selected game to the user's library.
    individual_game: Displays one game's achievement progress.
    edit_game_achievements: Displays achievement editing controls.
    save_achievement: Saves an achievement's completion status.
    view_Games: Displays and sorts the user's saved games.
    remove_game: Removes a game and its achievements.
    view_Achievements: Displays achievements across all saved games.

The backend URL can be changed if the FastAPI service is hosted elsewhere.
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


# URL for the deployed FastAPI backend.
BACKEND_URL = "https://achievement-hub-backend.onrender.com"

# Maximum number of seconds to wait for a backend response.
REQUEST_TIMEOUT = 20


def backend_get(path: str, params: dict | None = None) -> dict:
    """
    Send a GET request to the Achievement Hub backend.

    Args:
        path: Backend endpoint, such as "/data" or "/games/search".
        params: Optional query parameters sent with the request.

    Returns:
        The JSON response converted into a Python dictionary.

    Raises:
        requests.exceptions.RequestException: If the request fails.
        ValueError: If the response cannot be decoded as JSON.
    """
    url = BACKEND_URL + path
    response = requests.get(
        url,
        params=params,
        timeout=REQUEST_TIMEOUT
    )
    response.raise_for_status()
    return response.json()


def backend_put(path: str, payload: dict) -> dict:
    """
    Send JSON data to the backend using a PUT request.

    Args:
        path: Backend endpoint receiving the information.
        payload: JSON-compatible information to save.

    Returns:
        The backend's JSON response.

    Raises:
        requests.exceptions.RequestException: If the request fails.
        ValueError: If the response cannot be decoded as JSON.
    """
    url = BACKEND_URL + path
    response = requests.put(
        url,
        json=payload,
        timeout=REQUEST_TIMEOUT
    )
    response.raise_for_status()
    return response.json()


def state_payload(state: State) -> dict:
    """
    Convert the current Drafter State into JSON-compatible information.

    Game and Achievement are dataclass instances, so each object is
    converted into a dictionary before it is sent to the backend.

    Args:
        state: Current website state.

    Returns:
        A dictionary containing the profile, games, settings,
        and achievements.
    """
    games = []

    for game in state.Games:
        games.append({
            "name": game.name,
            "appid": game.appid,
            "image": game.image,
            "priority": game.priority
        })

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
    Save the current profile, game library, and achievements.

    Args:
        state: Current website state. Its information is serialized
            and sent to the backend's /data endpoint.

    Returns:
        None. Updates state.Message with the result of the save.
    """
    payload = state_payload(state)

    try:
        backend_put("/data", payload)
        state.Message = "Your changes have been saved."
    except requests.exceptions.RequestException:
        state.Message = (
            "Could not save your information. "
            "Check the backend connection and try again."
        )


def load_state(state: State) -> State:
    """
    Load the saved profile, games, settings, and achievements.

    The backend returns dictionaries. This function rebuilds the
    Game and Achievement dataclass instances used by Drafter.

    Args:
        state: Current website state to update.

    Returns:
        The updated state. If loading fails, the original state is
        retained and an error message is displayed.
    """
    try:
        data = backend_get("/data")

        state.Username = data.get("username") or state.Username
        state.Profile_description = data.get("profile_description", "")
        state.Consoles_played = data.get("consoles_played", [])
        state.Sort_order = data.get("sort_order", "Highest Priority")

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

        refresh_completed_game_count(state)

    except (
        requests.exceptions.RequestException,
        ValueError,
        KeyError,
        TypeError
    ):
        state.Message = (
            "Saved data could not be loaded. "
            "Check the backend connection."
        )

    return state


def get_achievements_from_backend(appid: int) -> list[dict]:
    """
    Retrieve achievement definitions for a Steam game.

    Args:
        appid: Steam application ID for the selected game.

    Returns:
        A list of achievement dictionaries returned by the backend.

    Raises:
        requests.exceptions.RequestException: If the backend request fails.
        ValueError: If the response cannot be decoded as JSON.
    """
    data = backend_get(f"/games/{appid}/achievements")
    return data.get("achievements", [])


@route
def index(state: State) -> Page:
    """
    Display the website's homepage and load saved information.

    This is the default route opened when someone visits the website.

    Args:
        state: Current Drafter state.

    Returns:
        The homepage as a Drafter Page.
    """
    load_state(state)
    return Home(state)


def Home(state: State):
    """
    Build the Achievement Hub homepage.

    Shows the username, library size, completed-game count, and
    recently added games. This is a helper used by the index route,
    not a separate website route.

    Args:
        state: Current website state.

    Returns:
        The homepage as a Drafter Page.
    """
    refresh_completed_game_count(state)

    page = page_start(
        "Welcome to Achievement Hub",
        "Track your Steam game achievements in one place."
    )

    page.append(
        panel([
            Paragraph(f"Welcome, {state.Username}!"),
            Paragraph(f"Games in your library: {len(state.Games)}"),
            Paragraph(
                f"Fully completed games: {state.Total_completed_games}"
            ),
            Button("Browse Steam games", "library"),
            Button("View my games", "view_Games"),
            Button("View achievements", "view_Achievements")
        ], "Your hub")
    )

    recent = []

    # Show up to four games that were most recently added.
    for game in state.Games[-4:]:
        percentage = game_completion_percentage(
            game.name,
            state.Achievements
        )

        recent.append(
            Paragraph(f"{game.name} — {percentage}% complete")
        )

    if not recent:
        recent = [
            Paragraph(
                "Your library is empty. "
                "Browse Steam to add your first game."
            )
        ]

    page.append(panel(recent, "Recently added"))

    if state.Message:
        page.append(Paragraph(state.Message))

    return Page(state, page)


@route
def Profile(state: State):
    """
    Display the user's profile editing page.

    Args:
        state: Current website state.

    Returns:
        A page containing the username, description, and console fields.
    """
    page = page_start(
        "My Profile",
        "Update the information displayed in your hub."
    )

    page.append(
        panel([
            "Username",
            TextBox("username", state.Username),
            "Profile description",
            TextArea("description", state.Profile_description),
            "Consoles (separate with commas)",
            TextBox("consoles", ", ".join(state.Consoles_played)),
            Button("Save profile", "save_profile")
        ], "Profile details")
    )

    if state.Message:
        page.append(Paragraph(state.Message))

    return Page(state, page)


@route
def save_profile(
    state: State,
    username: str,
    description: str,
    consoles: str
):
    """
    Validate and save the user's profile information.

    Args:
        state: Current website state.
        username: Username entered in the profile form.
        description: Profile description entered by the user.
        consoles: Comma-separated list of consoles.

    Returns:
        The updated profile page.
    """
    username = (username or "").strip()

    if not username:
        state.Message = "Please enter a username."
        return Profile(state)

    if len(username) > 30:
        state.Message = "Your username must be 30 characters or fewer."
        return Profile(state)

    state.Username = username
    state.Profile_description = (description or "").strip()[:500]

    state.Consoles_played = [
        console.strip()
        for console in (consoles or "").split(",")
        if console.strip()
    ]

    save_state(state)
    return Profile(state)


@route
def Settings(state: State):
    """
    Display the website settings page.

    Args:
        state: Current website state.

    Returns:
        A page containing the library sorting preference.
    """
    page = page_start(
        "Settings",
        "Choose how your saved games are organized."
    )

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

    if state.Message:
        page.append(Paragraph(state.Message))

    return Page(state, page)


@route
def save_settings(state: State, sort_order: str):
    """
    Validate and save the selected game sorting preference.

    Args:
        state: Current website state.
        sort_order: Selected sorting option.

    Returns:
        The updated settings page.
    """
    allowed_orders = [
        "Highest Priority",
        "Lowest Priority",
        "Alphabetical"
    ]

    if sort_order not in allowed_orders:
        state.Message = "Please choose a valid sorting option."
        return Settings(state)

    state.Sort_order = sort_order
    save_state(state)

    return Settings(state)


@route
def library(state: State) -> Page:
    """
    Display the Steam game search page.

    Allows users to search Steam and add selected games
    to their personal game library.

    Args:
        state: Current website state.

    Returns:
        A page containing the search form and search results.
    """

    page = page_start(
        "Browse Steam",
        "Search Steam's store and add games to your library."
    )

    # Create the Steam search form.
    page.append(
        panel([
            "Game name",
            TextBox("search_name", ""),
            "Library priority (1 = low, 5 = high)",
            SelectBox("priority", [5, 4, 3, 2, 1]),
            Button("Search Steam", "search_games")
        ], "Find a game")
    )

    # Display messages about searching or adding games.
    if state.Message:
        page.append(Paragraph(state.Message))

    # Display every game returned by the Steam search.
    for game in state.Search_results:

        game_name = game.get("name", "Unknown game")
        game_appid = game.get("appid")
        game_image = game.get("image", "")

        # Display the game and its Add button.
        page.append(
            panel([
                Paragraph(game_name),

                Button(
                    "Add to my games",
                    "add_game",
                    appid=game_appid,
                    game_name=game_name,
                    priority=state.Search_priority
                )
            ], game_name)
        )

    # Return the page while preserving application state.
    return Page(state, page)
@route
def search_games(
    state: State,
    search_name: str = "",
    priority: int = 3
) -> Page:
    """
    Search Steam for games matching the entered name.

    The frontend sends the search term to the FastAPI backend.
    The backend performs the Steam Store search and returns results.

    Args:
        state: Current website state.
        search_name: Game title or partial title to search for.
        priority: Priority to assign if a result is added.

    Returns:
        The Steam search page with results or an error message.
    """

    # Remove unnecessary spaces from the search.
    name = (search_name or "").strip()

    # Make sure the user entered a search term.
    if not name:
        state.Message = "Enter a game name before searching."
        return library(state)

    # Limit the search length.
    if len(name) > 100:
        state.Message = "Please keep the search under 100 characters."
        return library(state)

    try:
        # Request matching games from the backend.
        data = backend_get("/games/search", {"name": name})

        # Store the returned games in the application state.
        state.Search_results = data.get("games", [])

        # Keep priority between 1 and 5.
        state.Search_priority = max(1, min(5, int(priority)))

        # Display the appropriate search message.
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
        # Clear results if the backend request fails.
        state.Search_results = []
        state.Message = (
            "Steam search is temporarily unavailable. "
            "Please try again."
        )

    # Return the updated library page and preserve state.
    return library(state)


@route
def add_game(
    state: State,
    appid: int,
    game_name: str,
    priority: int = 3
) -> Page:
    """
    Add a selected Steam game to the user's library.

    Args:
        state: Current website state.
        appid: Steam application ID.
        game_name: Name of the selected game.
        priority: Priority assigned to the game.

    Returns:
        The updated library page.
    """

    # Create a Game object from the selected Steam result.
    new_game = Game(
        name=game_name,
        appid=int(appid),
        priority=int(priority)
    )

    # Add the game to the user's library.
    added = add_game_to_library(state, new_game)

    if added:
        state.Message = f"{game_name} was added to your games!"
    else:
        state.Message = f"{game_name} is already in your library."

    # Save the updated state.
    save_state(state)

    return library(state)

@route
def individual_game(state: State, appid: int):
    """
    Display one game's information and achievement progress.

    If achievement definitions have not been loaded for this game,
    they are requested from the backend and saved in the user's data.

    Args:
        state: Current website state.
        appid: Steam application ID of the selected game.

    Returns:
        A page showing the selected game's progress and achievements.
    """
    selected = next(
        (game for game in state.Games if game.appid == int(appid)),
        None
    )

    if selected is None:
        state.Message = "That game is not in your library."
        return view_Games(state)

    existing = [
        achievement
        for achievement in state.Achievements
        if achievement.Game_name == selected.name
    ]

    # Retrieve achievements only when this game's list is not already saved.
    if not existing:
        try:
            items = get_achievements_from_backend(selected.appid)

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

            refresh_completed_game_count(state)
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

    page = page_start(
        selected.name,
        "Your achievement progress for this game."
    )

    percentage = game_completion_percentage(
        selected.name,
        state.Achievements
    )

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

    for achievement in state.Achievements:
        if achievement.Game_name == selected.name:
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

    if state.Message:
        page.append(Paragraph(state.Message))

    return Page(state, page)


@route
def edit_game_achievements(state: State, appid: int):
    """
    Display controls for updating a game's achievement completion.

    The user selects an achievement, checks whether it is completed,
    and submits the form to save the selected status.

    Args:
        state: Current website state.
        appid: Steam application ID of the selected game.

    Returns:
        A page containing the achievement selection and checkbox.
    """
    selected = next(
        (game for game in state.Games if game.appid == int(appid)),
        None
    )

    if selected is None:
        state.Message = "Game not found."
        return view_Games(state)

    page = page_start("Update Achievements", selected.name)
    choices = []

    # Store each achievement's position and display name for the selector.
    for index, achievement in enumerate(state.Achievements):
        if achievement.Game_name == selected.name:
            choices.append((index, achievement.name))

    if not choices:
        page.append(
            panel([
                Paragraph(
                    "No achievements have been loaded for this game yet."
                )
            ])
        )
    else:
        page.append(
            panel([
                "Choose an achievement",
                SelectBox("achievement_choice", choices),
                "Check this box if you completed the achievement",
                CheckBox("completed", False),
                Button(
                    "Save achievement status",
                    "save_achievement",
                    appid=appid
                )
            ], "Achievement progress")
        )

    page.append(
        Button(
            "Back to game",
            "individual_game",
            appid=appid
        )
    )

    if state.Message:
        page.append(Paragraph(state.Message))

    return Page(state, page)


@route
def save_achievement(
    state: State,
    appid: int,
    achievement_choice: str,
    completed: bool
):
    """
    Save the completion status of one selected achievement.

    Checks that the selected achievement exists and belongs to the
    selected game before changing its completion status.

    Args:
        state: Current website state.
        appid: Steam application ID of the game.
        achievement_choice: Index of the selected achievement.
        completed: True if the checkbox was checked; otherwise False.

    Returns:
        The achievement editing page with an updated status message.
    """
    try:
        selected_game = next(
            game for game in state.Games
            if game.appid == int(appid)
        )

        index = int(achievement_choice)
        achievement = state.Achievements[index]

        if achievement.Game_name != selected_game.name:
            raise ValueError("Achievement does not belong to this game.")

        achievement.Completed = bool(completed)
        refresh_completed_game_count(state)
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

    return edit_game_achievements(state, appid)


@route
def view_Games(state: State):
    """
    Display all games saved in the user's library.

    Games are sorted according to the preference saved in Settings.
    Each game displays its priority, completion percentage, and
    controls to open or remove it.

    Args:
        state: Current website state.

    Returns:
        The user's sorted game library page.
    """
    games = list(state.Games)

    if state.Sort_order == "Highest Priority":
        games.sort(key=lambda game: game.priority, reverse=True)

    elif state.Sort_order == "Lowest Priority":
        games.sort(key=lambda game: game.priority)

    else:
        games.sort(key=lambda game: game.name.lower())

    page = page_start("My Games", "Your saved Steam games.")

    if not games:
        page.append(
            panel([
                Paragraph("No games yet."),
                Button("Browse Steam", "library")
            ])
        )

    for game in games:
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

    return Page(state, page)


@route
def remove_game(state: State, appid: int):
    """
    Remove a game and its associated achievements.

    Args:
        state: Current website state.
        appid: Steam application ID of the game to remove.

    Returns:
        The updated game library page.
    """
    selected = next(
        (game for game in state.Games if game.appid == int(appid)),
        None
    )

    if selected:
        state.Games = [
            game for game in state.Games
            if game.appid != int(appid)
        ]

        state.Achievements = [
            achievement
            for achievement in state.Achievements
            if achievement.Game_name != selected.name
        ]

        refresh_completed_game_count(state)
        save_state(state)

    else:
        state.Message = "Game not found."

    return view_Games(state)


@route
def view_Achievements(state: State):
    """
    Display all achievements saved across the user's games.

    Shows each achievement's game and completion status. One editing
    button is displayed for each game that has saved achievements.

    Args:
        state: Current website state.

    Returns:
        The achievement overview page.
    """
    page = page_start(
        "My Achievements",
        "Achievements from the games in your library."
    )

    if not state.Achievements:
        page.append(
            panel([
                Paragraph(
                    "No achievements have been loaded yet. "
                    "Open a game from My Games first."
                )
            ])
        )

    shown_games = set()

    for achievement in state.Achievements:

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

        # Add only one editing button for each game.
        if achievement.Game_name not in shown_games:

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

                shown_games.add(achievement.Game_name)

    page.append(
        Button("Return to my games", "view_Games")
    )

    if state.Message:
        page.append(Paragraph(state.Message))

    return Page(state, page)


# Set the title shown for the website.
set_website_title("Achievement Hub")

# Provide the project information used by Drafter.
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

# Hide debugging details from the published website.
hide_debug_information()

# Display the website without Drafter's default frame.
set_website_framed(False)

# Start the Drafter application with the initial user state.
start_server(
    State("Player"),
    site_title="Achievement Hub",
    port=8001
)
