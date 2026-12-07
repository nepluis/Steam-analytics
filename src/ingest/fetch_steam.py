import json
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import csv
import pathlib
import argparse
import datetime as dt
import logging
import sys
import time
import uuid

PLAYERS_URL = "https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/"
DETAILS_URL = "https://store.steampowered.com/api/appdetails"
REVIEWS_URL = "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/"
STORE_DELAY_SECONDS = 1.6
MAX_ERROR_RATE = 0.5
log = logging.getLogger("fetch_steam")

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
    r= session.get(url, params=params,timeout=(10,30))
    r.raise_for_status()
    return r.json()

def read_games(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [row for row in csv.DictReader(f) if row.get("appid")]


def write_jsonl(landing, source, snapshot_date, run_id, rows):
    out_dir = pathlib.Path(landing) / source / f"dt={snapshot_date}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{source}_{run_id}.jsonl"
    with open(out_file, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return str(out_file)

def run(landing, games_path):
    # 1. sesión y lista de juegos
    session = build_session()
    games = read_games(games_path)

    # 2. fecha/hora en UTC y un id único para esta corrida
    now = dt.datetime.now(dt.timezone.utc)
    snapshot_ts = now.isoformat()
    snapshot_date = now.date().isoformat()
    run_id = uuid.uuid4().hex[:12]

    # 3. una lista vacía por fuente
    out = {"players": [], "app_details": [], "reviews": []}
    errors = 0

    # 4. las tres llamadas para cada juego
    for game in games:
        appid = int(game["appid"])
        meta = {"snapshot_ts": snapshot_ts, "snapshot_date": snapshot_date, "run_id": run_id}
        try:
            raw = get_json(session, PLAYERS_URL, {"appid": appid})
            out["players"].append({**parse_players(appid, raw), **meta, "raw": json.dumps(raw)})

            raw = get_json(session, DETAILS_URL, {"appids": appid, "cc": "us", "l": "english"})
            out["app_details"].append({**parse_app_details(appid, raw), **meta, "raw": json.dumps(raw)})
            time.sleep(STORE_DELAY_SECONDS)

            review_query = {"appid": appid, "num_per_page": 1, "languages": ["all"], "purchase_type": 1}
            raw = get_json(session, REVIEWS_URL, {"input_json": json.dumps(review_query)})
            out["reviews"].append({**parse_reviews(appid, raw), **meta, "raw": json.dumps(raw)})
            time.sleep(STORE_DELAY_SECONDS)
        except (requests.RequestException, ValueError) as exc:
            errors += 1
            log.warning("appid=%s failed: %s", appid, exc)

    # 5. un archivo por fuente
    for source, rows in out.items():
        if rows:
            path = write_jsonl(landing, source, snapshot_date, run_id, rows)
            log.info("wrote %d rows -> %s", len(rows), path)

    # 6. código de salida: 0 = bien, 1 = falló más de la mitad
    log.info("run_id=%s games=%d errors=%d", run_id, len(games), errors)
    if errors / max(len(games), 1) > MAX_ERROR_RATE:
        log.error("too many failures, marking run as failed")
        return 1
    return 0


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Daily Steam ingestion")
    parser.add_argument("--landing", required=True, help="Carpeta de salida, ej. ./landing")
    parser.add_argument("--games", required=True, help="Ruta a games.csv")
    args = parser.parse_args(argv)
    return run(args.landing, args.games)


if __name__ == "__main__":
    if main() != 0:
        raise RuntimeError("Ingestion failed: too many games with errors")