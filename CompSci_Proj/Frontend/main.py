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

    Args:
        state: Current website state.

    Returns:
        A page containing the search form and search results.
    """

    page = page_start(
        "Browse Steam",
        "Search Steam's store and add games to your library."
    )

    # Display the Steam search form.
    page.append(
        panel([
            "Game name",
            TextBox("search_name", ""),
            "Library priority (1 = low, 5 = high)",
            SelectBox("priority", [5, 4, 3, 2, 1]),
            Button("Search Steam", "search_games")
        ], "Find a game")
    )

    # Display messages to the user.
    if state.Message:
        page.append(Paragraph(state.Message))

        # Display each game returned by Steam.
    for index, game in enumerate(state.Search_results):

        game_name = game.get("name", "Unknown game")

        page.append(
            panel([
                Paragraph(game_name),

                Button(
                    "Add to my games",
                    "add_game",
                    {"game_index": index}
                )
            ], game_name)
        )
        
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
    game_index: int,
    priority: int = 3
) -> Page:
    """
    Add a selected Steam search result to the user's library.

    Args:
        state: Current website state.
        game_index: Position of the selected game in search results.
        priority: Priority assigned to the game.

    Returns:
        The updated library page.
    """

    # Make sure the selected result exists.
    if game_index < 0 or game_index >= len(state.Search_results):
        state.Message = "Unable to find the selected game."
        return library(state)

    # Retrieve the selected Steam game.
    selected_game = state.Search_results[game_index]

    # Create a Game object.
    new_game = Game(
        name=selected_game["name"],
        appid=int(selected_game["appid"]),
        image=selected_game.get("image", ""),
        priority=int(priority)
    )

    # Add the game to the user's library.
    added = add_game_to_library(state, new_game)

    if added:
        state.Message = f"{new_game.name} was added successfully!"
    else:
        state.Message = f"{new_game.name} is already in your library."

    # Save the updated data.
    save_state(state)

    return view_Games(state)

@route
def individual_game(state: State, appid: int) -> Page:
    """
    Display information and achievements for one selected game.

    Retrieves achievement definitions from the Steam backend
    when they have not already been loaded.

    Args:
        state: Current website state.
        appid: Steam application ID of the selected game.

    Returns:
        A page displaying the selected game's information
        and achievements.
    """

    page = page_start(
        "Game Details",
        "View your progress and achievements."
    )

    # Find the selected game in the user's library.
    selected_game = None

    for game in state.Games:
        if game.appid == appid:
            selected_game = game
            break

    # Return to the library if the game cannot be found.
    if selected_game is None:
        state.Message = "Game not found in your library."
        return view_Games(state)

    # Find achievements that are already stored.
    existing_achievements = [
        achievement
        for achievement in state.Achievements
        if achievement.Game_name == selected_game.name
    ]

    # Load achievements from Steam if they are not stored.
    if not existing_achievements:
        try:
            data = backend_get(
                f"/games/{selected_game.appid}/achievements"
            )

            steam_achievements = data.get("achievements", [])

            # Convert each Steam result into an Achievement object.
            for item in steam_achievements:

                # Get the internal Steam achievement identifier.
                steam_name = (
                    item.get("name")
                    or item.get("apiname")
                    or item.get("api_name")
                    or ""
                )

                # Get the achievement's readable title.
                display_name = (
                    item.get("displayName")
                    or item.get("display_name")
                    or item.get("localized_name")
                    or item.get("title")
                    or steam_name
                    or "Unnamed Achievement"
                )

                # Get the achievement description.
                description = (
                    item.get("description")
                    or item.get("Description")
                    or ""
                )

                # Get the achievement icon.
                icon = (
                    item.get("icon")
                    or item.get("icon_url")
                    or ""
                )

                # Create and store the achievement.
                new_achievement = Achievement(
                    name=display_name,
                    Game_name=selected_game.name,
                    achievement_type="Steam",
                    Description=description,
                    Completed=False,
                    steam_name=steam_name,
                    icon=icon
                )

                state.Achievements.append(new_achievement)

            # Save the newly retrieved achievements.
            save_state(state)

            if not steam_achievements:
                state.Message = (
                    "No achievements were returned for this game."
                )

        except (
            requests.exceptions.RequestException,
            ValueError,
            TypeError
        ):
            state.Message = (
                "Unable to load achievements from Steam. "
                "Please try again."
            )

    # Calculate the game's completion percentage.
    percentage = game_completion_percentage(
        selected_game.name,
        state.Achievements
    )

    # Display the selected game's information.
    page.append(
        panel([
            Paragraph(selected_game.name),
            Paragraph(f"Steam App ID: {selected_game.appid}"),
            Paragraph(f"Priority: {selected_game.priority}"),
            Paragraph(f"Completion: {percentage}%")
        ], "Game Information")
    )

    # Collect achievements belonging to this game.
    game_achievements = []

    for achievement in state.Achievements:
        if achievement.Game_name == selected_game.name:

            status = (
                "Completed"
                if achievement.Completed
                else "Not completed"
            )

            # Display the title, description, and completion status.
            game_achievements.append(
                panel([
                    Paragraph(achievement.name),
                    Paragraph(achievement.Description),
                    Paragraph(f"Status: {status}")
                ], "Achievement")
            )

    # Display the achievements or an appropriate message.
    if game_achievements:
        page.append(
            panel(game_achievements, "Achievements")
        )
    else:
        page.append(
            Paragraph("No achievements are currently available.")
        )

    if state.Message:
        page.append(Paragraph(state.Message))

    page.append(
        Button("Back to My Games", "view_Games")
    )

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
def view_Games(state: State) -> Page:
    """
    Display all games saved in the user's library.

    Args:
        state: Current website state.

    Returns:
        A page displaying the user's saved games.
    """

    page = page_start(
        "My Games",
        "View and manage your Steam game library."
    )

    # Display a message if one exists.
    if state.Message:
        page.append(Paragraph(state.Message))

    # Tell the user when their library is empty.
    if not state.Games:
        page.append(
            Paragraph(
                "Your library is empty. Visit Browse Steam to add games."
            )
        )

    # Display every game in the user's library.
    for game in state.Games:
        percentage = game_completion_percentage(
            game.name,
            state.Achievements
        )

        page.append(
            panel([
                Paragraph(game.name),
                Paragraph(f"Priority: {game.priority}"),
                Paragraph(f"Completion: {percentage}%"),

                Button(
                    "Open game",
                    "individual_game",
                    {"appid": game.appid}
                ),

                Button(
                    "Remove game",
                    "remove_game",
                    {"appid": game.appid}
                )
            ], game.name)
        )

    page.append(
        Button("Browse Steam games", "library")
    )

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
