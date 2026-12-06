"""Triaxial CD e CU no PLAXIS 2D (servidor de scripts) para validar o simulador do dados-sim-triaxial.

Modelo: elemento axissimétrico 1 × 1 m (eixo em x = 0), sem peso próprio.
  Fase 0  Initial (K0 procedure, tensões nulas)
  Fase 1  Adensamento: σ' = 200 kPa no topo e na lateral (drenado), 1 dia
  Fase 2  Cis_0: ε1 até 0,05 %   (deslocamento prescrito no topo; carga do topo desativada)
  Fase 3  Cis_1: ε1 até 0,5 %
  Fase 4  Cis_2: ε1 até 20 %
  Lateral com σ3 total constante; base vertical fixa; topo livre na horizontal (sem atrito).
  CU: adensamento com o material drenado; no cisalhamento o solo troca para o mesmo material em Undrained (A)
      (as variáveis de estado do modelo são mantidas).
  Tempo das fases pela velocidade (só o SSC usa): CU 1 %/h, CD 0,1 %/h.

Uso (Python do PLAXIS):
  python triaxial_plaxis.py                 roda os 10 casos que ainda não têm CSV
  python triaxial_plaxis.py --diag          só cria os materiais e grava os nomes aceitos
  python triaxial_plaxis.py --casos HS_CU,MC_CD
  python triaxial_plaxis.py --refazer       ignora CSVs existentes
Para parar entre casos: crie PARAR_triaxial.txt nesta pasta.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import time
import traceback
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, "resultados")
PROJETOS = os.path.join(AQUI, "projetos")
LOG = os.path.join(AQUI, "log_triaxial_plaxis.txt")
STATUS = os.path.join(AQUI, "status_triaxial_plaxis.json")
PARAR = os.path.join(AQUI, "PARAR_triaxial.txt")

EXE = r"C:\Program Files\Bentley\Plaxis2D\Plaxis2DXInput.exe"
PORTA = 10000
SENHAS = [os.path.join(AQUI, "senha_plaxis.txt"),
          os.path.join(AQUI, "..", "senha_plaxis.txt"),
          os.path.join(AQUI, "..", "..", "geo-dados-sim", "senha_plaxis.txt")]

# ----------------------------------------------------------------- parâmetros (iguais a parametros.py)
S3 = 200.0
PHI, C, PSI = 25.0, 0.0, 0.0
LAM, KAP, MU = 0.10, 0.025, 0.004
NU_SS, NU_HS, NU_MC = 0.15, 0.20, 0.30
EOED_REF, EUR_REF, E50_REF = 1000.0, 7200.0, 1250.0
G0_REF, G07 = 12000.0, 1.5e-4
M_EXP, RF, PREF = 1.0, 0.9, 100.0
K0NC = 0.5773817382593008            # 1 - sin 25°
E_MC = 2500.0                        # E50 em σ3' = 200 kPa
TAXA_H = {"CU": 0.01, "CD": 0.001}   # ε1 por hora
ALVOS = [0.0005, 0.005, 0.20]        # ε1 ao fim de Cis_0, Cis_1, Cis_2 (H = 1 m)
FRACAO = [0.02, 0.01, 0.005]         # fração máxima de carga por passo em cada fase de cisalhamento
T_ADENS = 1.0                        # dia

MODELOS = {
    "MC": dict(ids=("Mohr-Coulomb", 2), props=[
        (("ERef", "Eref"), E_MC), (("nu",), NU_MC)]),
    "HS": dict(ids=("Hardening Soil", "Hardening soil", 3), props=[
        (("E50ref", "E50Ref"), E50_REF), (("EoedRef", "Eoedref", "EOedRef"), EOED_REF),
        (("EurRef", "Euref", "EURRef", "Eurref"), EUR_REF), (("powerm", "m"), M_EXP),
        (("nu", "nuUR", "nuur", "nuUr"), NU_HS), (("pRef", "pref", "PRef"), PREF),
        (("K0nc", "K0NC", "K0Nc"), K0NC), (("Rf", "RF"), RF)]),
    "HSsmall": dict(ids=("HS small", "HSsmall", "Hardening Soil small", 4), props=[
        (("E50ref", "E50Ref"), E50_REF), (("EoedRef", "Eoedref", "EOedRef"), EOED_REF),
        (("EurRef", "Euref", "EURRef", "Eurref"), EUR_REF), (("powerm", "m"), M_EXP),
        (("nu", "nuUR", "nuur", "nuUr"), NU_HS), (("pRef", "pref", "PRef"), PREF),
        (("K0nc", "K0NC", "K0Nc"), K0NC), (("Rf", "RF"), RF),
        (("G0ref", "G0Ref", "G0REF"), G0_REF), (("gamma07", "gamma0_7", "Gamma07", "gamma_07"), G07)]),
    "SS": dict(ids=("Soft Soil", "Soft soil", 5), props=[
        (("lambdaModified", "lambdaStar", "LambdaModified", "lambda_star"), LAM),
        (("kappaModified", "kappaStar", "KappaModified", "kappa_star"), KAP),
        (("nu", "nuUR", "nuur", "nuUr"), NU_SS), (("K0nc", "K0NC", "K0Nc"), K0NC)]),
    "SSC": dict(ids=("Soft Soil Creep", "Soft soil creep", 6), props=[
        (("lambdaModified", "lambdaStar", "LambdaModified", "lambda_star"), LAM),
        (("kappaModified", "kappaStar", "KappaModified", "kappa_star"), KAP),
        (("muModified", "muStar", "MuModified", "mu_star"), MU),
        (("nu", "nuUR", "nuur", "nuUr"), NU_SS), (("K0nc", "K0NC", "K0Nc"), K0NC)]),
}
DRENAGEM = {"CD": ("Drained", 0), "CU": ("Undrained (A)", "Undrained A", 1)}
CASOS = [f"{m}_{e}" for m in MODELOS for e in ("CD", "CU")]


# ----------------------------------------------------------------- utilidades (mesmo estilo do plaxis2d-automacao)
class ErroPlaxis(RuntimeError):
    pass


def agora():
    return datetime.now().isoformat(timespec="seconds")


def escrever_log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{agora()} {msg}\n")
    print(msg, flush=True)


def tentar(log, rotulo, *opcoes):
    erros = []
    for i, fn in enumerate(opcoes):
        try:
            r = fn()
            log.append(f"{rotulo}: opção {i + 1}")
            return r
        except Exception as e:  # noqa: BLE001 - a API do PLAXIS levanta tipos variados
            erros.append(f"{type(e).__name__}: {e}")
    raise ErroPlaxis(f"{rotulo}: nenhuma opção funcionou -> " + " | ".join(erros))


def opcional(log, rotulo, *opcoes):
    try:
        return tentar(log, rotulo, *opcoes)
    except ErroPlaxis as e:
        log.append(f"[ignorado] {e}"[:500])
        return None


def definir(log, obj, nomes, valor):
    """setproperties recusa nome errado, então a primeira grafia aceita é a certa."""
    return tentar(log, f"{nomes[0]}={valor!r}", *[lambda n=n: obj.setproperties(n, valor) for n in nomes])


def _valor(x):
    return getattr(x, "value", x)


def status(dados):
    tmp = STATUS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"atualizado": agora(), **dados}, f, indent=1, ensure_ascii=False)
    os.replace(tmp, STATUS)


def ler_senha():
    for p in SENHAS:
        if os.path.exists(p):
            return open(p, encoding="utf-8").read().strip()
    raise SystemExit("senha_plaxis.txt não encontrado (procurei nesta pasta, na pasta acima e em geo-dados-sim).")


def conectar(senha, abrir=True, espera_max=600):
    """Conecta ao Input; se não responder, abre o PLAXIS com o servidor e espera o clique na licença."""
    from plxscripting.easy import new_server
    try:
        return new_server("localhost", PORTA, password=senha)
    except Exception:  # noqa: BLE001
        if not abrir:
            raise
    if not os.path.exists(EXE):
        raise SystemExit(f"Não achei {EXE}. Abra o PLAXIS 2D com o servidor de scripts na porta {PORTA} e rode de novo.")
    escrever_log("PLAXIS não respondeu: abrindo o Input com o servidor de scripts...")
    subprocess.Popen([EXE, f"--AppServerPort={PORTA}", f"--AppServerPassword={senha}"])
    print(">>> Se aparecer o aviso de licença, clique em Continue. Aguardando o servidor...", flush=True)
    t0 = time.time()
    while time.time() - t0 < espera_max:
        time.sleep(10)
        try:
            return new_server("localhost", PORTA, password=senha)
        except Exception:  # noqa: BLE001
            pass
    raise SystemExit("O servidor do PLAXIS não respondeu em 10 min.")


# ----------------------------------------------------------------- modelo
def material(g, log, modelo, drenagem, nome):
    spec = MODELOS[modelo]
    mat = g.soilmat()
    definir(log, mat, ("Identification",), nome)
    tentar(log, f"SoilModel {modelo}", *[lambda i=i: mat.setproperties("SoilModel", i) for i in spec["ids"]])
    tentar(log, f"DrainageType {drenagem}",
           *[lambda d=d: mat.setproperties("DrainageType", d) for d in DRENAGEM[drenagem]])
    opcional(log, "gamma = 0", lambda: mat.setproperties("gammaUnsat", 0.0, "gammaSat", 0.0),
             lambda: mat.setproperties("gammaUnsat", 0.001, "gammaSat", 0.001))
    for nomes, v in spec["props"]:
        definir(log, mat, nomes, v)
    definir(log, mat, ("cRef", "cref", "c"), C if C > 0 else 0.0)
    definir(log, mat, ("phi",), PHI)
    definir(log, mat, ("psi",), PSI)
    return mat


def objeto_estagio(g, obj):
    """Objeto criado no modo Structures -> objeto do modo Staged construction (Nome_1)."""
    nome = str(_valor(obj.Name))
    for n in (nome + "_1", nome):
        if hasattr(g, n):
            return getattr(g, n)
    return obj


def construir(s_i, g, caso, log):
    modelo, ensaio = caso.split("_")
    s_i.new()
    tentar(log, "axissimétrico / 15 nós",
           lambda: g.setproperties("ModelType", "Axisymmetry", "ElementType", "15-Noded"),
           lambda: g.setproperties("ModelType", "Axisymmetric", "ElementType", "15-Noded"),
           lambda: (setattr(g.Project, "ModelType", "Axisymmetry"), setattr(g.Project, "ElementType", "15-Noded")))
    opcional(log, "unidades", lambda: g.setproperties("UnitForce", "kN", "UnitLength", "m", "UnitTime", "day"))
    g.SoilContour.initializerectangular(0, 0, 1, 1)

    mat_d = material(g, log, modelo, "CD", f"{modelo}_dren")
    mat_u = material(g, log, modelo, "CU", f"{modelo}_undr") if ensaio == "CU" else None
    try:
        diag = {"echo_dren": str(mat_d.echo())[:8000]}
    except Exception as e:  # noqa: BLE001
        diag = {"echo_dren": f"echo falhou: {e}"}

    g.gotostructures()
    res = g.polygon((0, 0), (1, 0), (1, 1), (0, 1))
    itens = res if isinstance(res, (list, tuple)) else [res]
    solo = next(i for i in itens if "Soil" in str(getattr(i, "Name", i)))
    tentar(log, "material do solo", lambda: solo.setproperties("Material", mat_d),
           lambda: g.setmaterial(solo, mat_d))

    def criar(fn, *a):
        r = fn(*a)
        itens = r if isinstance(r, (list, tuple)) else [r]
        return itens[-1]

    carga_topo = criar(g.lineload, (0, 1), (1, 1))
    tentar(log, "carga topo", lambda: carga_topo.setproperties("qy_start", -S3))
    carga_lat = criar(g.lineload, (1, 0), (1, 1))
    tentar(log, "carga lateral", lambda: carga_lat.setproperties("qx_start", -S3))
    desl = criar(g.linedispl, (0, 1), (1, 1))
    tentar(log, "deslocamento do topo",
           lambda: desl.setproperties("Displacement_x", "Free", "Displacement_y", "Prescribed", "uy_start", -ALVOS[0]))

    g.gotomesh()
    tentar(log, "malha", lambda: g.mesh(0.2), lambda: g.mesh())

    g.gotostages()
    ct, cl, dz = objeto_estagio(g, carga_topo), objeto_estagio(g, carga_lat), objeto_estagio(g, desl)
    solo_e = objeto_estagio(g, solo)
    f0 = g.InitialPhase
    opcional(log, "K0 procedure", lambda: f0.setproperties("DeformCalcType", "K0 procedure"))
    f1 = g.phase(f0)
    definir(log, f1, ("Identification",), "Adensamento")
    definir(log, f1, ("DeformCalcType", "CalculationType"), "Plastic")
    opcional(log, "tempo adensamento", lambda: f1.setproperties("TimeInterval", T_ADENS))
    g.activate(ct, f1)
    g.activate(cl, f1)

    fases, ant, e_ant = [], f1, 0.0
    for k, (alvo, frac) in enumerate(zip(ALVOS, FRACAO)):
        f = g.phase(ant)
        definir(log, f, ("Identification",), f"Cis_{k}")
        definir(log, f, ("DeformCalcType", "CalculationType"), "Plastic")
        horas = (alvo - e_ant) / TAXA_H[ensaio]
        opcional(log, f"tempo Cis_{k}", lambda f=f, h=horas: f.setproperties("TimeInterval", h / 24.0))
        if k == 0:
            opcional(log, "zerar deslocamentos", lambda: f.Deform.setproperties("ResetDisplacementsToZero", True))
            g.deactivate(ct, f)
            g.activate(dz, f)
            if mat_u is not None:
                tentar(log, "material não drenado no cisalhamento",
                       lambda: solo_e.Material.__setitem__(f, mat_u),
                       lambda: g.setmaterial(solo_e, f, mat_u),
                       lambda: solo_e.setproperties("Material", mat_u))
        else:
            tentar(log, f"uy Cis_{k}", lambda f=f, a=alvo: dz.uy_start.__setitem__(f, -a),
                   lambda f=f, a=alvo: g.set(dz.uy_start, f, -a))
        opcional(log, f"iteração manual Cis_{k}", lambda f=f: f.Deform.setproperties("UseDefaultIterationParams", False))
        opcional(log, f"fração por passo Cis_{k}",
                 lambda f=f, fr=frac: f.Deform.setproperties("MaxLoadFractionPerStep", fr))
        opcional(log, f"max passos Cis_{k}", lambda f=f: f.Deform.setproperties("MaxSteps", 2000))
        opcional(log, f"passos gravados Cis_{k}", lambda f=f: f.Deform.setproperties("MaxStepsStored", 2000),
                 lambda f=f: f.setproperties("MaxStepsStored", 2000))
        fases.append(f)
        ant, e_ant = f, alvo
    opcional(log, "passos gravados adensamento", lambda: f1.Deform.setproperties("MaxStepsStored", 50))

    for f in [f0, f1] + fases:   # contornos: eixo (x=0) e base com apoio normal; lateral e topo livres
        for lado, v in (("BoundaryXMin", "Normally fixed"), ("BoundaryXMax", "Free"),
                        ("BoundaryYMin", "Normally fixed"), ("BoundaryYMax", "Free")):
            opcional(log, f"{lado}",
                     lambda f=f, l=lado, v=v: getattr(g.Deformations, l).__setitem__(f, v),
                     lambda f=f, l=lado, v=v: g.set(getattr(g.Deformations, l), f, v),
                     lambda l=lado, v=v: g.Deformations.setproperties(l, v))
    return f1, fases, diag


# ----------------------------------------------------------------- leitura no Output
def ler_resultados(g_i, s_i, senha, fase_final, log):
    from plxscripting.easy import new_server
    bruto = tentar(log, "abrir Output", lambda: g_i.view(fase_final))
    try:
        porta = int(_valor(bruto))
    except (TypeError, ValueError):
        import re
        porta = int(re.search(r"\d{4,5}", str(_valor(bruto))).group())
    s_o, g_o = new_server("localhost", porta, password=senha)
    soil = g_o.ResultTypes.Soil

    def rt(*nomes):
        return tentar(log, f"resultado {nomes[0]}", *[lambda n=n: getattr(soil, n) for n in nomes])

    RX, RY, RUX, RUY = rt("X"), rt("Y"), rt("Ux"), rt("Uy")
    SXX, SYY = rt("SigxxE", "Sigxx_E", "SigmaxxE"), rt("SigyyE", "Syy_E", "SigmayyE")
    PEX = rt("PExcess", "Pexcess", "ExcessPorePressure")

    def lista(x):
        return [float(v) for v in x]

    linhas = []
    for ph in list(g_o.Phases):
        nome = str(_valor(getattr(ph, "Identification", ph)))
        if not (nome.startswith("Cis_") or nome.startswith("Adensamento")):
            continue
        passos = tentar(log, "passos", lambda: list(ph.Steps.value), lambda: list(ph.Steps))
        if not passos:
            continue
        X = lista(g_o.getresults(passos[0], RX, "node"))
        Y = lista(g_o.getresults(passos[0], RY, "node"))
        topo = [i for i, y in enumerate(Y) if y > 1 - 1e-6]
        lado = [i for i, x in enumerate(X) if x > 1 - 1e-6]
        for k, st in enumerate(passos):
            uy = lista(g_o.getresults(st, RUY, "node"))
            ux = lista(g_o.getresults(st, RUX, "node"))
            sxx = lista(g_o.getresults(st, SXX, "stresspoint"))
            syy = lista(g_o.getresults(st, SYY, "stresspoint"))
            pex = lista(g_o.getresults(st, PEX, "stresspoint"))
            e1 = -sum(uy[i] for i in topo) / len(topo)
            e3 = -sum(ux[i] for i in lado) / len(lado)
            s1 = -sum(syy) / len(syy)
            s3 = -sum(sxx) / len(sxx)
            du = -sum(pex) / len(pex)
            linhas.append(dict(fase=nome, passo=k + 1, eps1=e1, eps3=e3, epsv=e1 + 2 * e3,
                               p_ef=(s1 + 2 * s3) / 3, q=s1 - s3, sig1_ef=s1, sig3_ef=s3, du_pexcess=du))
    return linhas, porta


# ----------------------------------------------------------------- caso
def rodar_caso(s_i, g_i, senha, caso):
    log = []
    pasta = os.path.join(PROJETOS, caso)
    os.makedirs(pasta, exist_ok=True)
    proj = os.path.join(pasta, f"{caso}.p2dx")
    t0 = time.time()
    f1, fases, diag = construir(s_i, g_i, caso, log)
    tentar(log, "salvar", lambda: g_i.save(proj), lambda: s_i.save(proj))
    tentar(log, "calcular", lambda: g_i.calculate())
    res = {str(_valor(getattr(f, "Identification", f))): str(_valor(getattr(f, "CalculationResult", "?")))
           for f in [f1] + fases}
    opcional(log, "salvar resultados", lambda: g_i.save(proj), lambda: s_i.save(proj))
    linhas, porta = ler_resultados(g_i, s_i, senha, fases[-1], log)
    if not linhas:
        raise ErroPlaxis(f"nenhum passo lido no Output; resultado das fases: {res}")
    # Δu pela tensão total (σ3 total constante = 200; p total = 200 + q/3) para conferir o PExcess
    for d in linhas:
        d["du_total"] = (S3 + d["q"] / 3) - d["p_ef"] if d["fase"].startswith("Cis_") else 0.0
    cis = [d for d in linhas if d["fase"].startswith("Cis_")]
    csv_path = os.path.join(SAIDA, f"plaxis_{caso}.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)
    info = dict(caso=caso, fases=res, n_passos=len(cis), eps1_final=cis[-1]["eps1"] if cis else None,
                q_final=cis[-1]["q"] if cis else None, porta_output=porta, t_s=round(time.time() - t0, 1),
                log_api=log, **diag)
    with open(os.path.join(SAIDA, f"plaxis_{caso}.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1, ensure_ascii=False)
    return info


def diagnostico(s_i, g_i):
    """Cria os materiais dos 5 modelos e grava quais grafias o PLAXIS aceitou e o echo completo."""
    out = {}
    s_i.new()
    for m in MODELOS:
        log = []
        try:
            mat = material(g_i, log, m, "CU", f"diag_{m}")
            out[m] = {"ok": True, "log": log, "echo": str(mat.echo())[:8000]}
        except Exception as e:  # noqa: BLE001
            out[m] = {"ok": False, "erro": str(e), "log": log}
    with open(os.path.join(SAIDA, "diagnostico_materiais.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    for m, d in out.items():
        escrever_log(f"diag {m}: {'ok' if d['ok'] else 'FALHOU -> ' + d['erro'][:300]}")
    return all(d["ok"] for d in out.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--diag", action="store_true")
    ap.add_argument("--casos", default="")
    ap.add_argument("--refazer", action="store_true")
    a = ap.parse_args()
    os.makedirs(SAIDA, exist_ok=True)
    os.makedirs(PROJETOS, exist_ok=True)
    senha = ler_senha()
    s_i, g_i = conectar(senha)
    escrever_log("=== conectado ao PLAXIS 2D Input")
    if not diagnostico(s_i, g_i):
        escrever_log("Diagnóstico com falha: veja resultados/diagnostico_materiais.json (nomes de propriedade).")
        if a.diag:
            return 1
    if a.diag:
        return 0
    casos = [c for c in (a.casos.split(",") if a.casos else CASOS) if c]
    feitos, erros = [], []
    for i, caso in enumerate(casos):
        if os.path.exists(PARAR):
            escrever_log("PARAR_triaxial.txt encontrado: parando.")
            break
        if not a.refazer and os.path.exists(os.path.join(SAIDA, f"plaxis_{caso}.csv")):
            escrever_log(f"{caso}: já feito, pulando")
            continue
        status({"estado": "rodando", "caso": caso, "i": i + 1, "total": len(casos), "feitos": feitos, "erros": erros})
        escrever_log(f"{caso}: iniciando ({i + 1}/{len(casos)})")
        for tentativa in (1, 2):
            try:
                info = rodar_caso(s_i, g_i, senha, caso)
                escrever_log(f"{caso}: ok, {info['n_passos']} passos, q final = {info['q_final']:.1f} kPa, "
                             f"fases {info['fases']} ({info['t_s']} s)")
                feitos.append(caso)
                break
            except Exception as e:  # noqa: BLE001
                with open(os.path.join(SAIDA, f"erro_{caso}.txt"), "w", encoding="utf-8") as f:
                    f.write(traceback.format_exc())
                escrever_log(f"{caso}: ERRO na tentativa {tentativa}: {str(e)[:300]}")
                if tentativa == 2:
                    erros.append(caso)
                else:
                    time.sleep(10)
                    s_i, g_i = conectar(senha)
    status({"estado": "fim", "feitos": feitos, "erros": erros})
    escrever_log(f"=== fim: {len(feitos)} ok, {len(erros)} com erro {erros}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
