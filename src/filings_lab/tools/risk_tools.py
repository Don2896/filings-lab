from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv(override=True)
client = anthropic.Anthropic()
MODEL = "claude-sonnet-5-5"

TOOLS = [
    {
        "name": "get_risk_changes",
        "description": (
            "Get how a company's 10-K risk factors changed between its two latest annual filings: "
            "risks that are new, removed, or changed in substance. Use this for any question about "
            "what changed in a company's risks. Only AAPL and MSFT are available."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string", "description": "Stock ticker in capitals, e.g. 'AAPL'"}
            },
            "required": ["ticker"],
        },
    }
]


def get_risk_changes(ticker: str) -> str:
    """Return the latest year-over-year comparison for a ticker, as JSON text."""
    files = sorted(Path(f"data/comparisons/{ticker.upper()}").glob("*.json"))
    if not files:
        return f"No comparison available for {ticker}. Available: AAPL, MSFT."
    return files[-1].read_text(encoding="utf-8")


if __name__ == "__main__":
    question = "What new risks did Apple report in its latest 10-K?"
    messages = [{"role": "user", "content": question}]

    # Step 1-2: send the question and tools; Claude decides whether to use one
    response = client.messages.create(model=MODEL, max_tokens=2000, tools=TOOLS, messages=messages)
    print("stop_reason:", response.stop_reason)

    # Step 3: find Claude's tool request and run the function
    tool_block = None
    for block in response.content:
        if block.type == "tool_use":
            tool_block = block
    print("Claude asked for:", tool_block.name, tool_block.input)
    result = get_risk_changes(tool_block.input["ticker"])

    # Step 4: resend the conversation, plus the tool result
    messages.append({"role": "assistant", "content": response.content})
    messages.append({
        "role": "user",
        "content": [{"type": "tool_result", "tool_use_id": tool_block.id, "content": result}],
    })

    # Step 5: Claude answers using the result
    final = client.messages.create(model=MODEL, max_tokens=2000, tools=TOOLS, messages=messages)
    print("stop_reason:", final.stop_reason)
    for block in final.content:
        if block.type == "text":
            print(block.text)