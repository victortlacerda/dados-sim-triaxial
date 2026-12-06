"""
Modelos constitutivos em p'-q para compressão triaxial axissimétrica
(convenção: compressão positiva; p' = (σ1'+2σ3')/3, q = σ1-σ3;
εv = ε1+2ε3, εs = 2/3 (ε1-ε3); pares conjugados (p', εv) e (q, εs)).

Modelos (formulação do Material Models Manual do PLAXIS):
  MC       Mohr-Coulomb, elástico linear perfeitamente plástico
  HS       Hardening Soil: endurecimento cisalhante hiperbólico + cap
  HSsmall  HS + rigidez a pequenas deformações (G0, γ0.7)
  SS       Soft Soil: cap tipo Cam-Clay modificado (λ*, κ*) + linha MC
  SSC      Soft Soil Creep: deformação irreversível por fluência (μ*) + linha MC

Cada modelo expõe:
  iniciar(p, q)            -> estado (dict)
  elastico(s)              -> (K, G)
  superficies(s)           -> lista de (nome, f_rel, a, r, H)
                              a = ∂f/∂(p,q), r = direção de fluxo, H = módulo de endurecimento
  viscoso(s, dt)           -> incremento de deformação viscosa (dεv, dεs)
  atualizar(s, dl, dvis)   -> atualiza as variáveis de endurecimento
  corrigir(s)              -> corrige deriva (estado fora da superfície)
"""
import math
import numpy as np

PREF = 100.0  # kPa


def M_mc(phi_graus):
    s = math.sin(math.radians(phi_graus))
    return 6 * s / (3 - s)


def M_cap_soft_soil(K0nc, nu_ur, lam, kap):
    """M do cap do Soft Soil / SSC em função de K0nc (Material Models Manual, PLAXIS)."""
    r = lam / kap
    t1 = ((1 - K0nc) / (1 + 2 * K0nc)) ** 2
    t2 = (1 - K0nc) * (1 - 2 * nu_ur) * (r - 1) / (
        (1 + 2 * K0nc) * (1 - 2 * nu_ur) * r - (1 - K0nc) * (1 + nu_ur))
    return 3 * math.sqrt(t1 + t2)


class _BaseMC:
    """Superfície de ruptura de Mohr-Coulomb em compressão triaxial (perfeitamente plástica)."""

    def _init_mc(self, phi, c, psi):
        self.phi, self.c, self.psi = phi, c, psi
        sphi = math.sin(math.radians(phi))
        self.Mf = M_mc(phi)
        self.kf = 6 * c * math.cos(math.radians(phi)) / (3 - sphi)
        self.Mpsi = M_mc(psi)

    def _sup_mc(self, s):
        p, q = s['p'], s['q']
        f = q - self.Mf * p - self.kf
        return ('mc', f / max(p, 1.0), np.array([-self.Mf, 1.0]), np.array([-self.Mpsi, 1.0]), 0.0)

    def _corrigir_mc(self, s):
        lim = self.Mf * s['p'] + self.kf
        if s['q'] > lim:
            s['q'] = lim

    viscoso = lambda self, s, dt: np.zeros(2)


# --------------------------------------------------------------------------------------
class MC(_BaseMC):
    nome = 'MC'

    def __init__(self, E, nu, phi, c=0.0, psi=0.0):
        self.E, self.nu = E, nu
        self._init_mc(phi, c, psi)

    def iniciar(self, p, q=0.0):
        return dict(p=p, q=q)

    def elastico(self, s):
        return self.E / (3 * (1 - 2 * self.nu)), self.E / (2 * (1 + self.nu))

    def superficies(self, s):
        return [self._sup_mc(s)]

    def atualizar(self, s, dl, dvis):
        pass

    def corrigir(self, s):
        self._corrigir_mc(s)


