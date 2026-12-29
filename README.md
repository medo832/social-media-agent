# Social Media Agent

Write an idea in a sheet, and it becomes a published post on X. No human step in between.

Facebook Pages are supported in the code but not tested yet.

## Flow

    ideas.xlsx (idea) -> LLM on Groq (post) -> automatic check -> Buffer -> X

Each run handles one idea. A daily schedule makes it one post a day.

## Example

A real run. The idea in the sheet:

> When should an AI agent call a human?

The post it published on X:

> When should an AI know to ask a human?
>
> When it doesn't have enough data, sees ambiguous intent, or a risk of error. Then it should hand off to a person for judgment.

## Post format

A short question that sums up the idea, an empty line, then a short answer. The code checks the question and the length, and asks the LLM again if they are wrong (3 tries at most).

## Status

    empty or new -> publishing -> published
                               -> failed      (the reason is in the error column)

The row is saved as `publishing` before the post is sent, so a crash never publishes the same idea twice.

With `TEST_MODE = True` in `agent.py`, posts reach Buffer as drafts and the status is `buffer_draft`.

## Run

    py -3.11 -m pip install -r requirements.txt
    py -3.11 buffer_client.py
    py -3.11 agent.py

Copy `.env.example` to `.env` and add your Buffer and Groq keys first. Close `ideas.xlsx` in Excel before each run.

## Schedule on Windows

    powershell -ExecutionPolicy Bypass -File schedule.ps1

The output of each scheduled run is saved in `run.log`.

## Next

- Evaluate the quality of the posts
- Move the ideas to Google Sheets and the agent to a server
- Reply to comments
