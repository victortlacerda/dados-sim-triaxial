# -*- coding: utf-8 -*-
"""Triaxial CD e CU no PLAXIS SoilTest para os 5 modelos (MC, HS, HSsmall, SS, SSC), para validar o simulador.

Fluxo (o mesmo do plaxis3d-automacao/soiltest, validado no PLAXIS real):
  1. conecta ao Input (porta 10000; abre o PLAXIS 2D se não estiver aberto)
  2. para cada modelo: cria o material no Input (nomes de atributo do SoilTest já mapeados),
     abre o SoilTest com g_i.soiltest(mat) (devolve a porta) e conecta nele
  3. roda o Triaxial: CD e CU, consolidação isotrópica em σ'3 = 200 kPa, até 20 %
     (e uma segunda rodada até 0,5 % com passos finos, para ter a curva a pequenas deformações)
  4. grava resultados/plaxis_<modelo>_<CD|CU>.csv (mesmo formato que o comparar_plaxis.py lê) e fecha a janela

Notas da descoberta (docs/referencia-soiltest.md do plaxis3d-automacao):
  - K0NC e RF são somente leitura com UseDefaults = True; os padrões (1 − sen φ' e 0,9) são os do simulador.
  - O comportamento do ensaio (Behaviour Drained/Undrained) independe do DrainageType do material.
  - du = −PExcess; Epsyy, MeanEffStress, SigyyE negativos na compressão.
  - SSC (Soft Soil Creep, SoilModel 6) ainda não tinha sido mapeado: o script lista os atributos do material e do
    Triaxial no log e procura uma duração para impor a velocidade (CU 1 %/h, CD 0,1 %/h).

Uso: python triaxial_soiltest.py [--modelos MC,HS] [--refazer]
"""
import argparse
import csv
import json
import os
import re
import subprocess
import sys
import time
import traceback
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, "resultados")
LOG = os.path.join(AQUI, "log_triaxial_soiltest.txt")
PARAR = os.path.join(AQUI, "PARAR_triaxial.txt")

EXE_2D = r"C:\Program Files\Bentley\Plaxis2D\Plaxis2DXInput.exe"
PORTA_INPUT = 10000
SENHAS = [os.path.join(AQUI, "senha_plaxis.txt"), os.path.join(AQUI, "..", "senha_plaxis.txt"),
          os.path.join(AQUI, "..", "..", "geo-dados-sim", "senha_plaxis.txt")]

# --------------------------------------------------------------- parâmetros (iguais a parametros.py)
S3 = 200.0
E_MAX, PASSOS = 20.0, 1000          # %
E_FINO, PASSOS_FINO = 0.5, 250      # % (pequenas deformações)
TAXA_H = {"CD": 0.001, "CU": 0.01}  # ε1 por hora (só o SSC usa)

# (modelo SoilModel, [(aliases do atributo, valor)])
MODELOS = {
    "MC": (2, [(["eref"], 2500.0), (["nu"], 0.30), (["cref"], 0.0), (["phi"], 25.0), (["psi"], 0.0)]),
    "HS": (3, [(["e50ref"], 1250.0), (["eoedref"], 1000.0), (["eurref"], 7200.0), (["powerm"], 1.0),
               (["nuur"], 0.20), (["pref"], 100.0), (["cref"], 0.0), (["phi"], 25.0), (["psi"], 0.0)]),
    "HSsmall": (4, [(["e50ref"], 1250.0), (["eoedref"], 1000.0), (["eurref"], 7200.0), (["powerm"], 1.0),
                    (["nuur"], 0.20), (["pref"], 100.0), (["cref"], 0.0), (["phi"], 25.0), (["psi"], 0.0),
                    (["g0ref"], 12000.0), (["gamma07"], 1.5e-4)]),
    "SS": (5, [(["lambdamodified"], 0.10), (["kappamodified"], 0.025), (["nuur"], 0.15),
               (["cref"], 0.0), (["phi"], 25.0), (["psi"], 0.0)]),
    "SSC": (6, [(["lambdamodified"], 0.10), (["kappamodified"], 0.025),
                (["mumodified", "mustar", "mu"], 0.004), (["nuur"], 0.15),
                (["cref"], 0.0), (["phi"], 25.0), (["psi"], 0.0)]),
}
C_MIN = 0.1   # se o SoilTest recusar c' = 0, usa 0,1 kPa e registra


_linhas = []


def log(msg=""):
    msg = "{} {}".format(datetime.now().strftime("%H:%M:%S"), msg)
    print(msg, flush=True)
    _linhas.append(msg)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")


