import json
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv(override=True)
client = anthropic.Anthropic()

SYSTEM = """You compare the risk factors a company reported in two consecutive 10-K filings.
You receive two JSON lists of risks, OLDER and NEWER. Each risk has a category, title and summary.
Return ONLY a JSON object with exactly these keys:
"new": risks in NEWER with no matching risk in OLDER,
"removed": risks in OLDER with no matching risk in NEWER,
"changed": risks in both lists whose substance changed.
Each item in "new" and "removed" has exactly the keys "title" (copied exactly from its list) and "summary" (one sentence).
Each item in "changed" has exactly the keys "title" (copied exactly from NEWER) and "what_changed" (one sentence).
Two risks match if they describe the same underlying risk, even if worded differently.
If a risk in one list was merged into, or split out of, risks in the other list, report it under "changed", not "new" or "removed".
Ignore differences in category labels and minor wording; "changed" means the substance of the risk is different.
Leave out risks that are essentially unchanged. No other text."""


def validate_comparison(result: dict, older: list, newer: list) -> dict:
    """Check the comparison has the right shape and only uses real titles."""
    if not isinstance(result, dict) or set(result.keys()) != {"new", "removed", "changed"}:
        raise ValueError(f"Bad top-level keys: {result}")

    older_titles = {risk["title"] for risk in older}
    newer_titles = {risk["title"] for risk in newer}

    for item in result["new"] + result["removed"]:
        if set(item.keys()) != {"title", "summary"}:
            raise ValueError(f"Bad keys: {item}")
    for item in result["changed"]:
        if set(item.keys()) != {"title", "what_changed"}:
            raise ValueError(f"Bad keys: {item}")

    # Grounding: every title must exist in the list it came from
    if not {i["title"] for i in result["new"]} <= newer_titles:
        raise ValueError("A 'new' title isn't in the NEWER list")
    if not {i["title"] for i in result["removed"]} <= older_titles:
        raise ValueError("A 'removed' title isn't in the OLDER list")
    if not {i["title"] for i in result["changed"]} <= newer_titles:
        raise ValueError("A 'changed' title isn't in the NEWER list")
    return result


def compare_risks(older: list, newer: list) -> dict:
    """Ask Claude which risks are new, removed or changed between two years."""
    content = f"OLDER:\n{json.dumps(older, indent=2)}\n\nNEWER:\n{json.dumps(newer, indent=2)}"
    response = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=4000,
        system=SYSTEM,
        messages=[{"role": "user", "content": content}],
    )
    if response.stop_reason == "max_tokens":
        raise RuntimeError("Response cut off: increase max_tokens")

    raw = ""
    for block in response.content:
        if block.type == "text":    # skip any thinking block; keep the answer
            raw = block.text
    result = json.loads(raw)
    return validate_comparison(result, older, newer)


if __name__ == "__main__":
    for ticker in ["AAPL", "MSFT"]:
        files = sorted(Path(f"data/processed/{ticker}").glob("*.json"))
        old_path, new_path = files[-2], files[-1]
        out_path = Path(f"data/comparisons/{ticker}/{old_path.stem}_to_{new_path.stem}.json")

        if out_path.exists():
            print(f"already compared: {out_path}")
            continue

        older = json.loads(old_path.read_text(encoding="utf-8"))
        newer = json.loads(new_path.read_text(encoding="utf-8"))
        result = compare_risks(older, newer)

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"{ticker}: {len(result['new'])} new, {len(result['removed'])} removed, "
              f"{len(result['changed'])} changed -> {out_path}")