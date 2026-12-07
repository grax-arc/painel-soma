# Motor do painel SOMA

Gera `index.html` (oficial) e `teste.html` (teste) na raiz do repositório a partir de `template.html` e dos dados desta pasta. SKUs: p = Piña (SOMAPINA), n = Naranja (SOMANARANJA), s = Shaker, r = Frutos Rojos (SOMAROJO, 4 produtos na Shopify com o mesmo SKU; desde 10/11/2026).

## Atualização completa: Melonn + Shopify + relatório (padrão quando o Igor pede "atualize o painel")

Sempre as duas fontes, nesta ordem. Roda sozinha todo dia às 9h33 (horário de Brasília) pela tarefa agendada
"Relatório diário SOMA: Melonn + Shopify (10h)" e também quando o Igor pedir.

1. **Shopify**: `python3 motor/atualizar.py --consultas`, rodar as consultas no conector da Shopify (sem run-analytics-query, use graphql_query com `shopifyqlQuery(query:)`) e gravar `motor/entrada.json` (formato no topo de `atualizar.py`).
2. **Melonn** (admin.melonn.com, conta Logistica Grax, no navegador embutido do app Claude no computador do Igor; só leitura; nunca abrir nem copiar o token de API; não mexer em Integraciones; nunca digitar senha):
   - **Estoque e esperada**, uma bodega por vez: `https://admin.melonn.com/stock-report/seller?filter=%7B%22warehouses%22%3A%5B<ID>%5D%2C%22productType%22%3A1%2C%22inactive%22%3Afalse%7D`
     com ID Bogotá 6, Medellín 10, Cali 12, Barranquilla 9 (o relatório gera sozinho). Colunas: disponible, en tránsito (já saiu para o cliente: ignorar), alistada, reservada, no apta, esperada.
     Ler as linhas SOMAPINA, SOMANARANJA, SHAKER (página 1) e SOMAROJO (digitar SOMAROJO na busca da tabela e Enter). Gravar [disponible, esperada, reservada, alistada].
     Leitura por JS: `[...document.querySelectorAll('tbody tr')].map(r=>[...r.querySelectorAll('td')].map(td=>td.innerText.trim()).slice(4,12))` → sku, código, disponible, tránsito, alistada, reservada, no apta, esperada.
   - **Esgotados**: Reportes > Ventas (`/sell-orders/reports`). Fecha inicial = 01 do mês anterior (o campo de data só muda pelo calendário), Fecha final = hoje, Estado de la orden = "Con agotado".
     Gerar sem bodega (total) e depois uma bodega por vez. Ler "Órdenes Totales" e o gráfico "Top 15 de productos más solicitados" (Chart.js: subir pelo React fiber do primeiro `canvas` até achar `memoizedProps.data` com labels e data).
     O gráfico soma TODAS as unidades dos pedidos com agotado; contar como esgotado só o SKU sem estoque na bodega (hoje, Frutos Rojos). Na dúvida, abrir um pedido da lista
     `/sell-orders?filter={"sell_order_states":[13]}` (`/sell-orders/<id>`) e ver qual linha diz "Con agotado". Não anotar nomes de compradores.
   - Gravar tudo em `motor/melonn_leitura.json` (formato no topo de `melonn_aplicar.py`) e rodar `python3 motor/melonn_aplicar.py`.
3. `python3 motor/atualizar.py motor/entrada.json` → se "OK PARA PUBLICAR": commit, `git pull --rebase`, push.
4. `python3 motor/relatorio.py` → texto do relatório para WhatsApp (blocos, uma linha por item, sem quebrar linhas). Completar o bloco "🚨 Leitura" com 3 a 5 prioridades tiradas dos números.

Se a Melonn não abrir (computador desligado, app fechado, login pedido): publicar só a Shopify e dizer no relatório que estoque, esperada e esgotados são da última leitura (data em `melonn.json`).

## Atualização automática a cada 15 min (GitHub Actions)

`.github/workflows/atualizar-painel.yml` roda `motor/auto_shopify.py` a cada 15 minutos: lê a Shopify pela Admin API
(mesmas consultas de `atualizar.py`), valida, gera o painel e publica só se os dados mudaram.
Precisa dos segredos do repositório `SHOPIFY_CLIENT_ID` e `SHOPIFY_CLIENT_SECRET` (app do Dev Dashboard instalado
na loja, com os escopos read_reports, read_products e read_inventory). Sem os segredos, ele não faz nada.

## Atualização de vendas e estoque (automática a cada 5 h, ou à mão)

1. `python3 motor/atualizar.py --consultas` imprime as consultas Shopify já com as datas.
2. Rodar cada consulta no conector da Shopify (`run-analytics-query` / `graphql_query`) e copiar os números, exatamente como vieram, para `motor/entrada.json` no formato descrito no topo de `atualizar.py`.
3. `python3 motor/atualizar.py motor/entrada.json`
   - valida (dias contíguos, dias fechados que mudaram demais, SKUs e bodegas faltando, faixas normais) e só grava se tudo passar;
   - atualiza `rows.json`, `estoque.json`, `links.json`, `dist.json` (uma vez por dia) e `meta.json`;
   - regenera `index.html` e `teste.html`.
4. Se a saída terminar com `OK PARA PUBLICAR`: `git add -A && git commit && git pull --rebase && git push`.
   Se terminar com `ERRO`, não publicar: refazer a consulta indicada e tentar de novo.

## O que continua manual

- `melonn.json` e `esgotados.json`: gravados por `melonn_aplicar.py` a partir da leitura do admin da Melonn (ver "Atualização completa").
- `fechs.json`: fechamentos das faturas Melonn.
- `esgotados.json`: pedidos esgotados na Melonn (arquivo sell_orders, coluna Cantidad agotada) por SKU e bodega, com o disponível da bodega antes da leitura. O `gen.py` desconta esses esgotados do disponível de cada bodega, e o desconto de uma bodega para sozinho quando o disponível dela sobe mais de 20 un. acima da base, porque a Melonn recebeu mercadoria e atendeu a fila. Troque o arquivo quando chegar um sell_orders novo.
- `lotes_embed.json`, `ocs.json`, `tk_data.json`: lotes, ordens de compra e tickets (a planilha "Painel SOMA — dados" é lida ao vivo pelo painel).
- Layout: `template.html`; abas de teste: `oc_addon.py`, `tk_parts.py`, `prev_parts.py`.
