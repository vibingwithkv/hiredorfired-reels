"""Post due reels from queue/*.json to Instagram through the official Instagram API
(Instagram API with Instagram Login). Runs in GitHub Actions; needs secret IG_TOKEN. Each queue item: {"video": "reels/x.mp4", "caption": "...", "publish_at":
"2026-12-06T13:30:00+05:30", "approved": true}. Instagram fetches the video from this
repo's GitHub Pages site, so the repo must have Pages on (branch main, root)."""
import json, os, sys, time, glob, datetime, urllib.request, urllib.parse

API = "https://graph.instagram.com/v23.0"
TOKEN = os.environ.get("IG_TOKEN", "")
if not TOKEN:
    print("IG_TOKEN secret not set yet; nothing to do."); sys.exit(0)
PAGES = os.environ["PAGES_BASE"].rstrip("/")  # e.g. https://owner.github.io/repo

def call(method, path, **params):
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    if method == "GET":
        req = urllib.request.Request(url + "?" + data.decode())
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {path} failed: {e.code} {e.read().decode()[:500]}")

def reachable(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as r:
            return r.status == 200
    except Exception:
        return False

def post(item):
    url = f"{PAGES}/{item['video']}"
    if not reachable(url):
        print("video not live on Pages yet, will retry next run:", url); return None
    c = call("POST", f"{IG_USER}/media", media_type="REELS", video_url=url,
             caption=item["caption"], share_to_feed="true")
    cid = c["id"]
    for _ in range(20):                      # up to ~10 min
        time.sleep(30)
        s = call("GET", cid, fields="status_code,status")
        print("container", cid, s.get("status_code"))
        if s.get("status_code") == "FINISHED": break
        if s.get("status_code") in ("ERROR", "EXPIRED"): raise SystemExit(f"container failed: {s}")
    else:
        raise SystemExit("container not ready after 10 minutes")
    p = call("POST", f"{IG_USER}/media_publish", creation_id=cid)
    m = call("GET", p["id"], fields="permalink,media_product_type")
    return {"media_id": p["id"], **m}

IG_USER = call("GET", "me", fields="user_id,username")["user_id"]
now = datetime.datetime.now(datetime.timezone.utc)
for f in sorted(glob.glob("queue/*.json")):
    item = json.load(open(f))
    if item.get("posted") or not item.get("approved"): continue
    if datetime.datetime.fromisoformat(item["publish_at"]) > now: continue
    res = post(item)
    if res:
        item["posted"] = {"at": now.isoformat(), **res}
        json.dump(item, open(f, "w"), indent=2, ensure_ascii=False)
        os.remove(item["video"])          # the video lives here only until it's posted
        print("posted", f, res.get("permalink"))
