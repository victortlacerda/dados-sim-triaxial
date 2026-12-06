"""Sobrepõe as curvas do PLAXIS (resultados/plaxis_*.csv) às do simulador e mede o erro.

Saídas em resultados/: validacao_plaxis.png, validacao_plaxis.csv (erros por caso) e validacao_plaxis.md.
Erro de q e de Δu: máximo de |PLAXIS − simulador| / máx(q do simulador), para ε1 entre 0,01% e 20%.
"""
import csv
import os
import sys

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from ensaio import ensaio, grade_e1  # noqa: E402
import parametros as P  # noqa: E402

RES = os.path.join(AQUI, "resultados")
NOMES = ["MC", "HS", "HSsmall", "SS", "SSC"]
COR = {"MC": "#f47230", "HS": "#1566d1", "HSsmall": "#00b894", "SS": "#f2a600", "SSC": "#ee7fac"}
META = 0.02

try:
    AL, BE, _ = P.calibrar_cap_hs()
except Exception:  # noqa: BLE001 - sem scipy: valores já calibrados
    AL, BE = 0.83220, 0.068875


def ler(caso):
    p = os.path.join(RES, f"plaxis_{caso}.csv")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["fase"].startswith("Cis_")]
    if not rows:
        return None
    a = {k: np.array([float(r[k]) for r in rows]) for k in ("eps1", "epsv", "p_ef", "q", "du_pexcess", "du_total")}
    o = np.argsort(a["eps1"])
    return {k: v[o] for k, v in a.items()}


g = grade_e1(P.E1MAX if hasattr(P, "E1MAX") else 0.20)
erros = []
fig, ax = plt.subplots(2, 4, figsize=(15, 7.6), constrained_layout=True)
for n in NOMES:
    for linha, ens in enumerate(("CD", "CU")):
        sim = ensaio(P.modelos(AL, BE, 200.0)[n], 200.0, ens, grade=g,
                     taxa_dia=P.TAXA_CD if ens == "CD" else P.TAXA_CU)
        e_s, q_s, ev_s, p_s, du_s = sim[:, 0], sim[:, 4], sim[:, 1], sim[:, 3], sim[:, 5]
        c = COR[n]
        a0, a1, a2, a3 = ax[linha]
        a0.plot(e_s * 100, q_s, color=c, lw=1.6, label=f"{n} simulador")
        a1.plot(e_s * 100, (ev_s if ens == "CD" else du_s) * (100 if ens == "CD" else 1), color=c, lw=1.6)
        m = e_s > 0
        a2.plot(e_s[m] * 100, q_s[m] / e_s[m] / 1000, color=c, lw=1.6)
        a3.plot(p_s, q_s, color=c, lw=1.6)
        px = ler(f"{n}_{ens}")
        if px is None:
            erros.append(dict(caso=f"{n}_{ens}", status="sem resultado do PLAXIS"))
            continue
        a0.plot(px["eps1"] * 100, px["q"], "o", ms=3, mfc="none", mec=c, label=f"{n} PLAXIS")
        y = px["epsv"] * 100 if ens == "CD" else px["du_pexcess"]
        a1.plot(px["eps1"] * 100, y, "o", ms=3, mfc="none", mec=c)
        mm = px["eps1"] > 1e-7
        a2.plot(px["eps1"][mm] * 100, px["q"][mm] / px["eps1"][mm] / 1000, "o", ms=3, mfc="none", mec=c)
        a3.plot(px["p_ef"], px["q"], "o", ms=3, mfc="none", mec=c)
        sel = (px["eps1"] >= 1e-4) & (px["eps1"] <= 0.2)
        qref = q_s.max()
        eq = np.max(np.abs(px["q"][sel] - np.interp(px["eps1"][sel], e_s, q_s))) / qref
        d = dict(caso=f"{n}_{ens}", status="ok", erro_q=eq,
                 q20_plaxis=float(px["q"][-1]), q20_sim=float(q_s[-1]), eps1_final=float(px["eps1"][-1]))
        if ens == "CU":
            d["erro_du"] = np.max(np.abs(px["du_pexcess"][sel] - np.interp(px["eps1"][sel], e_s, du_s))) / qref
            d["du_pexcess_x_total"] = float(np.max(np.abs(px["du_pexcess"] - px["du_total"])))
        else:
            d["erro_ev_pp"] = float(np.max(np.abs(px["epsv"][sel] - np.interp(px["eps1"][sel], e_s, ev_s))) * 100)
        d["passa"] = bool(eq < META and d.get("erro_du", 0) < META)
        erros.append(d)

tit = [["CD: q × ε₁", "CD: εv × ε₁ (%)", "CD: E'sec (MPa)", "CD: p'–q"],
       ["CU: q × ε₁", "CU: Δu × ε₁ (kPa)", "CU: Eu,sec (MPa)", "CU: p'–q"]]
for i in range(2):
    for j in range(4):
        a = ax[i, j]
        a.set_title(tit[i][j], loc="left", fontsize=10)
        a.grid(color="#e6e6e6", lw=0.6)
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
        if j == 2:
            a.set_xscale("log"); a.set_xlim(1e-3, 20); a.set_ylim(bottom=0)
        if j < 3:
            a.set_xlabel("ε₁ (%)")
        else:
            a.set_xlabel("p' (kPa)"); a.set_ylabel("q (kPa)")
ax[0, 0].legend(frameon=False, fontsize=7, ncol=2)
fig.suptitle("Validação: simulador (linhas) × PLAXIS SoilTest (círculos) — σ3' = 200 kPa",
             x=0.01, ha="left")
fig.savefig(os.path.join(RES, "validacao_plaxis.png"), dpi=160)

campos = sorted({k for d in erros for k in d}, key=lambda k: ["caso", "status", "passa"].index(k)
                if k in ("caso", "status", "passa") else 9)
with open(os.path.join(RES, "validacao_plaxis.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=campos)
    w.writeheader()
    w.writerows(erros)
with open(os.path.join(RES, "validacao_plaxis.md"), "w", encoding="utf-8") as f:
    f.write(f"# Validação simulador × PLAXIS SoilTest (meta: erro < {META:.0%} de q máx)\n\n")
    f.write("| caso | erro q | erro Δu | εv (p.p.) | q 20% PLAXIS | q 20% simulador | passa |\n|---|---|---|---|---|---|---|\n")
    for d in erros:
        if d["status"] != "ok":
            f.write(f"| {d['caso']} | {d['status']} | | | | | |\n")
            continue
        f.write(f"| {d['caso']} | {d['erro_q']:.1%} | {d.get('erro_du', float('nan')):.1%} | "
                f"{d.get('erro_ev_pp', float('nan')):.2f} | {d['q20_plaxis']:.1f} | {d['q20_sim']:.1f} | "
                f"{'sim' if d['passa'] else 'não'} |\n")
for d in erros:
    print(d)
