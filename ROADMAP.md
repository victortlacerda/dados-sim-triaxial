# Roadmap — dados-sim-triaxial

## Etapas (visão geral)

| # | etapa | situação | onde está |
|---|---|---|---|
| 1 | Simulador de 5 modelos e verificações analíticas | ✅ | `modelos.py`, `verificacao.py` |
| 2 | Fase 0: argila mole NC, CD e CU a σ'3 = 200 kPa | ✅ | `RESULTADOS.md`, `resumo_triaxial.csv` |
| 3 | Validação no PLAXIS SoilTest (10 ensaios) | ⚠️ MC/SS/SSC ok; HS/HSsmall em aberto | `plaxis/resultados/validacao_plaxis.*` |
| 4 | Corrigir HS (rigidez inicial) e HSsmall (lei de endurecimento de Benz) no simulador | ⬜ | ROADMAP detalhado |
| 5 | Varredura de σ'3 e OCR; equivalência MC ↔ HS | ⬜ | ROADMAP detalhado |
| 6 | Rascunho do artigo | ⏳ | README |

## Próximos passos para fechar o artigo

- [ ] Decidir: no artigo, usar o PLAXIS SoilTest como referência para HS e HSsmall (já decidido em RESULTADOS.md) e o simulador para MC, SS e SSC.
- [ ] Rodar σ'3 = 50, 100, 200 e 400 kPa no SoilTest para mostrar a dependência de tensão (m) de cada modelo.
- [ ] Definir o recorte com o dados-sim-skempton para não repetir resultados.
- [ ] Escrever o texto do README e conferir as referências.

Legenda: ✅ feito · ⚠️ feito com pendência · ⏳ em andamento · ⬜ não iniciado

---

## Roadmap detalhado (histórico do projeto)


Objetivo: banco sintético de ensaios triaxiais (CD, CU e variações) gerado com os modelos do PLAXIS (MC, HS, HSsmall, Soft Soil, Soft Soil Creep), para artigos que mostram **quando cada modelo erra, quanto e por quê**, e para ferramentas de calibração de parâmetros.

Situação em 05/12/2026: **Fase 0 concluída**; **Fase 1 em andamento** — validação no PLAXIS SoilTest rodada:
MC, Soft Soil e SSC batem com o simulador (erro < 1 %); HS e HSsmall divergem cerca de 10 % (ver `RESULTADOS.md`).

---

