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