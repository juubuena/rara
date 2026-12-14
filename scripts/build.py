"""Monta os dados do painel RARA a partir das vendas baixadas (sem dados pessoais).
Uso: build.py <pasta com sg_tickets.json e tm_rara.json> <pasta de saída> <momento da coleta, horário de Brasília>"""
import json, re, sys, os, datetime as dt, collections as C
D, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
S = json.load(open(os.path.join(D, "sg_tickets.json")))
TM = json.load(open(os.path.join(D, "tm_rara.json")))
GERADO = sys.argv[3]  # momento da coleta, horário de Brasília (ISO)
BRT = dt.timedelta(hours=-3)

def sg_local(s):  # Shotgun ordered_at vem em UTC
    t = dt.datetime.fromisoformat(s.replace(" ", "T")[:19]) + BRT
    return t

def tipo_of(s):
    s = s.upper()
    if "BACKSTAGE" in s: return "Backstage"
    if "EARLY" in s: return "Early Access"
    return "All Night Long"

def fim_semana2(d):  # RARA Weekend 2: 27 a 30/11/2026
    return {"2026-11-27": "Sexta 27/11 · R$ 50 off", "2026-11-28": "Sáb e dom 28–29/11 · R$ 40 off",
            "2026-11-29": "Sáb e dom 28–29/11 · R$ 40 off", "2026-11-30": "Segunda 30/11 · R$ 30 off"}.get(d)

def special_weekend(d):  # RARA Special Weekend: 12 e 13/12/2026, qualquer ingresso
    return {"2026-12-12": ("Sábado 12/12 · R$ 50 off", 50), "2026-12-13": ("Domingo 13/12 · R$ 40 off", 40)}.get(d)

rows = []
# ---------- Alto Verão 2026 · Ticketmaster ----------
round_price = {}
for m in TM:
    r = m["rate"]["name"].strip(); p = m["product"]["name"]
    mm = re.fullmatch(r"ROUND (\d+)", r)
    if mm and m["operation"] == "ISSUANCE": round_price[(p, mm.group(1))] = m["amount"] / m["ticketCount"]
for m in TM:
    rate = re.sub(r"\s+", " ", m["rate"]["name"]).strip(); prod = m["product"]["name"]
    n = m["ticketCount"]; amt = m["amount"]; unit = abs(amt / n) if n else 0
    t = dt.datetime.fromisoformat(m["date"]); d = t.date().isoformat()
    full = None; camp = ""; parte = ""
    rn = re.search(r"Round (\d+)", rate, re.I)
    if rn and not re.fullmatch(r"ROUND \d+", rate): full = round_price.get((prod, rn.group(1)))
    if re.match(r"RARA FRIDAY", rate, re.I):
        camp, parte = "RARA Weekend 1", "Sexta 13/11 · 20% off"
    elif re.match(r"RARA WEEKEND", rate, re.I):
        camp, parte = "RARA Weekend 1", "Sáb e dom 14–15/11 · sem taxa"
    elif re.match(r"Black Friday RARA", rate, re.I) and fim_semana2(d):
        camp, parte = "RARA Weekend 2", fim_semana2(d)
    elif re.fullmatch(r"PROMO 1[23]/12", rate, re.I) and special_weekend(d):
        camp, parte = "RARA Special Weekend", special_weekend(d)[0]; full = unit + special_weekend(d)[1]
    p = m["purchase"]; aff = (p.get("affiliate") or {}).get("code")
    code = (aff or p.get("passcode") or "").strip().upper()
    orig = "Afiliado Ticketmaster" if aff else ("Código de acesso" if code else "")
    rows.append(dict(evento="Alto Verão", plataforma="Ticketmaster", data=d, momento=t.isoformat(timespec="minutes"),
        tipo="Early Access" if "EARLY" in prod else "All Night Long", lote=rate,
        venda="Venda normal", operacao={"ISSUANCE": "Venda", "REFUND": "Reembolso", "CANCELLATION": "Cancelamento"}[m["operation"]],
        ingressos=n, receita=round(amt, 2), preco=unit, preco_cheio=full or unit,
        desconto=round(((full or unit) - unit) * n, 2), codigo=code, origem_codigo=orig, campanha=camp, campanha_parte=parte))

