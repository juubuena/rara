"""Junta os dados calculados (vendas, freepass, av2025, atualizacao) com os dados manuais
(calendario, meta_ads) num único JSON, que depois é criptografado com a senha do painel."""
import json, glob, os, sys
out, manual = sys.argv[1], sys.argv[2]
b = {os.path.basename(f)[:-5]: json.load(open(f)) for f in sorted(glob.glob(f"{out}/*.json")) if not os.path.basename(f).startswith("bundle")}
b.update(json.load(open(manual)))
json.dump(b, open(f"{out}/bundle.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(sorted(b), os.path.getsize(f"{out}/bundle.json"))
