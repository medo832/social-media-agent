"""Talk to the Buffer API.

Run this file directly to print every connected channel and its id.
"""
import os

import requests
from dotenv import load_dotenv

URL = "https://api.buffer.com"

ORGANIZATIONS_QUERY = """
query {
  account {
    organizations { id name }
  }
}
"""

CHANNELS_QUERY = """
query GetChannels($org: OrganizationId!) {
  channels(input: { organizationId: $org }) { id name service }
}
"""


def ask_buffer(query, variables=None):
    """Send one GraphQL query to Buffer and return its data."""
    api_key = os.getenv("BUFFER_API_KEY")
    if not api_key:
        raise SystemExit("BUFFER_API_KEY is empty. Put your key in the .env file.")

    headers = {"Authorization": f"Bearer {api_key}"}

    response = requests.post(URL, headers=headers, json={"query": query, "variables": variables}, timeout=30)

    if not response.ok:
        raise RuntimeError(f"Buffer refused the request: {response.status_code} {response.text}")

    result = response.json()
    # GraphQL can return status 200 and still contain an error, so check for it.
    if result.get("errors"):
        raise RuntimeError(f"Buffer returned an error: {result['errors']}")
    return result["data"]


def get_channels():
    """Return every channel connected to the Buffer account."""
    all_channels = []
    organizations = ask_buffer(ORGANIZATIONS_QUERY)["account"]["organizations"]
    for organization in organizations:
        data = ask_buffer(CHANNELS_QUERY, {"org": organization["id"]})
        all_channels.extend(data["channels"])
    return all_channels


def main():
    load_dotenv()
    for channel in get_channels():
        print(channel["service"], "|", channel["name"], "|", channel["id"])


if __name__ == "__main__":
    main()