# ---------- CarnaRARA 2027 · Shotgun ----------
regular = {}
for tag in ("carna",):
    for t in S[tag]:
        if not re.search(r"DESCONTO|SPECIAL", t["deal_title"]): regular[t["deal_title"]] = t["deal_price"] / 100
for tag, venda in (("carna", "Venda normal"), ("carna_ff", "Friends & Family")):
    for t in S[tag]:
        if t["ticket_status"] != "valid": continue
        title = t["deal_title"]; lt = sg_local(t["ordered_at"]); d = lt.date().isoformat()
        price = t["deal_price"] / 100
        disc = re.search(r"R\$\s?(\d+)\s*DE DESCONTO", title, re.I)
        full = price + int(disc.group(1)) if disc else price
        camp = parte = ""
        if disc and fim_semana2(d): camp, parte = "RARA Weekend 2", fim_semana2(d)
        spec = re.search(r"SPECIAL 1[23]\.+12", title, re.I) and special_weekend(d)
        if spec: camp, parte = "RARA Special Weekend", spec[0]; full = price + spec[1]
        lote = "Friends & Family" if venda != "Venda normal" else re.split(r"\s:\s", re.sub(r"\s*R\$\d+ DE DESCONTO", "", title))[-1].strip()
        lote = re.sub(r"ROUND\s?0?(\d+)", lambda m: "ROUND 0" + m.group(1), lote)
        if disc: lote = lote + " · Black Friday"
        if re.match(r"SPECIAL", lote, re.I): lote = "Special Weekend"
        src = t.get("utm_source") or ""
        code = ("COMISSÁRIO " + src.split("-")[1]) if src.startswith("promoter-") else ""
        rows.append(dict(evento="CarnaRARA", plataforma="Shotgun", data=d, momento=lt.isoformat(timespec="minutes"),
            tipo=tipo_of(title), lote=lote, venda=venda, operacao="Venda", ingressos=1, receita=price,
            preco=price, preco_cheio=full, desconto=round(full - price, 2), codigo=code,
            origem_codigo="Comissário Shotgun" if code else "", campanha=camp, campanha_parte=parte))
rows.sort(key=lambda r: r["momento"])

# ---------- Freepass CarnaRARA por dia ----------
fp = C.Counter()
for t in S["carna_freepass"]:
    if t["ticket_status"] != "valid": continue
    fp[(sg_local(t["ordered_at"]).date().isoformat(), "Feminino" if "FEMININO" in t["deal_title"] else "Unissex")] += 1
freepass = [dict(data=d, tipo=k, emitidos=n) for (d, k), n in sorted(fp.items())]

# ---------- Alto Verão 2025 · Shotgun, por dia (só pagos) ----------
ev25 = dt.date(2025, 12, 27); a25 = C.defaultdict(lambda: [0, 0.0])
for t in S["av2025"]:
    if t["ticket_status"] != "valid" or t["deal_price"] <= 0: continue
    d = sg_local(t["ordered_at"]).date(); a25[d][0] += 1; a25[d][1] += t["deal_price"] / 100
av2025 = [dict(data=d.isoformat(), dias_para_evento=(ev25 - d).days, ingressos=v[0], receita=round(v[1], 2)) for d, v in sorted(a25.items())]

def dump(name, data):
    json.dump({"rows": data}, open(os.path.join(OUT, name), "w"), ensure_ascii=False, separators=(",", ":"))
dump("vendas.json", rows)
dump("freepass.json", freepass)
dump("av2025.json", av2025)
dump("atualizacao.json", [{"gerado_em": GERADO}])
print(len(rows), len(freepass), len(av2025))