def tentar(rotulo, fn):
    try:
        v = fn()
        log("[OK ] {}".format(rotulo))
        return True, v
    except Exception as e:  # noqa: BLE001
        log("[ERR] {} -> {}: {}".format(rotulo, type(e).__name__, str(e).replace("\n", " | ")[:400]))
        return False, None


def valor(x):
    return getattr(x, "value", x)


def nomes(obj):
    try:
        return [n for n in dir(obj) if not n.startswith("_")]
    except Exception:  # noqa: BLE001
        return []


def achar_attr(obj, candidatos):
    mapa = {n.lower(): n for n in nomes(obj)}
    for c in candidatos:
        if c.lower() in mapa:
            return mapa[c.lower()]
    return None


def ler_senha():
    s = os.environ.get("PLAXIS_PASSWORD")
    if s:
        return s
    for p in SENHAS:
        if os.path.exists(p):
            return open(p, encoding="utf-8").read().strip()
    raise SystemExit("senha_plaxis.txt não encontrado (nesta pasta, na de cima ou em geo-dados-sim).")


# --------------------------------------------------------------- conexões
def _input_vivo(senha):
    """new_server não conecta de verdade (o proxy é preguiçoso): só a 1.ª consulta mostra se o servidor responde."""
    from plxscripting.easy import new_server
    try:
        s, g = new_server("localhost", PORTA_INPUT, password=senha)
    except Exception as e:  # noqa: BLE001
        log("conexão ao Input falhou: {}: {}".format(type(e).__name__, str(e).splitlines()[0][:200]))
        return None
    try:
        hasattr(g, "Triaxial")          # força uma requisição ao servidor
    except Exception as e:  # noqa: BLE001
        # Só conexão recusada significa "fechado". Qualquer outro erro veio do próprio PLAXIS (ex.: o Input
        # não conhece "Triaxial"), então ele está no ar.
        txt = "{} {}".format(type(e).__name__, e)
        if re.search(r"ConnectionError|NewConnectionError|Max retries|10061|refused|recusou", txt, re.I):
            return None
        if re.search(r"password|senha|unauthori|forbidden|401|403", txt, re.I):
            raise SystemExit("O Input recusou a senha de senha_plaxis.txt: {}".format(txt[:200]))
    return s, g


def garantir_projeto(s, g):
    """O SoilTest precisa de um projeto ativo no Input. Sem projeto ("No active project"), cria um novo."""
    try:
        hasattr(g, "Triaxial")
        g.soilmat                    # existe em qualquer projeto aberto
        return g
    except Exception as e:  # noqa: BLE001
        if "no active project" not in str(e).lower():
            raise
    log("Input sem projeto aberto: criando um projeto novo.")
    s.new()
    time.sleep(3)
    return g


def conectar_input(senha):
    sg = _input_vivo(senha)
    if sg is not None:
        return garantir_projeto(*sg)
    if not os.path.exists(EXE_2D):
        raise SystemExit("Abra o PLAXIS Input com o servidor de scripts na porta {} e rode de novo.".format(PORTA_INPUT))
    log("Input não respondeu: abrindo o PLAXIS 2D com o servidor de scripts na porta {}.".format(PORTA_INPUT))
    log(">>> Clique em Continue no aviso de licença. Aguardando até 10 min...")
    subprocess.Popen([EXE_2D, "--AppServerPort={}".format(PORTA_INPUT), "--AppServerPassword={}".format(senha)])
    t0 = time.time()
    while time.time() - t0 < 600:
        time.sleep(10)
        sg = _input_vivo(senha)
        if sg is not None:
            time.sleep(5)               # deixa o Input terminar de carregar
            return garantir_projeto(*sg)
    raise SystemExit("O Input não respondeu em 10 min.")


def conectar_soiltest(porta, senha, espera=90):
    from plxscripting.easy import new_server
    limite, ultimo = time.time() + espera, None
    while time.time() < limite:
        try:
            g = new_server("localhost", int(porta), password=senha)[1]
            if hasattr(g, "Triaxial"):
                return g
            ultimo = "a porta {} não é o SoilTest".format(porta)
        except Exception as e:  # noqa: BLE001
            ultimo = str(e)
        time.sleep(2)
    raise RuntimeError("SoilTest não respondeu na porta {}: {}".format(porta, ultimo))


def descobrir_porta(senha, espera=90):
    from plxscripting.easy import new_server
    limite = time.time() + espera
    while time.time() < limite:
        for p in range(10001, 10031):
            try:
                g = new_server("localhost", p, password=senha)[1]
                if hasattr(g, "Triaxial"):
                    return p
            except Exception:  # noqa: BLE001
                continue
        time.sleep(3)
    return None