# --------------------------------------------------------------------------------------
class HS(_BaseMC):
    nome = 'HS'

    def __init__(self, phi, c, psi, E50ref, Eoedref, Eurref, nu_ur=0.2, m=1.0, Rf=0.9,
                 K0nc=None, alpha=None, beta=None, pref=PREF, cap=True):
        self._init_mc(phi, c, psi)
        self.E50ref, self.Eoedref, self.Eurref = E50ref, Eoedref, Eurref
        self.nu, self.m, self.Rf, self.pref = nu_ur, m, Rf, pref
        self.sphi = math.sin(math.radians(phi))
        self.cot = c / math.tan(math.radians(phi)) if c > 0 else 0.0
        self.K0nc = 1 - self.sphi if K0nc is None else K0nc
        spsi = math.sin(math.radians(psi))
        self.sphi_cv = (self.sphi - spsi) / (1 - self.sphi * spsi)
        self.alpha, self.beta, self.cap = alpha, beta, cap

    # rigidez dependente da tensão confinante (σ3')
    def _fator(self, s3, ref_e=None):
        x = max(s3 + self.cot, 0.5) / (self.pref + self.cot)
        return x ** self.m

    def _s3(self, p, q):
        return p - q / 3.0

    def Eur(self, p, q):
        return self.Eurref * self._fator(self._s3(p, q))

    def E50(self, p, q):
        return self.E50ref * self._fator(self._s3(p, q))

    def qa(self, p, q):
        qf = 2 * self.sphi / (1 - self.sphi) * (max(self._s3(p, q), 0.5) + self.cot)
        return qf / self.Rf

    def fbar(self, p, q):
        qa = self.qa(p, q)
        if q >= 0.999 * qa:
            q = 0.999 * qa
        return qa / self.E50(p, q) * q / (qa - q) - 2 * q / self.Eur(p, q)

    def iniciar(self, p, q=0.0):
        s = dict(p=p, q=q, es_tot=0.0)
        s['gp'] = max(self.fbar(p, q), 0.0)
        s['pp'] = self._rho(p, q)
        return s

    def _rho(self, p, q):
        ps = p + self.cot
        return math.sqrt(ps * ps + (q / self.alpha) ** 2)

    def elastico(self, s):
        E = self.Eur(s['p'], s['q'])
        return E / (3 * (1 - 2 * self.nu)), E / (2 * (1 + self.nu))

    def _sinpsi_m(self, p, q):
        s3 = max(self._s3(p, q) + self.cot, 1e-6)
        sphim = q / (2 * s3 + q)
        if self.psi <= 0:
            return math.sin(math.radians(self.psi))
        if sphim < 0.75 * self.sphi:
            return 0.0
        return max((sphim - self.sphi_cv) / (1 - sphim * self.sphi_cv), 0.0)

    def superficies(self, s):
        p, q = s['p'], s['q']
        out = []
        # endurecimento cisalhante
        f = self.fbar(p, q) - s['gp']
        h = 1e-6 * max(p, 1.0)
        a = np.array([(self.fbar(p + h, q) - self.fbar(p - h, q)) / (2 * h),
                      (self.fbar(p, q + h) - self.fbar(p, q - h)) / (2 * h)])
        spm = self._sinpsi_m(p, q)
        # dεvp = -sinψm dγp (compressão +); dγp = 2 dεsp - dεvp/3 = dλ
        r = np.array([-spm, (1 - spm / 3) / 2])
        out.append(('cis', f, a, r, 1.0))
        # cap (associado)
        if self.cap:
            rho = self._rho(p, q)
            ps = p + self.cot
            a2 = np.array([ps / rho, q / (self.alpha ** 2 * rho)])
            dpp_dev = self.pref / self.beta * (s['pp'] / self.pref) ** self.m
            out.append(('cap', (rho - s['pp']) / s['pp'], a2, a2.copy(), a2[0] * dpp_dev))
        out.append(self._sup_mc(s))
        return out

    def atualizar(self, s, dl, dvis):
        s['gp'] += dl.get('cis', 0.0)
        if 'cap' in dl and self.cap:
            rho = self._rho(s['p'], s['q'])
            dev = (s['p'] + self.cot) / rho * dl['cap']
            # εvpc = β/(1-m) (pp/pref)^(1-m)  ->  dpp = dεvpc·pref/β·(pp/pref)^m
            s['pp'] += dev * self.pref / self.beta * (s['pp'] / self.pref) ** self.m

    def corrigir(self, s):
        # superfície ativa no passo: a variável de endurecimento acompanha o estado (f = 0);
        # inativa: só impede que o estado fique fora dela
        self._corrigir_mc(s)
        at = s.get('_ativos', ())
        fb = self.fbar(s['p'], s['q'])
        s['gp'] = fb if 'cis' in at else max(s['gp'], fb)
        if self.cap:
            rho = self._rho(s['p'], s['q'])
            s['pp'] = rho if 'cap' in at else max(s['pp'], rho)


