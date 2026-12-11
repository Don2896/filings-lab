import json
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from filings_lab.ingest.edgar import extract_risk_factors
from filings_lab.tools import risk_tools

load_dotenv(override=True)
client = anthropic.Anthropic()
MODEL = "claude-sonnet-5-5"

SYSTEM = """You are a research assistant analysing SEC 10-K risk factors for AAPL and MSFT.
Use the tools to answer; never answer from memory.
Before you call any risk "new", search the OLDER filing for its key phrase with search_filing.
If the older filing already mentions it, say it was likely present before and not genuinely new.
Name the filing dates your answer is based on. Be concise."""

TOOLS = risk_tools.TOOLS + [
    {
        "name": "list_filings",
        "description": "List the 10-K filing dates available for a ticker, oldest first. Use this to find dates for other tools.",
        "input_schema": {
            "type": "object",
            "properties": {"ticker": {"type": "string", "description": "Ticker in capitals, e.g. 'AAPL'"}},
            "required": ["ticker"],
        },
    },
    {
        "name": "get_risks",
        "description": "Get the full list of extracted risk factors from one 10-K filing.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string", "description": "Ticker in capitals"},
                "filing_date": {"type": "string", "description": "Filing date from list_filings, e.g. '2025-10-31'"},
            },
            "required": ["ticker", "filing_date"],
        },
    },
    {
        "name": "search_filing",
        "description": (
            "Search the original Item 1A (Risk Factors) text of one 10-K for a phrase. "
            "Returns a short excerpt around the first match, or 'not found'. "
            "Use this to check whether a risk was really present in a filing."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string", "description": "Ticker in capitals"},
                "filing_date": {"type": "string", "description": "Filing date from list_filings"},
                "phrase": {"type": "string", "description": "Short phrase to look for, e.g. 'intellectual property'"},
            },
            "required": ["ticker", "filing_date", "phrase"],
        },
    },
]


def list_filings(ticker: str) -> str:
    files = sorted(Path(f"data/processed/{ticker.upper()}").glob("*.json"))
    if not files:
        return f"No filings for {ticker}. Available: AAPL, MSFT."
    return json.dumps([f.stem for f in files])


def get_risks(ticker: str, filing_date: str) -> str:
    path = Path(f"data/processed/{ticker.upper()}/{filing_date}.json")
    if not path.exists():
        return f"No risks saved for {ticker} on {filing_date}. Use list_filings first."
    return path.read_text(encoding="utf-8")


def search_filing(ticker: str, filing_date: str, phrase: str) -> str:
    path = Path(f"data/raw/{ticker.upper()}/{filing_date}.html")
    if not path.exists():
        return f"No filing saved for {ticker} on {filing_date}. Use list_filings first."
    text = extract_risk_factors(path)
    position = text.lower().find(phrase.lower())
    if position == -1:
        return f"'{phrase}' not found in {ticker}'s {filing_date} Item 1A."
    start = max(0, position - 200)
    return f"Found in {ticker}'s {filing_date} Item 1A: ...{text[start:position + 300]}..."


def run_tool(name: str, tool_input: dict) -> str:
    """Call the function Claude asked for, by name."""
    if name == "get_risk_changes":
        return risk_tools.get_risk_changes(tool_input["ticker"])
    elif name == "list_filings":
        return list_filings(tool_input["ticker"])
    elif name == "get_risks":
        return get_risks(tool_input["ticker"], tool_input["filing_date"])
    elif name == "search_filing":
        return search_filing(tool_input["ticker"], tool_input["filing_date"], tool_input["phrase"])
    return f"Unknown tool: {name}"


def run_agent(question: str, max_steps: int = 8) -> str:
    """Loop: let Claude call tools until it answers or hits the step limit."""
    messages = [{"role": "user", "content": question}]

    for step in range(max_steps):
        response = client.messages.create(
            model=MODEL, max_tokens=2000, system=SYSTEM, tools=TOOLS, messages=messages
        )

        if response.stop_reason != "tool_use":          # Claude has finished
            answer = ""
            for block in response.content:
                if block.type == "text":
                    answer = block.text
            return answer

        messages.append({"role": "assistant", "content": response.content})
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                print(f"step {step + 1}: {block.name}({block.input})")   # transparency
                output = run_tool(block.name, block.input)
                tool_results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})
        messages.append({"role": "user", "content": tool_results})   # all results in one message

    return "Stopped: reached the step limit without a final answer."


if __name__ == "__main__":
    question = "Which of Apple's risks are genuinely new in its latest 10-K? Check before you answer."
    print(run_agent(question))