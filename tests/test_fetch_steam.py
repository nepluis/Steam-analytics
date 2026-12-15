import json
import pathlib

from fetch_steam import (
    parse_app_details,
    parse_players,
    parse_reviews,
    read_games,
    write_jsonl,
)


def test_parse_players():
    payload = {"response": {"player_count":12345,"result":1 }}
    row = parse_players(367520, payload)
    assert row =={"appid": 367520, "player_count": 12345, "api_result":1}

def test_parse_reviews():
    payload = {"response": {"query_summary": {
        "num_reviews":1,
        "review_score": 9,
        "review_score_desc": "Overwhelmingly Positive",
        "total_positive": 146956,
        "total_negative": 3979,
        "total_reviews": 150935,
                            }}}
    row = parse_reviews(504230, payload)
    assert row ["total_reviews"] ==150935
    assert row ["review_score_desc"] =="Overwhelmingly Positive"

def test_parse_app_details_con_descuento():
    payload = {
        "504230": {
            "success": True,
            "data": {
                "name": "Celeste",
                "is_free": False,
                "price_overview": {"currency": "USD", "initial": 1999, "final": 499, "discount_percent": 75},
                "release_date": {"coming_soon": False, "date": "25 Jan, 2018"},
                "genres": [{"id": "1", "description": "Action"}, {"id": "23", "description": "Indie"}],
                "developers": ["Maddy Makes Games Inc."],
                "recommendations": {"total": 90000},
            },
        }
    }
    row = parse_app_details(504230, payload)
    assert row["success"] is True
    assert row["name"] == "Celeste"
    assert row["price_initial_cents"] == 1999
    assert row["price_final_cents"] == 499
    assert row["discount_percent"] == 75
    assert row["genres"] == ["Action", "Indie"]
    assert row["release_date_raw"] == "25 Jan, 2018"


def test_parse_app_details_juego_gratis():
    payload = {"730": {"success": True, "data": {"name": "Counter-Strike 2", "is_free": True}}}
    row = parse_app_details(730, payload)
    assert row["is_free"] is True
    assert row["price_final_cents"] is None
    assert row["genres"] == []


def test_parse_app_details_sin_exito():
    row = parse_app_details(1, {"1": {"success": False}})
    assert row["success"] is False
    assert row["name"] is None

def test_write_jsonl(tmp_path):
    rows = [{"appid": 1, "player_count": 10}, {"appid": 2, "player_count": 20}]
    path = write_jsonl(str(tmp_path), "players", "2026-12-04", "abc123", rows)

    assert path.endswith("players_abc123.jsonl")
    assert "dt=2026-12-04" in path
    lines = pathlib.Path(path).read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0]) == {"appid": 1, "player_count": 10}


def test_read_games():
    seed = pathlib.Path(__file__).parents[1] / "dbt" / "seeds" / "games.csv"
    games = read_games(str(seed))
    assert len(games) > 0
    assert all(g["appid"].isdigit() for g in games)