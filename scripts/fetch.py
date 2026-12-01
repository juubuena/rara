"""Baixa as vendas da RARA (Shotgun + Ticketmaster/Crowder) sem dados pessoais.
Tokens: variáveis SHOTGUN_TOKEN e CROWDER_KEY (segredos do GitHub). Sem elas, manda "placeholder"
e o proxy do ambiente RARA Dashboard do Claude injeta os headers reais."""
import json, os, sys, time, urllib.request, urllib.error
SG_TOKEN = os.environ.get("SHOTGUN_TOKEN") or "placeholder"
TM_KEY = os.environ.get("CROWDER_KEY") or "placeholder"
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
ORG = "218978"
SG_EVENTS = {599950: "carna", 599951: "carna_freepass", 608819: "carna_ff", 466216: "av2025"}
PII = ("email", "phone", "first_name", "last_name", "birthday", "scan_code", "address", "firstName", "lastName", "document", "postal", "locality")
def get(url, headers):
    last = None
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=90) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403): raise SystemExit(f"Credencial recusada ({e.code}) em {url.split('?')[0]}: confira os segredos SHOTGUN_TOKEN e CROWDER_KEY do repositório")
            last = e
        except Exception as e:
            last = e
        time.sleep(3 * (i + 1))
    raise SystemExit(f"Falhou {url.split('?')[0]}: {last}")
def strip(o):
    if isinstance(o, dict): return {k: strip(v) for k, v in o.items() if not any(p in k for p in PII)}
    if isinstance(o, list): return [strip(x) for x in o]
    return o
sg = {}
for ev, tag in SG_EVENTS.items():
    url = f"https://api.shotgun.live/tickets?organizer_id={ORG}&event_id={ev}"; rows = []
    while url:
        d = get(url, {"Authorization": "Bearer " + SG_TOKEN}); rows += [strip(t) for t in d["data"]]
        url = (d.get("pagination") or {}).get("next") if d["data"] else None
    sg[tag] = rows; print("shotgun", tag, len(rows))
json.dump(sg, open(os.path.join(OUT, "sg_tickets.json"), "w"))
lu, lm, keep = 0, 1, {}
while True:
    d = get(f"https://data.getcrowder.com/activity/organizer?lastUpdate={lu}&lastMovementId={lm}", {"apiKey": TM_KEY})
    for m in d["movements"]:
        if "RARA ALTO VER" in ((m.get("event") or {}).get("name") or "").upper(): keep[m["id"]] = strip(m)
    if not d["hasMore"]: break
    lu, lm = d["lastUpdate"], d["lastMovementId"]
json.dump(list(keep.values()), open(os.path.join(OUT, "tm_rara.json"), "w")); print("ticketmaster Alto Verão", len(keep))
