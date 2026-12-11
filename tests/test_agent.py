from filings_lab.agent.research_agent import list_filings, run_tool


def test_run_tool_rejects_unknown_tool():
    assert run_tool("delete_everything", {}) == "Unknown tool: delete_everything"


def test_list_filings_unknown_ticker_gives_helpful_message():
    assert "Available: AAPL, MSFT" in list_filings("ZZZZ")