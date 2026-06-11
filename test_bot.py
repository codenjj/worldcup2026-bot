from bot import MATCHES, matches_by_date, search_by_team

def test_data_loaded():
    assert len(MATCHES) > 0

def test_team_search():
    assert len(search_by_team("Brazil")) > 0
    assert len(search_by_team("BRA")) > 0

def test_date_search():
    assert len(matches_by_date("2026-06-18")) > 0
