"""Social media agent.

Each run takes the next new idea from ideas.xlsx, asks the LLM to write
the post, and publishes it through Buffer. No human step.
"""
import os
import sys

from dotenv import load_dotenv
from groq import Groq
from openpyxl import load_workbook

from buffer_client import ask_buffer, get_channels

SHEET_FILE = "ideas.xlsx"
MODEL = "openai/gpt-oss-120b"

# False: posts go live right away.
# True: posts reach Buffer as drafts and nobody sees them.
TEST_MODE = False

# Column numbers in the sheet.
IDEA, PLATFORM, STATUS, POST, POST_ID, ERROR = 2, 3, 4, 5, 6, 7

# Buffer still calls X by its old name.
BUFFER_NAMES = {"x": "twitter", "facebook": "facebook"}

PROMPT = """Turn this idea into one {platform} post in English:
{idea}

Format:
- First line: a short question that sums up the idea, 10 words at most.
- Then an empty line.
- Then the answer, in 2 or 3 short sentences.

Rules:
- Less than 250 characters in total.
- Use simple, natural words. No hashtags.
- Do not invent numbers or facts that are not in the idea.
- Return only the post, with no introduction or explanation."""

CREATE_POST = """
mutation CreatePost($input: CreatePostInput!) {
  createPost(input: $input) {
    ... on PostActionSuccess { post { id } }
    ... on MutationError { message }
  }
}
"""


def open_sheet():
    """Open the Excel file, and stop early if Excel is holding it."""
    workbook = load_workbook(SHEET_FILE)
    try:
        workbook.save(SHEET_FILE)
    except PermissionError:
        raise SystemExit("Close ideas.xlsx in Excel, then run again.")
    return workbook, workbook["ideas"]


def is_valid(post):
    """Check that the post starts with a question and fits on X."""
    first_line = post.split("\n")[0].strip()
    return first_line.endswith("?") and "\n" in post and len(post) <= 280


def write_post(idea, platform):
    """Ask the LLM to turn one idea into one post. Try 3 times at most."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise SystemExit("GROQ_API_KEY is empty. Put your key in the .env file.")

    client = Groq(api_key=api_key)
    prompt = PROMPT.format(idea=idea, platform=platform)
    for attempt in range(3):
        answer = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
        )
        post = answer.choices[0].message.content.strip()
        if is_valid(post):
            return post
    raise ValueError("The LLM did not write a valid post in 3 tries")


def find_channel_id(platform):
    """Return the Buffer id of the X or Facebook account."""
    for channel in get_channels():
        if channel["service"] == BUFFER_NAMES[platform]:
            return channel["id"]
    raise ValueError(f"No {platform} account is connected to Buffer")


def send_to_buffer(text, platform):
    """Send one post to Buffer and return its id."""
    post = {
        "text": text,
        "channelId": find_channel_id(platform),
        "schedulingType": "automatic",
        "mode": "shareNow",
        "saveToDraft": TEST_MODE,
    }
    if platform == "facebook":
        post["metadata"] = {"facebook": {"type": "post"}}

    result = ask_buffer(CREATE_POST, {"input": post})["createPost"]
    if "post" not in result:
        raise ValueError(result.get("message", "Buffer did not accept the post"))
    return result["post"]["id"]


def find_new_row(sheet):
    """Return the first idea that is "new" or has no status yet, or None."""
    for row in range(2, sheet.max_row + 1):
        if sheet.cell(row, IDEA).value and sheet.cell(row, STATUS).value in ("new", None):
            return row
    return None


def publish_next_idea():
    """Take one idea from the sheet all the way to a published post."""
    workbook, sheet = open_sheet()
    row = find_new_row(sheet)
    if row is None:
        print("No new ideas in the sheet.")
        return

    idea = sheet.cell(row, IDEA).value
    platform = sheet.cell(row, PLATFORM).value or "x"
    sheet.cell(row, PLATFORM).value = platform
    print(f"Idea: {idea}\n")
    try:
        post = write_post(idea, platform)
        print(f"Post:\n{post}\n")
        sheet.cell(row, POST).value = post
        # Save "publishing" before sending. If anything breaks after the post
        # goes live, the next run will not publish the same idea again.
        sheet.cell(row, STATUS).value = "publishing"
        workbook.save(SHEET_FILE)
        sheet.cell(row, POST_ID).value = send_to_buffer(post, platform)
        sheet.cell(row, STATUS).value = "buffer_draft" if TEST_MODE else "published"
        sheet.cell(row, ERROR).value = None
        print(f"Done: sent to {platform} through Buffer")
    except Exception as error:
        sheet.cell(row, STATUS).value = "failed"
        sheet.cell(row, ERROR).value = str(error)
        print(f"Failed: {error}")
    workbook.save(SHEET_FILE)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv()
    publish_next_idea()
