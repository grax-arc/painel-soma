#!/usr/bin/env python3
"""Grava melonn.json e esgotados.json a partir da leitura do admin da Melonn.

Ordem da atualização completa (ver README, "Atualização completa"):
  1) consultas Shopify -> motor/entrada.json        (python3 motor/atualizar.py --consultas)
  2) leitura da Melonn -> motor/melonn_leitura.json (formato abaixo)
  3) python3 motor/melonn_aplicar.py                (este script: usa o disponível Shopify de entrada.json como base)
  4) python3 motor/atualizar.py motor/entrada.json  (valida, gera o painel; esgotados já descontados)
  5) python3 motor/relatorio.py                     (texto do relatório para WhatsApp)

Formato de motor/melonn_leitura.json:
{
  "lido_em": "2026-12-01T12:20",
  "estoque": {                                   # Reportes > Inventario, por bodega: [disponible, esperada, reservada, alistada]
    "Bogotá":       {"p": [14184, 4999, 982, 417], "n": [...], "s": [...], "r": [...]},
    "Medellín":     {...}, "Cali": {...}, "Barranquilla": {...}
  },
  "esgotados": {                                 # Reportes > Ventas, Estado "Con agotado", por bodega
    "periodo": "01/11–01/12",
    "pedidos":  {"Bogotá": 562, "Medellín": 221, "Cali": 129, "Barranquilla": 124},
    "unidades": {"Bogotá": {"r": 929}, "Medellín": {"r": 464}, "Cali": {"r": 172}, "Barranquilla": {"r": 178}}
  }
}
Em "unidades" entram só os SKUs que estão de fato sem estoque na bodega (o gráfico "Top 15 de productos más
solicitados" soma todas as unidades dos pedidos com agotado, inclusive as que têm estoque e já estão reservadas).
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import atualizar as A  # noqa: E402

KS, BODS = A.KS, A.BODS
REGRA = ("[esgotados, disponível Shopify da bodega na hora da leitura]. O painel desconta os esgotados do disponível da bodega. "
         "Se o disponível subir mais de 20 un. acima da base, a Melonn recebeu mercadoria e atendeu a fila: o desconto deixa de valer. "
         "Se o disponível cair abaixo da base, essa queda sai do desconto (a Melonn reservou esses pedidos com o estoque que já estava lá). "
         "Troque este arquivo a cada nova leitura de esgotados.")
NOMES = {"p": "Piña", "n": "Naranja", "s": "Shaker", "r": "Frutos Rojos"}


def base_shopify():
    E = json.load(open(os.path.join(BASE, "entrada.json"), encoding="utf-8"))
    loc_map = {"bogota": "Bogotá", "medellin": "Medellín", "cali": "Cali", "barranquilla": "Barranquilla", "barranquillia": "Barranquilla"}
    out = {}
    for x in E["estoque"]:
        k = A.SKUS.get(str(x[0]).strip().upper())
        b = loc_map.get(A.norm(x[1]).replace("melonn", "").strip())
        if k is None or b is None:
            continue
        out[(k, b)] = max(out.get((k, b), 0), max(int(x[2]), 0))
    falta = [(k, b) for k in KS for b in BODS if (k, b) not in out]
    if falta:
        raise SystemExit(f"ERRO: entrada.json sem estoque Shopify para {falta} (rode as consultas Shopify antes)")
    return out


def main():
    L = json.load(open(os.path.join(BASE, "melonn_leitura.json"), encoding="utf-8"))
    est, esg = L["estoque"], L["esgotados"]
    for b in BODS:
        for k in KS:
            v = est.get(b, {}).get(k)
            if not (isinstance(v, list) and len(v) == 4 and all(isinstance(n, int) and n >= 0 for n in v)):
                raise SystemExit(f"ERRO: estoque Melonn {b} {k} inválido: {v}")
    base = base_shopify()
    avisos = []
    for b in BODS:
        for k in KS:
            dif = abs(est[b][k][0] - base[(k, b)])
            if dif > 50:
                avisos.append(f"{NOMES[k]} {b}: Melonn disponible {est[b][k][0]} x Shopify {base[(k, b)]} (diferença {dif})")
    uni = esg.get("unidades", {})
    for b, d in uni.items():
        for k, q in d.items():
            if k not in KS or b not in BODS:
                raise SystemExit(f"ERRO: esgotado com SKU/bodega desconhecido: {b} {k}")
            if q > 0 and est[b][k][0] > q:
                avisos.append(f"{NOMES[k]} {b}: {q} un. esgotadas com {est[b][k][0]} disponíveis na Melonn — confira abrindo um pedido 'Con agotado' dessa bodega")
    mel = {"lido_em": L["lido_em"],
           "nota": "[disponible, esperada, reservada, alistada] por SKU (p=Piña, n=Naranja, s=Shaker, r=Frutos Rojos) — Reporte inventario da Melonn, lido no admin",
           "bodegas": {b: {k: est[b][k] for k in KS} for b in BODS}}
    ped = esg.get("pedidos", {})
    tot_ped = sum(ped.values())
    tot_un = {k: sum(uni.get(b, {}).get(k, 0) for b in BODS) for k in KS}
    fonte = ("Admin da Melonn, Reportes > Ventas, estado 'Con agotado' (%s): %d pedidos (%s); unidades esgotadas: %s"
             % (esg.get("periodo", ""), tot_ped, ", ".join(f"{b} {ped.get(b, 0)}" for b in BODS),
                ", ".join(f"{NOMES[k]} {tot_un[k]}" for k in KS if tot_un[k]) or "nenhuma"))
    E2 = {"lido_em": L["lido_em"], "fonte": fonte, "regra": REGRA, "pedidos": ped, "periodo": esg.get("periodo", ""),
          "skus": {k: {b: [uni.get(b, {}).get(k, 0), base[(k, b)]] for b in BODS} for k in KS}}
    json.dump(mel, open(os.path.join(BASE, "melonn.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(E2, open(os.path.join(BASE, "esgotados.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("melonn.json e esgotados.json gravados ·", fonte)
    for a in avisos:
        print("AVISO:", a)


if __name__ == "__main__":
    main()
