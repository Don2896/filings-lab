import pytest

from filings_lab.ingest.edgar import extract_risk_factors

FAKE_10K = """
<html><body>
<p>Table of Contents</p>
<p>Item 1A. Risk Factors</p>
<p>Item 1B. Unresolved Staff Comments</p>
<p>Item 1. Business</p>
<p>We sell phones. See Item 1A for risks.</p>
<p>ITEM 1A. RISK FACTORS</p>
<p>Supply chains may fail.</p>
<p>Competition is intense.</p>
<p>Item 1B. Unresolved Staff Comments</p>
<p>None.</p>
</body></html>
"""


def test_extract_risk_factors_skips_table_of_contents(tmp_path):
    html_path = tmp_path / "fake_10k.html"              # a file path inside the temp folder
    html_path.write_text(FAKE_10K, encoding="utf-8")    # save the fake 10-K there

    text = extract_risk_factors(html_path)

    assert text.startswith("ITEM 1A. RISK FACTORS")     # picked the real heading, not the contents entry
    assert "Supply chains may fail." in text            # includes the section's content
    assert "Unresolved Staff Comments" not in text      # stopped before Item 1B


def test_extract_risk_factors_raises_when_missing(tmp_path):
    html_path = tmp_path / "no_risks.html"
    html_path.write_text("<p>No risk section here.</p>", encoding="utf-8")

    with pytest.raises(ValueError):                     # your "Could not find Item 1A" error
        extract_risk_factors(html_path)