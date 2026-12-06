"""
Driver de ensaio no ponto de tensão (integração explícita com passos pequenos,
multi-superfície de Koiter e controle misto de deformação/tensão).

Modos:
  'CD'   drenado, σ3' constante            (dp' = dq/3)
  'CU'   não drenado, εv = 0               (Δu = Δp_total - Δp' = q/3 - (p' - p0'))
  'oedo' edométrico, ε3 = 0
"""
import numpy as np

J1 = np.array([1.0, 2.0 / 3.0])   # (dεv, dεs) por dε1
J3 = np.array([2.0, -2.0 / 3.0])  # (dεv, dεs) por dε3
C_DREN = np.array([1.0, -1.0 / 3.0])


def grade_e1(e1_max=0.20, n_log=1500, de_lin=2e-5):
    a = np.logspace(-7, -3, n_log)
    b = np.arange(1e-3 + de_lin, e1_max + de_lin / 2, de_lin)
    return np.concatenate([[0.0], a, b])


def passo(modelo, s, modo, de1, dt):
    K, G = modelo.elastico(s)
    De = np.array([[K, 0.0], [0.0, 3.0 * G]])
    dvis = modelo.viscoso(s, dt)
    sups = [x for x in modelo.superficies(s) if x[1] >= -1e-9]
    while True:
        n = len(sups)
        if n:
            A = np.array([x[2] for x in sups])
            R = np.array([x[3] for x in sups]).T
            Mm = A @ De @ R + np.diag([x[4] for x in sups])
            Minv = np.linalg.pinv(Mm)
            Dep = De - De @ R @ Minv @ A @ De
        else:
            Dep = De
        if modo == 'CD':
            de3 = -(C_DREN @ Dep @ (J1 * de1 - dvis)) / (C_DREN @ Dep @ J3)
        elif modo == 'CU':
            de3 = -de1 / 2.0
        elif modo == 'oedo':
            de3 = 0.0
        else:
            raise ValueError(modo)
        de = J1 * de1 + J3 * de3
        dstar = de - dvis
        dl = {}
        if n:
            lam = Minv @ A @ De @ dstar
            if (lam < 0).any():
                sups.pop(int(np.argmin(lam)))
                continue
            dl = {x[0]: lam[i] for i, x in enumerate(sups)}
        break
    ds = Dep @ dstar
    s['p'] += ds[0]
    s['q'] += ds[1]
    s['es_tot'] = s.get('es_tot', 0.0) + de[1]
    modelo.atualizar(s, dl, dvis)
    s['_ativos'] = tuple(k for k, v in dl.items() if v > 0)
    modelo.corrigir(s)
    return de, dvis


def ensaio(modelo, p0, modo, e1_max=0.20, taxa_dia=None, q0=0.0, grade=None, **kw_ini):
    """taxa_dia: velocidade axial (1/dia), necessária só para o SSC."""
    s = modelo.iniciar(p0, q0, **kw_ini)
    e = grade if grade is not None else grade_e1(e1_max)
    taxa = taxa_dia if taxa_dia else 1.0
    out = np.zeros((len(e), 6))  # e1, ev, es, p, q, du
    ev = es = 0.0
    out[0] = [0, 0, 0, s['p'], s['q'], 0]
    for i in range(1, len(e)):
        de1 = e[i] - e[i - 1]
        de, _ = passo(modelo, s, modo, de1, de1 / taxa)
        ev += de[0]
        es += de[1]
        du = (p0 + (s['q'] - q0) / 3.0 - s['p']) if modo == 'CU' else 0.0
        out[i] = [e[i], ev, es, s['p'], s['q'], du]
    return out
