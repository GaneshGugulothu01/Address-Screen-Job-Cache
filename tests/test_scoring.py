from app.scoring import score_address
from app.seed import planted_addresses


def test_direct_sanction_is_high(seeded_db) -> None:
    address = planted_addresses()["sanctioned_direct"]
    result = score_address(seeded_db, address)
    assert result["risk_score"] >= 50
    assert any(item["kind"] in {"direct_label", "one_hop"} for item in result["reasons"])


def test_mixer_counterparty_is_not_zero(seeded_db) -> None:
    address = planted_addresses()["mixer_counterparty"]
    result = score_address(seeded_db, address)
    assert result["risk_score"] >= 25
    assert any(item["kind"] == "one_hop" and item["tag"] == "mixer" for item in result["reasons"])


def test_clean_exchange_stays_low(seeded_db) -> None:
    address = planted_addresses()["clean_exchange"]
    result = score_address(seeded_db, address)
    assert result["risk_band"] == "low"
    assert result["risk_score"] < 25
