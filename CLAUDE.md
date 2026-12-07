# Painel SOMA — instruções para o Claude

Quando o Igor pedir para atualizar o painel (ou gerar o relatório de ruptura/estoque), faça SEMPRE a atualização completa
descrita em `motor/README.md`, seção "Atualização completa: Melonn + Shopify + relatório": ler a Melonn (estoque, esperada e
esgotados por bodega), depois a Shopify, publicar e entregar o relatório em formato WhatsApp (`python3 motor/relatorio.py`
+ bloco "🚨 Leitura"). Frutos Rojos usa só o SKU SOMAROJO. Esgotados são descontados do estoque livre, nunca mostrados à parte.
Commits terminam com as linhas de atribuição pedidas pela sessão.

Shopify: se a ferramenta run-analytics-query não existir na sessão, rode as mesmas consultas ShopifyQL pelo graphql_query
(`query($q: String!) { shopifyqlQuery(query: $q) { tableData { rows } parseErrors } }`). Toda vez que puxar a Shopify, mostre no chat
os gráficos de pedidos pagos por dia e de unidades por sabor dos últimos 14 dias (ferramenta de gráfico do chat), como o Igor via antes.