# --------------------------------------------------------------- material
def criar_material(gi, modelo):
    numero, props = MODELOS[modelo]
    ident = "TRX_{}".format(modelo)           # sem hífen (o PLAXIS remove)
    mat = None
    for lista in ("Soils", "Materials"):
        try:
            for m in getattr(gi, lista):
                if str(valor(m.Identification)) == ident:
                    mat = m
                    break
        except Exception:  # noqa: BLE001
            pass
        if mat is not None:
            break
    if mat is None:
        mat = gi.soilmat()
        mat.setproperties("Identification", ident)
    mat.setproperties("SoilModel", numero)
    try:
        mat.setproperties("DrainageType", "Drained")
    except Exception:  # noqa: BLE001
        mat.setproperties("DrainageType", 0)
    falhas = []
    for aliases, v in props:
        attr = achar_attr(mat, aliases)
        if attr is None:
            falhas.append(aliases[0])
            continue
        ok, _ = tentar("{}.{} = {}".format(ident, attr, v), lambda a=attr, v=v: mat.setproperties(a, v))
        if not ok and aliases[0] == "cref":
            ok, _ = tentar("{}.{} = {} (c' mínimo)".format(ident, attr, C_MIN),
                           lambda a=attr: mat.setproperties(a, C_MIN))
        if not ok:
            falhas.append(aliases[0])
    try:
        echo = str(mat.echo())
    except Exception as e:  # noqa: BLE001
        echo = "echo falhou: {}".format(e)
    if falhas:
        log("ATENÇÃO {}: não aplicados {}. Atributos do material: {}".format(modelo, falhas, ", ".join(nomes(mat))))
    return mat, falhas, echo


def abrir_soiltest(gi, mat, senha):
    ok, porta = tentar("g_i.soiltest({})".format(valor(mat.Identification)), lambda: gi.soiltest(mat))
    if not ok:
        return None
    try:
        porta = int(valor(porta))
    except Exception:  # noqa: BLE001
        porta = descobrir_porta(senha)
        if porta is None:
            return None
    log("SoilTest na porta {}".format(porta))
    return conectar_soiltest(porta, senha)


def fechar_soiltest(g):
    try:
        g.close()
    except Exception:  # noqa: BLE001
        pass


# --------------------------------------------------------------- ensaio
def serie(obj):
    return [float(v) for v in obj]


def serie_opc(r, nome, n, sinal=1.0):
    try:
        v = serie(getattr(r, nome))
        if len(v) == n:
            return [sinal * x for x in v]
    except Exception:  # noqa: BLE001
        pass
    return [0.0] * n


def aplicar(t, pares):
    flat = [x for kv in pares for x in kv]
    try:
        t.setproperties(*flat)
        return True
    except Exception as e:  # noqa: BLE001
        log("    conjunto recusado ({}); aplicando um a um".format(str(e).splitlines()[0][:120]))
    ok = True
    for k, v in pares:
        try:
            t.setproperties(k, v)
        except Exception as e:  # noqa: BLE001
            log("[ERR] {} = {!r}: {}".format(k, v, str(e).splitlines()[0][:120]))
            ok = False
    return ok


def definir_duracao(t, dias, info):
    """SSC: impõe a velocidade pela duração do ensaio, se o Triaxial expuser algum atributo de tempo."""
    cands = [n for n in nomes(t) if re.search(r"duration|time|rate", n, re.I)]
    info["atributos_tempo_triaxial"] = cands
    for n in cands:
        try:
            t.setproperties(n, dias)
            log("[OK ] Triaxial.{} = {:.5f} dia".format(n, dias))
            info["duracao_attr"] = n
            return True
        except Exception:  # noqa: BLE001
            continue
    log("ATENÇÃO: o Triaxial não aceitou duração ({}); o SSC roda com o tempo padrão do SoilTest.".format(cands))
    return False


