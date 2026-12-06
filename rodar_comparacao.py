"""Triaxial CD e CU com MC, HS, HSsmall, SS e SSC: curvas, CSV e figura."""
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from parametros import *
from ensaio import ensaio, grade_e1

S3 = 200.0
E1MAX = 0.20
NOMES = ['MC', 'HS', 'HSsmall', 'SS', 'SSC']
CORES = {'MC': '#f47230', 'HS': '#1566d1', 'HSsmall': '#00b894', 'SS': '#f2a600', 'SSC': '#ee7fac'}
TRACOS = {'MC': (0, (6, 2)), 'HS': '-', 'HSsmall': (0, (1.5, 1.5)), 'SS': '-', 'SSC': (0, (6, 2, 1.5, 2))}

AL, BE, _ = calibrar_cap_hs()
mods = modelos(AL, BE, S3)
g = grade_e1(E1MAX)
res = {}
for modo, taxa in (('CD', TAXA_CD), ('CU', TAXA_CU)):
    for n in NOMES:
        res[(modo, n)] = ensaio(modelos(AL, BE, S3)[n], S3, modo, grade=g, taxa_dia=taxa)

# SSC: efeito da velocidade no CU
taxas = {'0,1 %/h': 0.001 * 24, '1 %/h': 0.01 * 24, '10 %/h': 0.1 * 24}
ssc_taxa = {k: ensaio(modelos(AL, BE, S3)['SSC'], S3, 'CU', grade=g, taxa_dia=v) for k, v in taxas.items()}

# ---------------- CSV
with open('curvas_triaxial.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['ensaio', 'modelo', 'eps1', 'epsv', 'p_ef_kPa', 'q_kPa', 'du_kPa', 'Esec_kPa'])
    for (modo, n), r in res.items():
        for row in r[1:]:
            w.writerow([modo, n, f'{row[0]:.6e}', f'{row[1]:.6e}', f'{row[3]:.3f}', f'{row[4]:.3f}',
                        f'{row[5]:.3f}', f'{row[4] / row[0]:.2f}'])


def interp(r, e):
    return float(np.interp(e, r[:, 0], r[:, 4]))


def e50(r):
    qmax = r[:, 4].max()
    i = np.argmax(r[:, 4] >= qmax / 2)
    return r[i, 4] / r[i, 0]


resumo = []
for n in NOMES:
    cd, cu = res[('CD', n)], res[('CU', n)]
    iu = np.argmax(cu[:, 4])
    resumo.append(dict(
        modelo=n,
        CD_q5=interp(cd, 0.05), CD_q20=cd[-1, 4], CD_ev20=cd[-1, 1] * 100, CD_E50=e50(cd),
        CD_E001=interp(cd, 1e-4) / 1e-4,
        CU_su=cu[:, 4].max() / 2, CU_e_pico=cu[iu, 0] * 100, CU_du=cu[iu, 5], CU_Af=cu[iu, 5] / cu[iu, 4],
        CU_pf=cu[iu, 3], CU_E50=e50(cu), CU_E001=interp(cu, 1e-4) / 1e-4,
    ))
with open('resumo_triaxial.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(resumo[0]))
    w.writeheader()
    for d in resumo:
        w.writerow({k: (f'{v:.4g}' if isinstance(v, float) else v) for k, v in d.items()})
for d in resumo:
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in d.items()})
su = {k: r[:, 4].max() / 2 for k, r in ssc_taxa.items()}
print('SSC su por velocidade:', {k: round(v, 2) for k, v in su.items()},
      'ganho/década:', round((su['10 %/h'] / su['0,1 %/h']) ** 0.5 - 1, 4))

# ---------------- Figura
plt.rcParams.update({'font.size': 9, 'axes.edgecolor': '#9c9c9c', 'axes.linewidth': 0.8,
                     'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': '#e6e6e6', 'grid.linewidth': 0.6,
                     'xtick.color': '#555', 'ytick.color': '#555', 'axes.labelcolor': '#222'})
fig, ax = plt.subplots(2, 4, figsize=(15, 7.6), constrained_layout=True)


def linha(a, x, y, n, **kw):
    a.plot(x, y, color=CORES[n], ls=TRACOS[n], lw=1.8, label=n, **kw)


