"""Argila mole normalmente adensada: um conjunto coerente de parâmetros para os 5 modelos."""
import math
import numpy as np
from scipy.optimize import fsolve
from modelos import MC, HS, HSsmall, SoftSoil, SoftSoilCreep, PREF
from ensaio import ensaio

PHI, C, PSI = 25.0, 0.0, 0.0
LAM, KAP, MU = 0.10, 0.025, 0.004          # λ*, κ*, μ* (SS / SSC)
NU_SS = 0.15                               # νur padrão do SS/SSC
NU_HS = 0.20                               # νur padrão do HS
M_EXP = 1.0                                # expoente m (argila)
EOED_REF = PREF / LAM                      # 1000 kPa
EUR_REF = 3 * PREF * (1 - 2 * NU_HS) / KAP # 7200 kPa
E50_REF = 1.25 * EOED_REF                  # 1250 kPa (adotado)
G0_REF = 4.0 * EUR_REF / (2 * (1 + NU_HS))  # 12 000 kPa (G0/Gur = 4)
G07 = 1.5e-4
RF = 0.9
NU_MC = 0.30
K0NC = 1 - math.sin(math.radians(PHI))
TAXA_CU = 0.01 * 24     # 1 %/h em 1/dia
TAXA_CD = 0.001 * 24    # 0,1 %/h em 1/dia


def _hs_base(alpha, beta, cls=HS, **kw):
    return cls(PHI, C, PSI, E50_REF, EOED_REF, EUR_REF, nu_ur=NU_HS, m=M_EXP, Rf=RF,
               K0nc=K0NC, alpha=alpha, beta=beta, **kw)


def calibrar_cap_hs(sv0=100.0, sv1=400.0):
    """α e β tais que o edométrico NC dê K0 = K0nc e Eoed tangente = Eoedref·(σ1/pref)^m."""
    def resid(x):
        al, be = x
        if al <= 0.05 or be <= 1e-4:
            return [1e3, 1e3]
        m = _hs_base(al, be)
        p0 = sv0 * (1 + 2 * K0NC) / 3
        q0 = sv0 * (1 - K0NC)
        e = np.linspace(0, 0.15, 3001)
        r = ensaio(m, p0, 'oedo', grade=e, q0=q0)
        sv = r[:, 3] + 2 * r[:, 4] / 3
        sh = r[:, 3] - r[:, 4] / 3
        i = np.searchsorted(sv, sv1)
        Eoed = (sv[i + 1] - sv[i - 1]) / (e[i + 1] - e[i - 1])
        Eoed_alvo = EOED_REF * (sv[i] / PREF) ** M_EXP
        return [sh[i] / sv[i] - K0NC, Eoed / Eoed_alvo - 1]
    al, be = fsolve(resid, [0.8, 0.07], xtol=1e-7)
    return al, be, resid([al, be])


def modelos(alpha, beta, sigma3):
    E_mc = E50_REF * (sigma3 / PREF) ** M_EXP      # MC calibrado no E50 do confinamento do ensaio
    return {
        'MC': MC(E_mc, NU_MC, PHI, C, PSI),
        'HS': _hs_base(alpha, beta),
        'HSsmall': _hs_base(alpha, beta, cls=HSsmall, G0ref=G0_REF, g07=G07),
        'SS': SoftSoil(PHI, C, PSI, LAM, KAP, nu_ur=NU_SS, K0nc=K0NC),
        'SSC': SoftSoilCreep(PHI, C, PSI, LAM, KAP, nu_ur=NU_SS, K0nc=K0NC, mu=MU, tau=1.0),
    }
