import json
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

PLAYERS_URL = "https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/"
DETAILS_URL = "https://store.steampowered.com/api/appdetails"
REVIEWS_URL = "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/"

def parse_players(appid, payload):
    resp = payload.get("response",{})
    return {
        "appid":appid,
        "player_count": resp.get("player_count"),
        "api_result": resp.get("result"),
    }

def parse_reviews(appid,payload):
    resp = payload.get("response",{})
    summary = resp.get("query_summary",{})
    return {
        "appid": appid,
        "review_score": summary.get("review_score"),
        "review_score_desc": summary.get("review_score_desc"),
        "total_positive": summary.get("total_positive"),
        "total_negative": summary.get("total_negative"),
        "total_reviews": summary.get("total_reviews"),
    }

def parse_app_details(appid, payload):
    entry = payload.get(str(appid), {})
    data = entry.get("data") or {}
    price = data.get("price_overview") or {}
    release = data.get("release_date") or {}
    return {
        "appid": appid,
        "success": bool(entry.get("success")),
        "name": data.get("name"),
        "is_free": data.get("is_free"),
        "currency": price.get("currency"),
        "price_initial_cents": price.get("initial"),
        "price_final_cents": price.get("final"),
        "discount_percent": price.get("discount_percent"),
        "release_date_raw": release.get("date"),
        "coming_soon": release.get("coming_soon"),
        "genres": [g.get("description") for g in data.get("genres", [])],
        "developers": data.get("developers", []),
        "recommendations_total": (data.get("recommendations") or {}).get("total"),
    }


def build_session():
    session = requests.Session()
    retry = Retry(
        total=5,                                     # máximo 5 reintentos
        backoff_factor=2,                            # espera cada vez más entre intentos
        status_forcelist=[429, 500, 502, 503, 504],  # errores que vale la pena reintentar
        allowed_methods=["GET"],
        respect_retry_after_header=True,             # si Steam dice "espera N segundos", obedece
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers["User-Agent"] = "steam-analytics-portfolio/1.0"
    return session

def get_json(session, url, params):
    r= session.get(url, params=params,timeout=30)
    r.raise_for_status()
    return r.json()
