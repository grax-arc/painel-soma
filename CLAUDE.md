# Painel SOMA — instruções para o Claude

Quando o Igor pedir para atualizar o painel (ou gerar o relatório de ruptura/estoque), faça SEMPRE a atualização completa
descrita em `motor/README.md`, seção "Atualização completa: Melonn + Shopify + relatório": ler a Melonn (estoque, esperada e
esgotados por bodega), depois a Shopify, publicar e entregar o relatório em formato WhatsApp (`python3 motor/relatorio.py`
+ bloco "🚨 Leitura"). Frutos Rojos usa só o SKU SOMAROJO. Esgotados são descontados do estoque livre, nunca mostrados à parte.
Commits terminam com as linhas de atribuição pedidas pela sessão.
