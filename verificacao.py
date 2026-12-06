"""Verificações contra soluções fechadas. Rodar: python verificacao.py"""
import math
import numpy as np
from parametros import *
from ensaio import ensaio, grade_e1
from modelos import M_mc

AL, BE, _ = calibrar_cap_hs()
ok = True


def checa(nome, erro, tol):
    global ok
    passou = erro < tol
    ok &= passou
    print(f"{'OK ' if passou else 'FALHOU'} {nome}: erro = {erro:.2e} (tol {tol:.0e})")


s3 = 200.0
g = grade_e1(0.15, n_log=300, de_lin=1e-5)

# 1) HS sem cap, CD: hipérbole exata ε1 = qa/(2E50)·q/(qa-q) (ψm = 0)
hs = HS(PHI, C, PSI, E50_REF, EOED_REF, EUR_REF, nu_ur=NU_HS, m=M_EXP, Rf=RF,
        K0nc=K0NC, alpha=AL, beta=BE, cap=False)
r = ensaio(hs, s3, 'CD', grade=g)
qa = 2 * math.sin(math.radians(PHI)) / (1 - math.sin(math.radians(PHI))) * s3 / RF
E50 = E50_REF * s3 / PREF
qq = r[:, 4]
sel = qq < 0.95 * RF * qa
e1_an = qa / (2 * E50) * qq[sel] / (qa - qq[sel])
checa('HS (sem cap) CD = hipérbole de Duncan-Chang/Schanz', np.max(np.abs(r[sel, 0] - e1_an) / np.maximum(r[sel, 0], 1e-6)), 2e-3)

# 2) MC, CU: trajetória vertical e su = M p0 / 2
mc = MC(E50_REF * s3 / PREF, NU_MC, PHI)
r = ensaio(mc, s3, 'CU', grade=g)
checa("MC CU: p' constante", np.max(np.abs(r[:, 3] - s3)) / s3, 1e-9)
checa('MC CU: su = M·p0/2', abs(r[-1, 4] / 2 / (M_mc(PHI) * s3 / 2) - 1), 1e-6)

# 3) SS, CU: trajetória fechada no cap (εve = -εvp) até a linha MC
ss = SoftSoil(PHI, C, PSI, LAM, KAP, nu_ur=NU_SS, K0nc=K0NC)
r = ensaio(ss, s3, 'CU', grade=g)
p, q = r[:, 3], r[:, 4]
antes = q < 0.98 * ss.Mf * p
pp = s3 * (s3 / p[antes]) ** (KAP / (LAM - KAP))
q_an = np.sqrt(np.maximum(ss.M ** 2 * p[antes] * (pp - p[antes]), 0))
checa('SS CU: trajetória analítica do cap', np.max(np.abs(q[antes] - q_an)) / s3, 2e-3)

# 4) Normalização (m = 1 e NC): q/σ3' independe de σ3'
for nome in ['HS', 'SS', 'SSC']:
    res = []
    for sig in (100.0, 400.0):
        m = modelos(AL, BE, sig)[nome]
        rr = ensaio(m, sig, 'CU', grade=g, taxa_dia=TAXA_CU)
        res.append(rr[:, 4] / sig)
    checa(f'{nome} CU: q/σ3 normalizado (100 × 400 kPa)', np.max(np.abs(res[0] - res[1])), 2e-3)

print('\nTODAS PASSARAM' if ok else '\nHÁ FALHAS')