for n in NOMES:
    cd, cu = res[('CD', n)], res[('CU', n)]
    m = cd[:, 0] > 0
    linha(ax[0, 0], cd[:, 0] * 100, cd[:, 4], n)
    linha(ax[0, 1], cd[:, 0] * 100, cd[:, 1] * 100, n)
    linha(ax[0, 2], cd[m, 0] * 100, cd[m, 4] / cd[m, 0] / 1000, n)
    linha(ax[0, 3], cd[:, 3], cd[:, 4], n)
    linha(ax[1, 0], cu[:, 0] * 100, cu[:, 4], n)
    linha(ax[1, 1], cu[:, 0] * 100, cu[:, 5], n)
    linha(ax[1, 2], cu[m, 0] * 100, cu[m, 4] / cu[m, 0] / 1000, n)
    linha(ax[1, 3], cu[:, 3], cu[:, 4], n)

pp = np.linspace(0, 420, 50)
for a in (ax[0, 3], ax[1, 3]):
    a.plot(pp, M_mc_ := mods['MC'].Mf * pp, color='#9c9c9c', lw=0.9, ls=':', zorder=0)
    a.text(415, mods['MC'].Mf * 415 - 45, f"linha de ruptura\n(φ' = {PHI:.0f}°)", color='#666', fontsize=8,
           ha='right')
ax[0, 3].plot([S3, S3 + 150], [0, 450], color='#9c9c9c', lw=0.9, ls='--', zorder=0)
ax[0, 3].text(S3 + 30, 30, 'TTE (1:3)', color='#666', fontsize=8)

tit = [["CD: q × ε₁", "CD: εv × ε₁ (+ compressão)", "CD: módulo secante E' = q/ε₁", "CD: trajetória p'–q"],
       ["CU: q × ε₁", "CU: Δu × ε₁", "CU: módulo secante Eu = q/ε₁", "CU: trajetória de tensões efetivas"]]
xl = [['ε₁ (%)', 'ε₁ (%)', 'ε₁ (%, log)', "p' (kPa)"], ['ε₁ (%)', 'ε₁ (%)', 'ε₁ (%, log)', "p' (kPa)"]]
yl = [['q (kPa)', 'εv (%)', "E'sec (MPa)", 'q (kPa)'], ['q (kPa)', 'Δu (kPa)', 'Eu,sec (MPa)', 'q (kPa)']]
for i in range(2):
    for j in range(4):
        a = ax[i, j]
        a.set_title(tit[i][j], loc='left', fontsize=10, color='#222')
        a.set_xlabel(xl[i][j]); a.set_ylabel(yl[i][j])
        if j == 2:
            a.set_xscale('log'); a.set_xlim(1e-5, 20)
            a.set_ylim(bottom=0)
        if j == 3:
            a.set_xlim(0, 420); a.set_ylim(0, 420); a.set_aspect('equal')
ax[0, 0].legend(frameon=False, loc='lower right', fontsize=8.5, handlelength=3)
fig.suptitle(f"Triaxial CID e CIU em argila mole NC, σ3' = {S3:.0f} kPa — MC, HS, HSsmall, Soft Soil e SSC "
             f"(simulação no ponto de tensão; CU a 1 %/h e CD a 0,1 %/h para o SSC)", fontsize=11, x=0.01,
             ha='left', color='#222')
fig.savefig('comparacao_triaxial_5modelos.png', dpi=160)

# Figura 2: SSC × velocidade (CU)
fig2, b = plt.subplots(1, 2, figsize=(9.5, 3.8), constrained_layout=True)
cor_t = {'0,1 %/h': '#9dc8f7', '1 %/h': '#519ced', '10 %/h': '#0f4a96'}
for k, r in ssc_taxa.items():
    b[0].plot(r[:, 0] * 100, r[:, 4], color=cor_t[k], lw=1.8, label=k)
    b[1].plot(r[:, 3], r[:, 4], color=cor_t[k], lw=1.8, label=k)
b[1].plot(pp, mods['MC'].Mf * pp, color='#9c9c9c', lw=0.9, ls=':')
b[0].set_title('SSC, CU: q × ε₁ por velocidade', loc='left', fontsize=10)
b[1].set_title("SSC, CU: trajetória p'–q", loc='left', fontsize=10)
b[0].set_xlabel('ε₁ (%)'); b[0].set_ylabel('q (kPa)')
b[1].set_xlabel("p' (kPa)"); b[1].set_ylabel('q (kPa)'); b[1].set_xlim(0, 220); b[1].set_ylim(0, 220)
b[1].set_aspect('equal')
b[0].legend(frameon=False, title='ε̇₁', loc='lower right')
fig2.savefig('ssc_velocidade_cu.png', dpi=160)
