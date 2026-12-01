#!/usr/bin/env python3
"""Texto do relatório diário SOMA (formato WhatsApp) a partir dos dados do painel já atualizados.

Rode depois de melonn_aplicar.py e atualizar.py. Imprime os blocos com os números; o bloco "🚨 Leitura"
(prioridades do dia) é escrito por quem gera o relatório, a partir desses números.

Ritmos (os mesmos do painel):
  mínimo = média dos 3 dias mais fracos dos últimos 30 dias completos
  médio  = média dos últimos 7 dias completos
  pico   = média dos 3 dias mais fortes de todo o histórico
  Frutos Rojos usa só dias desde o lançamento (primeiro dia com 50 un. ou mais).
Livre hoje = disponível Shopify − esgotados da Melonn (mesma regra de desconto do gen.py).
A caminho = "esperada" do Reporte inventario da Melonn.
Por bodega: demanda do ritmo médio repartida pela venda dos últimos 7 dias por departamento (dist.json d7 + geo).
"""
import json, os, datetime as dt

BASE = os.path.dirname(os.path.abspath(__file__))
KS = "pnsr"
BODS = ["Bogotá", "Medellín", "Cali", "Barranquilla"]
NOME = {"p": "🍍 Piña", "n": "🍊 Naranja", "s": "🥤 Shaker", "r": "🍓 Frutos Rojos"}
NOME_CURTO = {"p": "Piña", "n": "Naranja", "s": "Shaker", "r": "Rojo"}
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def load(n):
    with open(os.path.join(BASE, n), encoding="utf-8") as f:
        return json.load(f)


def fmt(n):
    return f"{int(round(n)):,}".replace(",", ".")


def pct(a, b):
    if not b:
        return "—"
    v = (a / b - 1) * 100
    return ("+" if v >= 0 else "") + f"{v:.1f}%".replace(".", ",")


