import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from smolagents import LiteLLMModel, ToolCallingAgent, tool

load_dotenv(Path(__file__).resolve().parent / ".env")


@tool
def add_numbers(a: int, b: int) -> int:
    """
    Add two integers and return the sum.

    Args:
        a: The first integer.
        b: The second integer.
    """
    return a + b


model = LiteLLMModel(model_id=sys.argv[1], api_key=os.environ["GROQ_API_KEY"])
agent = ToolCallingAgent(tools=[add_numbers], model=model, max_steps=3)
print("RESULT:", agent.run("Use the add_numbers tool to compute 19 + 23, then give the final answer."))