def rodar_triaxial(g, modelo, ens, emax, passos, info):
    t = g.Triaxial
    comp = "Drained" if ens == "CD" else "Undrained"
    if not aplicar(t, [("Behaviour", comp), ("Consolidation", "Isotropic"), ("Direction", "Compression"),
                       ("CellPressure", S3), ("MaximumStrain", emax), ("Steps", passos)]):
        raise RuntimeError("Triaxial recusou a configuração")
    if modelo == "SSC":
        definir_duracao(t, emax / 100.0 / TAXA_H[ens] / 24.0, info)
    tentar("validate", lambda: g.validate(g.Material))
    ok, _ = tentar("calculate Triaxial {} {} até {} %".format(modelo, ens, emax), lambda: g.calculate(t))
    if not ok:
        raise RuntimeError("cálculo do Triaxial falhou")
    r = t.Results
    eps = serie(r.Epsyy)
    n = len(eps)
    q = serie(r.DeviatoricStress)
    p = [-v for v in serie(r.MeanEffStress)]
    du = serie_opc(r, "PExcess", n, sinal=-1.0)
    ev = serie_opc(r, "TotalVolumetricStrain", n, sinal=-1.0)
    tempo = serie_opc(r, "Time", n)
    return [dict(eps1=-e, epsv=v, p_ef=pp, q=qq, du_pexcess=d, du_total=(S3 + qq / 3) - pp, tempo=tt)
            for e, v, pp, qq, d, tt in zip(eps, ev, p, q, du, tempo)]


def gravar(modelo, ens, linhas_fino, linhas):
    caminho = os.path.join(SAIDA, "plaxis_{}_{}.csv".format(modelo, ens))
    campos = ["fase", "passo", "eps1", "epsv", "p_ef", "q", "du_pexcess", "du_total", "tempo"]
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        # parte fina até 0,5 % e a rodada completa daí em diante
        for k, d in enumerate(linhas_fino):
            w.writerow(dict(fase="Cis_fino", passo=k, **d))
        for k, d in enumerate(linhas):
            if d["eps1"] > E_FINO / 100.0 + 1e-12:
                w.writerow(dict(fase="Cis_total", passo=k, **d))
    return caminho


# --------------------------------------------------------------- principal
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelos", default=",".join(MODELOS))
    ap.add_argument("--refazer", action="store_true")
    a = ap.parse_args()
    os.makedirs(SAIDA, exist_ok=True)
    senha = ler_senha()
    gi = conectar_input(senha)
    try:
        eh_soiltest = hasattr(gi, "Triaxial")
    except Exception:  # noqa: BLE001
        eh_soiltest = False
    if eh_soiltest:
        raise SystemExit("A porta {} é de um SoilTest, não do Input.".format(PORTA_INPUT))
    log("=== conectado ao Input (porta {})".format(PORTA_INPUT))
    resumo = {}
    for modelo in [m for m in a.modelos.split(",") if m]:
        if os.path.exists(PARAR):
            log("PARAR_triaxial.txt encontrado: parando.")
            break
        feitos = [os.path.exists(os.path.join(SAIDA, "plaxis_{}_{}.csv".format(modelo, e))) for e in ("CD", "CU")]
        if all(feitos) and not a.refazer:
            log("{}: já feito, pulando".format(modelo))
            continue
        info = {"modelo": modelo}
        g = None
        try:
            mat, falhas, echo = criar_material(gi, modelo)
            info.update(falhas=falhas, echo_material=echo[:6000])
            g = abrir_soiltest(gi, mat, senha)
            if g is None:
                raise RuntimeError("o SoilTest não abriu com o material (veja o log)")
            info["atributos_material_soiltest"] = nomes(g.Material)
            info["atributos_triaxial"] = nomes(g.Triaxial)
            for ens in ("CD", "CU"):
                if not a.refazer and os.path.exists(os.path.join(SAIDA, "plaxis_{}_{}.csv".format(modelo, ens))):
                    continue
                fino = rodar_triaxial(g, modelo, ens, E_FINO, PASSOS_FINO, info)
                total = rodar_triaxial(g, modelo, ens, E_MAX, PASSOS, info)
                gravar(modelo, ens, fino, total)
                info[ens] = {"q_final": total[-1]["q"], "eps1_final": total[-1]["eps1"],
                             "du_final": total[-1]["du_pexcess"], "n": len(total)}
                log("{} {}: ok, q(20 %) = {:.1f} kPa, du = {:.1f} kPa".format(
                    modelo, ens, total[-1]["q"], total[-1]["du_pexcess"]))
        except Exception as e:  # noqa: BLE001
            info["erro"] = traceback.format_exc()[-3000:]
            log("{}: ERRO {}".format(modelo, str(e)[:300]))
        finally:
            if g is not None:
                fechar_soiltest(g)
        resumo[modelo] = info
        with open(os.path.join(SAIDA, "soiltest_{}.json".format(modelo)), "w", encoding="utf-8") as f:
            json.dump(info, f, indent=1, ensure_ascii=False)
    erros = [m for m, i in resumo.items() if "erro" in i]
    log("=== fim: {} modelos, erros: {}".format(len(resumo), erros))
    return 1 if erros and len(erros) == len(resumo) else 0


if __name__ == "__main__":
    sys.exit(main())
