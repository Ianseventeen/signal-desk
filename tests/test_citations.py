from signal_desk.citations import price_facts, validate_claims, validate_facts
from signal_desk.evidence import Claim, Evidence

NEWS = Evidence(
    id="N1",
    kind="news",
    source_name="Business Standard",
    text="ITC shares rise 2% after strong Q2 cigarette volumes grew 6.5% year on year",
    url="https://example.com/n1",
)
PRICE = Evidence(
    id="P1",
    kind="price",
    source_name="yfinance",
    text="ITC Limited (ITC.NS) closed at INR 301.20 on 2026-12-10.",
)
EVIDENCE = {e.id: e for e in (NEWS, PRICE)}


def _raw_fact(quote, evidence_id="N1", statement="Cigarette volumes grew 6.5% in Q2."):
    return {"evidence_id": evidence_id, "statement": statement, "quote": quote, "sentiment": "positive"}


# ---- facts (output of the isolated reader) ----

def test_fact_with_verbatim_quote_is_kept_and_gets_an_id():
    facts, rejected = validate_facts([_raw_fact("cigarette volumes grew 6.5%")], EVIDENCE)
    assert [f.id for f in facts] == ["F1"] and not rejected
    assert facts[0].evidence_id == "N1"


def test_fact_quote_matching_ignores_case_whitespace_and_curly_quotes():
    facts, _ = validate_facts([_raw_fact("ITC  shares RISE 2%")], EVIDENCE)
    assert len(facts) == 1


def test_fact_with_invented_quote_is_rejected():
    facts, rejected = validate_facts([_raw_fact("profits doubled to a record high")], EVIDENCE)
    assert not facts and rejected[0][1] == "quote_not_in_source"


def test_fact_pointing_to_unknown_evidence_is_rejected():
    facts, rejected = validate_facts([_raw_fact("ITC shares rise", evidence_id="N99")], EVIDENCE)
    assert not facts and rejected[0][1] == "unknown_evidence"


def test_price_facts_mirror_price_evidence_exactly():
    facts = price_facts([PRICE])
    assert facts[0].id == "P1" and facts[0].quote == PRICE.text


# ---- claims (output of the researcher) ----

def _facts():
    news_facts, _ = validate_facts([_raw_fact("cigarette volumes grew 6.5%")], EVIDENCE)
    return {f.id: f for f in news_facts + price_facts([PRICE])}


def test_valid_claim_passes_and_carries_citations():
    claim = Claim(text="Cigarette volumes grew 6.5% last quarter.", fact_ids=["F1"], stance="positive")
    valid, rejected = validate_claims([claim], _facts(), EVIDENCE)
    assert len(valid) == 1 and not rejected
    fact, ev = valid[0].citations[0]
    assert fact.id == "F1" and ev.id == "N1"


def test_claim_citing_a_fake_fact_is_rejected():
    claim = Claim(text="Volumes grew strongly.", fact_ids=["F42"])
    valid, rejected = validate_claims([claim], _facts(), EVIDENCE)
    assert not valid and rejected[0].rejection_reason == "unknown_fact"


def test_claim_without_citation_is_rejected():
    claim = Claim(text="ITC is a great company.", fact_ids=[])
    valid, rejected = validate_claims([claim], _facts(), EVIDENCE)
    assert not valid and rejected[0].rejection_reason == "no_citation"


def test_claim_with_invented_number_is_rejected():
    claim = Claim(text="Cigarette volumes grew 15% last quarter.", fact_ids=["F1"])
    valid, rejected = validate_claims([claim], _facts(), EVIDENCE)
    assert not valid and rejected[0].rejection_reason == "number_not_in_source"


def test_claim_may_round_a_sourced_number():
    claim = Claim(text="The stock closed near INR 301.", fact_ids=["P1"])
    valid, _ = validate_claims([claim], _facts(), EVIDENCE)
    assert len(valid) == 1


def test_claim_number_must_come_from_the_cited_fact_not_another_one():
    claim = Claim(text="The stock closed at INR 301.20.", fact_ids=["F1"])  # 301.20 is in P1, not F1
    valid, rejected = validate_claims([claim], _facts(), EVIDENCE)
    assert not valid and rejected[0].rejection_reason == "number_not_in_source"
