"""
Backend Connection Test for Achievement Hub

This module checks whether the deployed Achievement Hub
backend can be reached.

Functions:
- main(): Sends test requests to the backend homepage
  and database endpoint.

This file can be run separately to help identify
backend connection problems.
"""

import requests

# Address of the deployed backend.
BACKEND_URL = "https://achievement-hub-backend.onrender.com"

def main() -> None:
    """
    Test the connection to the Achievement Hub backend.

    Sends GET requests to the backend homepage and saved-data
    endpoint. Prints the response status and a short preview
    of the returned information.

    Returns:
        None: Prints the results directly to the terminal.
    """

    # Test both the health endpoint and database endpoint.
    for path in ["/", "/data"]:

        try:
            # Send a request to the selected endpoint.
            response = requests.get(
                BACKEND_URL + path,
                timeout=20
            )

            # Display the response information.
            print(path, response.status_code, response.text[:300])

        except requests.exceptions.RequestException as error:
            # Display an error if the backend cannot be reached.
            print(path, "Connection failed:", error)

# Run the connection test when this file is executed directly.
if __name__ == "__main__":
    main()
