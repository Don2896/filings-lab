# Filings Lab

A data platform that ingests SEC 10-K filings, uses an LLM to extract structured
risk factors, and (in progress) serves an AI research agent on top.

**Status:** in progress. Ingestion and LLM extraction work; tools and agent are next.

## What it does today
1. **Ingest:** looks up a company on SEC EDGAR, finds its latest 10-Ks and downloads them (cached, with SEC-compliant headers and block-page detection).
2. **Extract section:** cleans the HTML and isolates Item 1A (Risk Factors), skipping the table of contents and cross-references.
3. **Extract risks with Claude:** returns a JSON list of risks, each with a category, title and one-sentence summary. Output is parsed and validated (exact keys, allowed categories) before saving, and results are cached so each filing is only sent to Claude once.
4. **Compare years with Claude:** sorts each company's risks into new, removed and changed between its two latest 10-Ks. Every title Claude returns is checked against the original lists, so invented risks are rejected. Note: because each year's risks come from a separate extraction, some differences reflect how the risks were grouped rather than changes in the filing; the prompt reduces this but can't remove it entirely.
5. **Research agent:** answers questions about a company's risks by calling tools in a loop: list filings, get risks, get year-over-year changes, and search the original filing text. Before calling a risk "new", it checks the older filing; in testing it correctly rejected a false "new" risk that came from extraction noise. Capped at 8 steps, and every tool call is printed.

Example output (`data/processed/AAPL/2025-10-31.json`):
```json
{
  "category": "geopolitical",
  "title": "Tariffs and international trade restrictions",
  "summary": "New U.S. tariffs, retaliatory measures and potential Section 232 semiconductor tariffs can raise costs, limit product availability and force costly supply chain restructuring."
}
```

## Architecture
```
EDGAR → ingest/edgar.py → extract/risk_factors.py → data/processed/*.json
                                                  → tools → agent → MCP server (planned)
```

## Setup
```bash
git clone https://github.com/Don2896/filings-lab.git
cd filings-lab
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then add your SEC_USER_AGENT and ANTHROPIC_API_KEY
```

## Usage
```bash
PYTHONPATH=src python -m filings_lab.extract.risk_factors
PYTHONPATH=src python -m filings_lab.extract.compare
PYTHONPATH=src python -m filings_lab.agent.research_agent
```

## Roadmap
- [x] EDGAR ingestion with caching
- [x] Item 1A extraction
- [x] LLM risk extraction with validation
- [x] Year-over-year comparison of risks
- [x] Tests for parsing and validation (pytest)
- [x] Tool use: let Claude call the ingestion functions
- [x] Research agent
- [ ] MCP server
- [ ] Tests, Docker, demo