class HSsmall(HS):
    nome = 'HSsmall'

    def __init__(self, *args, G0ref=None, g07=1.5e-4, **kw):
        super().__init__(*args, **kw)
        self.G0ref, self.g07 = G0ref, g07

    def elastico(self, s):
        p, q = s['p'], s['q']
        Gur = self.Eur(p, q) / (2 * (1 + self.nu))
        G0 = self.G0ref * self._fator(self._s3(p, q))
        g = 1.5 * abs(s.get('es_tot', 0.0))   # γ = ε1-ε3 = 1,5 εs (carregamento monotônico)
        Gt = max(G0 * (self.g07 / (self.g07 + 0.385 * g)) ** 2, Gur)
        Et = 2 * Gt * (1 + self.nu)
        return Et / (3 * (1 - 2 * self.nu)), Gt


# --------------------------------------------------------------------------------------
class SoftSoil(_BaseMC):
    nome = 'SS'

    def __init__(self, phi, c, psi, lam, kap, nu_ur=0.15, K0nc=None, M=None):
        self._init_mc(phi, c, psi)
        self.lam, self.kap, self.nu = lam, kap, nu_ur
        self.K0nc = 1 - math.sin(math.radians(phi)) if K0nc is None else K0nc
        self.M = M_cap_soft_soil(self.K0nc, nu_ur, lam, kap) if M is None else M
        self.cot = c / math.tan(math.radians(phi)) if c > 0 else 0.0

    def iniciar(self, p, q=0.0, OCR=1.0):
        s = dict(p=p, q=q)
        s['pp'] = self.peq(p, q) * OCR
        return s

    def peq(self, p, q):
        pe = p + self.cot
        return q * q / (self.M ** 2 * pe) + pe

    def elastico(self, s):
        K = max(s['p'] + self.cot, 1.0) / self.kap
        return K, 3 * K * (1 - 2 * self.nu) / (2 * (1 + self.nu))

    def _grad(self, s):
        pe = s['p'] + self.cot
        q = s['q']
        return np.array([1 - q * q / (self.M ** 2 * pe * pe), 2 * q / (self.M ** 2 * pe)])

    def superficies(self, s):
        a = self._grad(s)
        f = (self.peq(s['p'], s['q']) - s['pp']) / s['pp']
        H = a[0] * s['pp'] / (self.lam - self.kap)
        return [('cap', f, a, a.copy(), H), self._sup_mc(s)]

    def atualizar(self, s, dl, dvis):
        if 'cap' in dl:
            dev = self._grad(s)[0] * dl['cap']
            s['pp'] *= math.exp(dev / (self.lam - self.kap))

    def corrigir(self, s):
        self._corrigir_mc(s)
        pe = self.peq(s['p'], s['q'])
        s['pp'] = pe if 'cap' in s.get('_ativos', ()) else max(s['pp'], pe)


class SoftSoilCreep(SoftSoil):
    nome = 'SSC'

    def __init__(self, *args, mu=0.004, tau=1.0, **kw):
        super().__init__(*args, **kw)
        self.mu, self.tau = mu, tau  # τ em dias

    def superficies(self, s):
        return [self._sup_mc(s)]   # toda deformação irreversível de compressão é fluência

    def viscoso(self, s, dt):
        n = (self.lam - self.kap) / self.mu
        taxa = self.mu / self.tau * (self.peq(s['p'], s['q']) / s['pp']) ** n   # dεvc/dt
        a = self._grad(s)
        dev = taxa * dt
        return np.array([dev, dev * a[1] / a[0]])

    def atualizar(self, s, dl, dvis):
        s['pp'] *= math.exp(dvis[0] / (self.lam - self.kap))

    def corrigir(self, s):
        self._corrigir_mc(s)
