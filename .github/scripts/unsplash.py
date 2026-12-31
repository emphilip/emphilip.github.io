"""Unsplash helper. Reads unsplash/request.json, writes unsplash/results.json.

Request forms:
  {"queries": ["house street dusk", ...], "per_page": 8}   search for photos
  {"download": "<photo id>"}                               register use of a photo,
                                                           as the API guidelines require
The access key is only sent to api.unsplash.com and is never written out.
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.unsplash.com"
KEY = os.environ.get("UNSPLASH_ACCESS_KEY", "").strip()


def get(path, **params):
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(
        url, headers={"Authorization": "Client-ID " + KEY, "Accept-Version": "v1"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def summary(p):
    return {
        "id": p["id"],
        "description": p.get("description") or p.get("alt_description"),
        "alt": p.get("alt_description"),
        "size": [p["width"], p["height"]],
        "photographer": p["user"]["name"],
        "profile": p["user"]["links"]["html"],
        "page": p["links"]["html"],
        "regular": p["urls"]["regular"],
        "raw": p["urls"]["raw"],
        "small": p["urls"]["small"],
    }


def run(request):
    if not KEY:
        return {"error": "UNSPLASH_ACCESS_KEY secret is missing or empty"}
    if "download" in request:
        photo_id = urllib.parse.quote(request["download"], safe="")
        photo = get("/photos/" + photo_id)
        get("/photos/" + photo_id + "/download")
        return {"registered": summary(photo)}
    out = {}
    for query in request["queries"]:
        found = get(
            "/search/photos",
            query=query,
            per_page=request.get("per_page", 8),
            orientation="landscape",
            content_filter="high",
        )
        out[query] = [summary(p) for p in found["results"]]
    return {"searches": out}


with open("unsplash/request.json") as f:
    request = json.load(f)
try:
    result = run(request)
except urllib.error.HTTPError as e:
    result = {"error": "Unsplash returned HTTP %d" % e.code}
with open("unsplash/results.json", "w") as f:
    json.dump(result, f, indent=2, ensure_ascii=False)
