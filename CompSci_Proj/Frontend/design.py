"""
Website Design Components for Achievement Hub

This module contains reusable visual components used
throughout the Achievement Hub website.

Functions:
- navigation(): Creates the navigation links displayed
  on every website page.
- page_start(): Creates the shared navigation and heading
  for a website page.
- panel(): Organizes related content inside a styled panel.

These functions help keep the website's appearance
consistent and reduce repeated code.
"""

from drafter import *

def navigation() -> list:
    """
    Create the navigation links displayed on every page.

    Creates links to the main sections of Achievement Hub,
    allowing users to move between pages.

    Returns:
        list: A list of Drafter components containing the
        website heading and navigation links.
    """

    # Create the website heading and navigation links.
    return [
        Header("ACHIEVEMENT HUB"),

        # Group the navigation links together.
        Div([
            Link("Home", "index"),
            " | ",
            Link("My Profile", "Profile"),
            " | ",
            Link("Settings", "Settings"),
            " | ",
            Link("My Games", "view_Games"),
            " | ",
            Link("Browse Steam", "library"),
            " | ",
            Link("Achievements", "view_Achievements")
        ], Class="navigation")
    ]


def page_start(title: str, subtitle: str = "") -> list:
    """
    Create the shared beginning of a website page.

    Adds the navigation bar, page title, and optional
    subtitle to the beginning of a page.

    Args:
        title (str): The main heading displayed on the page.
        subtitle (str): Additional information displayed
        underneath the heading. Defaults to an empty string.

    Returns:
        list: A list of Drafter components that can be
        extended with the page's remaining content.
    """

    # Begin with the shared navigation components.
    parts = navigation()

    # Add the page title and optional subtitle.
    parts.append(
        Div([
            Header(title, 1),
            Paragraph(subtitle) if subtitle else ""
        ], Class="page-heading")
    )

    return parts

def panel(content: list, heading: str = ""):
    """
    Place related website content inside a styled panel.

    Creates a visual container around related information.
    An optional heading can be included at the top.

    Args:
        content (list): Drafter components or text displayed
        inside the panel.
        heading (str): Optional heading for the panel.

    Returns:
        A Drafter Div component containing the panel content.
    """

    # Create an empty list for the panel's components.
    children = []

    # Add a heading if one was provided.
    if heading:
        children.append(Header(heading, 2))

    # Add the remaining content to the panel.
    children.extend(content)

    # Return the completed panel.
    return Div(children, Class="panel")