## Fase 0 — Simulador base ✅
- [x] Modelos MC, HS (cisalhamento + cap), HSsmall, SS e SSC em p'–q, multi-superfície de Koiter.
- [x] Driver CD (σ3' constante), CU (εv = 0) e edométrico.
- [x] Calibração de α e β do cap do HS no edométrico (K0nc e Eoed,ref).
- [x] Verificações: hipérbole do HS, su do MC, trajetória analítica do SS no CU, normalização por σ3'.
- [x] Comparação dos 5 modelos (q × ε1, εv, Δu, Esec, trajetórias) e efeito da velocidade no SSC.

Achados que puxam as próximas fases:
1. MC superestima su em ~40% (trajetória vertical, Af = 1/3). **Confirmado no PLAXIS** (su 99,1 × 98,4 kPa).
2. HS e SS com o mesmo Eoed e Eur divergem muito no cisalhamento: E50 = 1,25·Eoed deixa o HS mais deformável que o SS.
   **Confirmado no PLAXIS**, com diferença um pouco menor (no PLAXIS o HS é ~18–40 % mais rígido que no simulador).
3. ~~HSsmall ≈ HS acima de 0,05% no NC isotrópico~~ — **refutado pelo PLAXIS**: lá o HSsmall mantém E ≈ E0 a
   pequenas deformações mesmo no NC (42–50 MPa em 0,01 %). Erro do simulador, não do PLAXIS.
4. SSC: su +9,6% por década de velocidade e amolecimento pós-pico. Curvas a 1 %/h e 0,1 %/h **confirmadas no PLAXIS**
   (erro < 1 %); o ganho por década ainda não foi rodado no PLAXIS.

---

## Fase 1 — Robustez do simulador (1–2 semanas)
- [x] **Validação contra o PLAXIS SoilTest** (triaxial CD/CU, σ'3 = 200 kPa) — 05/12/2026, automação em
  `plaxis/triaxial_soiltest.py` (fluxo do plaxis3d-automacao/soiltest). MC, SS e SSC: erro < 1 %. HS e HSsmall: ~10 %.
- [ ] **Corrigir o HSsmall do simulador** pela formulação de Benz (2007) / manual do PLAXIS (lei de endurecimento com
  rigidez a pequenas deformações) e repetir a validação.
- [ ] **Achar a origem da rigidez inicial maior do HS no PLAXIS** (razão ≈ 1,18). Experimentos no SoilTest:
  (a) CD com σ'p alto (cap inativo) para isolar a hipérbole; (b) Rf = 1 e Rf = 0,7 (precisa UseDefaults = False);
  (c) m = 0 para tirar a dependência da tensão; (d) testar o acoplamento γp–cap no simulador (já reduz o CD para 4–5 %).
- [ ] Ler no SoilTest/Input o α e β que o PLAXIS calcula e comparar com 0,832 e 0,0689.
- [ ] Rodar no PLAXIS o efeito da velocidade do SSC (0,1, 1 e 10 %/h) para confirmar o +9,6 % por década.
- [ ] Ampliar a validação: σ'3 = 100 e 400 kPa, edométrico (com σ'p informado, ver referencia-soiltest) e OCR = 2, 4.
- [ ] Integração implícita (return mapping) ou subpassos adaptativos para permitir passos maiores no banco.
- [ ] Estados iniciais: **K0-consolidado (CK0U/CK0D)**, OCR e POP (cap e superfície cisalhante deslocados), idade inicial no SSC (OCR por fluência).
- [ ] Extensão triaxial (σ1 = σ2 > σ3): q̃ com δ no cap do HS e M de extensão no MC/SS.
- [ ] Testes unitários (pytest) e CI no GitHub, como nos outros dados-sim.

## Fase 2 — Ensaios adicionais (2–3 semanas)
- [ ] **Edométrico e isotrópico** com descarga/recarga (λ*, κ*, Cc, Cs, σ'p) para os 5 modelos.
- [ ] **Cíclico simples / descarga-recarga** no triaxial: laço de histerese e G/G0 × γ do HSsmall comparado com Hardin-Drnevich e Darendeli.
- [ ] **Fluência** (carga constante) e **relaxação** (deformação constante) no SSC; ensaio com mudança de velocidade (step-rate).
- [ ] **Cisalhamento simples direto (DSS)** e trajetórias quaisquer (descarga lateral para escavações).
- [ ] Areias: HS/HSsmall com dilatância (ψ > 0, ψm de Rowe), m = 0,5; MC com ψ; CU com Δu negativo.

## Fase 3 — Banco sintético em lote (2 semanas)
- [ ] Amostragem por hipercubo latino em: tipo de solo (argila mole, argila rija, areia), φ', c', ψ, λ*/κ*, μ*, E50/Eoed, Eur/E50, G0/Gur, γ0,7, m, Rf, OCR, K0 de adensamento, σ3', velocidade.
- [ ] Restrições físicas entre parâmetros (correlações de Brinkgreve et al. 2010 para areia; λ*–IP, μ*/λ* ≈ 1/15–1/35 para argila).
- [ ] Rótulos: su, E50, Eu50, Esec(0,01/0,1/1%), Af, εv(20%), p'f, ε no pico, ganho de su por década.
- [ ] Ruído de ensaio realista (célula de carga, transdutor de poropressão, LVDT externo × local, atrito do pistão, membrana) — reaproveitar a lógica de ruído do dados-sim-cptu.
- [ ] Saída em Parquet + CSV, com metadados e semente fixa (como o dados-sim-curvas-py: 5000 casos, semente 2026).

## Fase 4 — Análises e mapas de erro (2–3 semanas)
- [ ] **Mapa de erro do MC** contra HS/SS/SSC: su, deformação de serviço e Δu em função de OCR, φ' e λ*/κ*.
- [ ] **Qual E escolher no MC?** E50, Eur, Eoed ou E0 — por nível de deformação (mesmo estilo da tabela G7 do p-y).
- [ ] **Calibração do HS a partir do SS** (e vice-versa): relações E50/Eoed que fazem as curvas coincidirem; quando o "E50 = Eoed" padrão do PLAXIS erra.
- [ ] **Quando o HSsmall faz diferença**: faixa de OCR/K0 e de deformação em que o G0 altera recalques de serviço.
- [ ] **Efeito da velocidade (SSC)**: su × ε̇ e comparação com dados de literatura (Graham et al. 1983; Sheahan et al. 1996).

## Fase 5 — Ferramentas e ML (2 semanas)
- [ ] **Calibrador inverso**: dado um ensaio (CSV de laboratório), ajustar os parâmetros de cada modelo por mínimos quadrados e devolver o melhor modelo e a faixa de incerteza.
- [ ] **Surrogate / classificador**: prever parâmetros (λ*, E50, OCR) a partir das curvas, e o modelo mais adequado; validar em ensaios reais publicados.
- [ ] **App do portfólio** (Streamlit, cor de destaque azul rgb(21,102,209)): o usuário entra com parâmetros e vê os 5 modelos lado a lado; botão "exportar parâmetros para o PLAXIS".
- [ ] Ligação com os outros bancos: parâmetros do CPTu sintético (su, OCR, G0) → triaxial simulado → comparação com dados-sim-cptu; E do triaxial → nh das estacas (dados-sim-curvas-py); triaxial → taludes LEM × FEM (artigos-lem-fem).

## Fase 6 — Artigos
1. **Principal:** "Five PLAXIS constitutive models under triaxial loading: a synthetic-database error map for soft clays" — MC, HS, HSsmall, SS e SSC contra um mesmo solo; foco em su, Δu e Esec. Alvo: Computers and Geotechnics ou Soils and Rocks.
2. **Técnico/curto:** Calibração consistente HS × SS: o E50 que não sai do edométrico (achado 2) — Geotechnical Research ou Revista Geotecnia.
3. **Velocidade e fluência:** efeito de ε̇ no su pelo SSC, comparado com dados publicados.
4. **ML:** calibração inversa de parâmetros a partir de curvas triaxiais, treinada no banco sintético e testada em ensaios reais.

## Fase 7 — Publicação do código
- [ ] Repositório victortlacerda/dados-sim-triaxial (README, licença, exemplos, figuras).
- [ ] Entrada no LinkedIn (título, descrição, competências, PDF de apresentação).
- [ ] DOI do banco (Zenodo) para citar nos artigos.

---

## Ordem sugerida das próximas sessões
1. ~~Validação contra o SoilTest do PLAXIS~~ (feita em 05/12/2026).
2. Corrigir o HSsmall e investigar o HS do simulador até bater com o SoilTest (Fase 1).
3. K0-consolidado e OCR (Fase 1) — com o SoilTest dá para rodar direto (Consolidation = K0, PreconsolidationPressure).
4. Edométrico e descarga-recarga (Fase 2).
5. Banco em lote (Fase 3) e mapas de erro (Fase 4). Decisão a tomar: gerar o banco no simulador (rápido; MC, SS e SSC
   validados) e/ou direto no SoilTest (~5 s por ensaio, referência para HS e HSsmall).
6. Redação do artigo principal.

## Estrutura desta pasta
- `modelos.py`, `ensaio.py`, `parametros.py` — simulador
- `verificacao.py` — verificações contra soluções fechadas
- `rodar_comparacao.py` — comparação dos 5 modelos
- `curvas_triaxial.csv`, `resumo_triaxial.csv` — resultados
- `comparacao_triaxial_5modelos.png`, `ssc_velocidade_cu.png` — figuras
- `RESULTADOS.md` — tabela e achados da Fase 0 e da validação no PLAXIS
- `RODAR_PLAXIS_TRIAXIAL.bat` + `plaxis/` — validação no PLAXIS SoilTest (`triaxial_soiltest.py`, `comparar_plaxis.py`,
  resultados em `plaxis/resultados/`)

