import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import Agent

from agent.tools import query_sql
from rag.search import search_news

load_dotenv()
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "TRUE"
os.environ["GOOGLE_CLOUD_PROJECT"] = os.environ["GCP_PROJECT"]
os.environ["GOOGLE_CLOUD_LOCATION"] = "global"

PROMPT = (Path(__file__).parent / "prompt.md").read_text(encoding="utf-8")


def build_instruction(context) -> str:
    return f"{PROMPT}\nToday is {date.today().isoformat()}."


root_agent = Agent(
    name="marocpulse",
    model="gemini-3.5-flash",
    description="Answers questions about the Moroccan economy.",
    instruction=build_instruction,
    tools=[query_sql, search_news],
)
