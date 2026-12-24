from app.api.v1.assets import escape_like


def test_escape_like_treats_wildcards_as_literals():
    assert escape_like("100%") == r"100\%"
    assert escape_like("BRK_B") == r"BRK\_B"
    assert escape_like(r"a\b") == r"a\\b"
    assert escape_like("AAPL") == "AAPL"
