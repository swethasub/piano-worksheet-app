# LLM Router - turns a free-form student message into a structured tool plan.
# The LLM only decides WHAT to do. Piano tools do the actual work.

import json
import os
import re

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

# Load OPENAI_API_KEY from the .env file in the project root
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

ALLOWED_TOOLS = {"generate_treble_clef", "generate_bass_clef", "generate_mixed_clef"}
DEFAULT_NUM_PROBLEMS = 10

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# The prompt is built from a list of lines, so no multi-line string quoting is needed
SYSTEM_PROMPT = "\n".join([
    "You are the request router for a piano worksheet app.",
    "Read the request and choose exactly one tool.",
    "",
    "Tools:",
    '- answer_piano_question: arguments {"question": the student question}; use for questions about piano, clefs, or music theory',
    '- generate_treble_clef: arguments {"num_problems": integer from 1 to 20}',
    '- generate_bass_clef: arguments {"num_problems": integer from 1 to 20}',
    '- generate_mixed_clef: arguments {"num_problems": integer from 1 to 20}',
    '- none: use for anything that is not a worksheet request; arguments {"reply": short friendly answer}',
    "",
    "If the user does not give a number, use 10 for num_problems.",
    "Respond ONLY with JSON in this form, with no other text and no markdown:",
    '{"tool": "<tool name>", "arguments": {...}}',
])


def _extract_json(text):
    """Pull a JSON object out of the reply, even if it was wrapped in code fences."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    return json.loads(text)


def route_request(message):
    """Ask the LLM which tool fits the message. Always returns {"tool": ..., "arguments": {...}}."""
    response = llm.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=message),
    ])

    try:
        plan = _extract_json(response.content)
    except (json.JSONDecodeError, TypeError):
        return {
            "tool": "none",
            "arguments": {"reply": "Sorry, I didn't understand. Try 'generate 8 bass clef problems'."},
        }

    # Light cleanup only. Flask does the strict validation.
    tool = plan.get("tool", "none")
    args = plan.get("arguments", {}) or {}

    if tool in ALLOWED_TOOLS:
        try:
            num = int(args.get("num_problems", DEFAULT_NUM_PROBLEMS))
        except (TypeError, ValueError):
            num = DEFAULT_NUM_PROBLEMS
        args = {"num_problems": max(1, min(num, 20))}

    return {"tool": tool, "arguments": args}

