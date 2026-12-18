"""Lê o dashboard público do Reportei com as campanhas do Seth Troxler (conta "Seth Troxler 2", em dólar)
e grava <saida>/seth_ads.json para o painel. O Reportei põe os números dentro da própria página.
Uso: reportei_seth.py <pasta de saída>
Se o Reportei falhar, avisa e não grava nada: o painel mostra "—" nessa parte e o resto atualiza normalmente."""
import html, json, os, re, sys, urllib.request

URL = "https://app.reportei.com/dashboard/2p7n9VjLQiTcFxx0P54kI2yxbx6yqks4"
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)


def num(v):
    if isinstance(v, dict): v = v.get("value")
    try: return round(float(v), 4)
    except (TypeError, ValueError): return None


def var(src, name):
    i = src.find(f"window.${name} = ")
    if i < 0: raise ValueError(f"sem {name}")
    return json.JSONDecoder().raw_decode(src, i + len(f"window.${name} = "))[0]


try:
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (painel RARA)"})
    src = urllib.request.urlopen(req, timeout=90).read().decode("utf-8")
    content, backbone = var(src, "content"), var(src, "backbone")
    rep = re.search(r'"report":\{"id":\d+.*?"start_date":"([^"]*)","end_date":"([^"]*)"', html.unescape(src))
    ini, fim = (rep.group(1), rep.group(2)) if rep else ("", "")
    fonte = next(s for s in backbone["sources"] if s.get("type") == 6)  # Meta Ads
    acc = fonte["source_id"]; moeda = fonte.get("currency") or "USD"; vals = content.get(acc) or {}
    cont = lambda wid: (vals.get(wid) or {})
    atual = max([w.get("updated_at") or "" for w in vals.values() if isinstance(w, dict)] or [""])
    rows = []

    def numeros(w):
        o = {}
        for x in w.get("widgets", []):
            k = (x.get("reference_key") or "").replace("fb_ads:", "")
            if x.get("component") == "number_v1": o[k] = num(cont(x["id"]).get("values"))
        return o

    camp = fonte["content"]["widgets"][0]
    for w in camp.get("widgets", []):
        if w.get("container_type") == "summary":
            n = numeros(w)
            rows.append(dict(tipo="resumo", nome="Total", moeda=moeda, periodo_inicio=ini, periodo_fim=fim, atualizado=atual,
                             investido=n.get("spend"), alcance=n.get("reach"), cliques=n.get("clicks"), cpc=n.get("cpc"),
                             compras=n.get("actions_omni_purchase"), custo_compra=n.get("actions_cost_per_purchase"),
                             valor_compras=n.get("purchase_conversion_value"), roas=n.get("purchase_roas")))
        elif w.get("container_type") == "campaign":
            nome = ((w.get("custom") or {}).get("references") or {}).get("title") or w.get("source_id")
            n = numeros(w)
            rows.append(dict(tipo="campanha", nome=nome, moeda=moeda, investido=n.get("spend"), alcance=n.get("reach"), cliques=n.get("clicks")))
            for x in w.get("widgets", []):
                if x.get("component") != "datatable_v1": continue
                t = cont(x["id"]); cols = t.get("columns_order") or []
                for r in t.get("values") or []:
                    d = dict(zip(cols, r))
                    rows.append(dict(tipo="conjunto", campanha=nome, nome=str(d.get("adset") or d.get("campaign") or ""), moeda=moeda,
                                     compras=num(d.get("results")) if "Purchase" in str((d.get("results") or {}).get("title", "")) else None,
                                     resultado=(d.get("results") or {}).get("title") if isinstance(d.get("results"), dict) else None,
                                     resultados=num(d.get("results")), custo_resultado=num(d.get("cost_per_results")),
                                     investido=num(d.get("spend")), alcance=num(d.get("reach")), impressoes=num(d.get("impressions")),
                                     cliques=num(d.get("clicks")), ctr=num(d.get("ctr")), cpc=num(d.get("cpc")), cpm=num(d.get("cpm")),
                                     valor_compras=num(d.get("action_values:omni_purchase")), roas=num(d.get("purchase_roas"))))
    if not rows: raise ValueError("nenhuma campanha na página")
    json.dump({"rows": rows}, open(os.path.join(OUT, "seth_ads.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("reportei seth", len(rows), "linhas,", ini, "a", fim, "atualizado", atual)
except Exception as e:  # o Reportei fora do ar não pode travar a atualização das vendas
    print("AVISO: não consegui ler o Reportei do Seth:", e)