def main():
    rows, st, meta = load("rows.json"), load("estoque.json"), load("meta.json")
    mel = load("melonn.json")
    esg = load("esgotados.json") if os.path.exists(os.path.join(BASE, "esgotados.json")) else {"skus": {}}
    dist = load("dist.json")
    for r in rows:
        r.setdefault("r", 0)
    hoje = dt.date.fromisoformat(meta["parcial"])
    comp = [r for r in rows if r["d"] != meta["parcial"]]
    by = {r["d"]: r for r in rows}
    R0 = next((r["d"] for r in rows if r["r"] >= 50), None)

    # ---- livre (Shopify − esgotados, regra do gen.py) ----
    livre, fila = {}, {}
    for k in KS:
        for b in BODS:
            agora = st[k]["bod"][b][0]
            q, base = (esg.get("skus", {}).get(k, {}).get(b) or [0, agora])
            q2 = 0
            if q > 0 and not (agora - base > 20):
                q2 = max(0, q - max(0, base - agora))
            livre[(k, b)] = agora - q2
            fila[(k, b)] = q2
    esp = {(k, b): mel["bodegas"][b][k][1] for k in KS for b in BODS}

    # ---- ritmos ----
    def hist(k):
        return [r for r in comp if k != "r" or (R0 and r["d"] >= R0)]
    ritmo = {}
    for k in KS:
        h = hist(k)
        v30 = sorted(x[k] for x in h[-30:])
        ritmo[k] = {"Mínimo": sum(v30[:3]) / max(1, len(v30[:3])),
                    "Médio": sum(x[k] for x in h[-7:]) / max(1, len(h[-7:])),
                    "Pico": sum(sorted((x[k] for x in h), reverse=True)[:3]) / 3}

    def quando(unid, por_dia):
        if unid <= 0:
            return "JÁ ROMPEU"
        if por_dia <= 0:
            return "sem venda"
        d = unid / por_dia
        data = hoje + dt.timedelta(days=int(d))
        return "HOJE " + data.strftime("%d/%m") if data == hoje else data.strftime("%d/%m")

    # ---- parte da demanda por bodega (d7) ----
    share = {}
    for k in KS:
        o = {b: 0 for b in BODS}
        t = 0
        for reg, v in dist.get("d7", {}).items():
            u = v.get(k, 0)
            g = dist.get("geo", {}).get(reg, "Bogotá")
            o[g if g in BODS else "Bogotá"] += u
            t += u
        share[k] = {b: (o[b] / t if t else 0.25) for b in BODS}

    L = []
    L.append(f"*📋 Relatório SOMA — {DIAS[hoje.weekday()]} {hoje.strftime('%d/%m')}*")
    L.append(f"Shopify {meta['atualizado'][-5:]} · Melonn {mel['lido_em'][11:16]} (lidos direto no sistema)")
    L.append("")

    # esgotados
    ped = esg.get("pedidos", {})
    tot_fila = {k: sum(fila[(k, b)] for b in BODS) for k in KS}
    tot_arq = {k: sum((esg.get("skus", {}).get(k, {}).get(b) or [0, 0])[0] for b in BODS) for k in KS}
    L.append("*📦 Esgotados Melonn (pedidos pagos sem estoque)*")
    if ped or any(tot_arq.values()):
        skus_esg = " · ".join(f"{NOME_CURTO[k]} {fmt(tot_arq[k])} un." for k in KS if tot_arq[k]) or "nenhuma unidade"
        L.append(f"Total: {fmt(sum(ped.values()))} pedidos · {skus_esg}")
        for b in sorted(BODS, key=lambda b: -ped.get(b, 0)):
            un = " · ".join(f"{NOME_CURTO[k]} {fmt((esg['skus'][k][b] or [0])[0])}" for k in KS if (esg["skus"].get(k, {}).get(b) or [0])[0])
            L.append(f"{b}: {fmt(ped.get(b, 0))} pedidos" + (f" · {un} un." if un else ""))
        absorv = {k: tot_arq[k] - tot_fila[k] for k in KS if tot_arq[k] - tot_fila[k] > 0}
        if absorv:
            L.append("Já atendidos desde a leitura (saíram do desconto): " + " · ".join(f"{NOME_CURTO[k]} {fmt(v)}" for k, v in absorv.items()))
        L.append("Descontados do estoque livre no painel")
    else:
        L.append("Nenhum pedido em esgotado")
    L.append("")

    # vendas
    if len(comp) >= 14:
        ont = comp[-1]
        sem = by.get((dt.date.fromisoformat(ont["d"]) - dt.timedelta(days=7)).isoformat())
        a7 = {k: sum(r[k] for r in comp[-7:]) for k in "oipnsr"}
        b7 = {k: sum(r[k] for r in comp[-14:-7]) for k in "oipnsr"}
        L.append("*📊 Vendas (pedidos pagos Shopify)*")
        d_ont = dt.date.fromisoformat(ont["d"])
        txt = f"Ontem ({DIAS[d_ont.weekday()][:3]} {d_ont.strftime('%d/%m')}): {fmt(ont['o'])} pedidos · {fmt(ont['i'])} un."
        if sem:
            txt += f" ({pct(ont['o'], sem['o'])} vs mesmo dia da semana passada)"
        L.append(txt)
        L.append(f"Ontem por sabor: Piña {fmt(ont['p'])} · Naranja {fmt(ont['n'])} · Shaker {fmt(ont['s'])} · Rojo {fmt(ont['r'])}")
        L.append(f"Últimos 7 dias: {fmt(a7['o'])} pedidos ({pct(a7['o'], b7['o'])}) · {fmt(a7['i'])} un. ({pct(a7['i'], b7['i'])})")
        L.append(f"7 dias por sabor: Piña {fmt(a7['p'])} ({pct(a7['p'], b7['p'])}) · Naranja {fmt(a7['n'])} ({pct(a7['n'], b7['n'])}) · Shaker {fmt(a7['s'])} ({pct(a7['s'], b7['s'])}) · Rojo {fmt(a7['r'])} ({pct(a7['r'], b7['r'])})")
        hj = by[meta["parcial"]]
        L.append(f"Hoje até {meta['atualizado'][-5:]}: {fmt(hj['o'])} pedidos")
        L.append("")

    # ruptura geral
    L.append("*⏳ Ruptura de estoque SOMA (geral)*")
    for k in KS:
        lv = sum(livre[(k, b)] for b in BODS)
        ec = sum(esp[(k, b)] for b in BODS)
        extra = f" (disponível {fmt(sum(st[k]['bod'][b][0] for b in BODS))} − {fmt(tot_fila[k])} esgotados)" if tot_fila[k] else ""
        L.append("")
        L.append(f"*{NOME[k]}* — Livre hoje {fmt(lv)}{extra} | A caminho {fmt(ec)}")
        for nome_r, v in ritmo[k].items():
            L.append(f"{nome_r} {fmt(v)}/dia: sem esperada {quando(lv, v)} · com esperada {quando(lv + ec, v)}")
    L.append("")

    # por bodega
    L.append("*🏬 Por bodega (ritmo médio)*")
    linhas = []
    for k in KS:
        for b in BODS:
            dem = ritmo[k]["Médio"] * share[k][b]
            lv, ec = livre[(k, b)], esp[(k, b)]
            dias_sem = lv / dem if dem > 0 else 999
            if k == "r" or dias_sem < 21:
                fl = f" (fila {fmt(fila[(k, b)])})" if fila[(k, b)] else ""
                linhas.append((dias_sem, f"{NOME_CURTO[k]} {b}: livre {fmt(lv)}{fl} · a caminho {fmt(ec)} → sem esperada {quando(lv, dem)} · com esperada {quando(lv + ec, dem)}"))
    for _, t in sorted(linhas, key=lambda x: x[0]):
        L.append(t)
    if not linhas:
        L.append("Nenhuma bodega com menos de 21 dias de estoque")
    L.append("")

    # pontos de atenção automáticos
    at = []
    dif = [f"{NOME_CURTO[k]} {b} ({fmt(st[k]['bod'][b][0])} x {fmt(mel['bodegas'][b][k][0])})"
           for k in KS for b in BODS if abs(st[k]["bod"][b][0] - mel["bodegas"][b][k][0]) > 50]
    at.append("Estoque Shopify x Melonn: " + ("batem (diferença de até 50 un. por bodega)" if not dif else "diferença em " + ", ".join(dif)))
    infl = {k: ritmo[k]["Médio"] / ritmo[k]["Mínimo"] for k in KS if ritmo[k]["Mínimo"]}
    if infl and max(infl.values()) > 1.6:
        at.append("O ritmo médio está bem acima do mínimo (" + " · ".join(f"{NOME_CURTO[k]} " + f"{v:.1f}".replace(".", ",") + "×" for k, v in infl.items()) + "): semana com pico de vendas, datas do médio ficam pessimistas")
    L.append("*⚠️ Pontos de atenção*")
    L.extend(at)
    L.append("")
    L.append("*🚨 Leitura*")
    L.append("(escrever aqui 3 a 5 prioridades a partir dos números acima)")
    print("\n".join(L))


if __name__ == "__main__":
    main()
