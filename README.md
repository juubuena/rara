# Painel RARA Vendas

Painel de vendas do Alto Verão 2026 (Ticketmaster) e do CarnaRARA 2027 (Shotgun), publicado pelo GitHub Pages.

Painel: https://juubuena.github.io/rara/

- O painel pede senha. Todos os dados ficam criptografados em `data/*.enc.json` e só abrem com ela.
- Atualiza sozinho às 8h37 e 16h37 (horário de Brasília) pela ação "Atualizar painel" (aba Actions).
- Segredos do repositório: `SHOTGUN_TOKEN`, `CROWDER_KEY` e `PAINEL_SENHA`.
- `data/manual.enc.json` guarda o cronograma (viradas, Freepass, lineup) e os números de Meta Ads, editados à mão.
- `page.html` é a página do painel no Claude; `scripts/make_site.py` gera o `index.html` a partir dela.
