# dados-sim-triaxial — triaxial CD e CU com cinco modelos do PLAXIS (MC, HS, HSsmall, SS, SSC)

> Série **artigos-dados** · pasta local `C:\Users\User\artigos-dados\dados-sim-triaxial` · situação em 06/12/2026: **Fase 0 (argila mole NC) concluída e validada no PLAXIS SoilTest para MC, SS e SSC; HS/HSsmall com diferença em aberto**

## Tema

Comparação, com os **mesmos parâmetros de base**, das respostas de cinco modelos constitutivos do PLAXIS —
**Mohr-Coulomb (MC)**, **Hardening Soil (HS)**, **HS small**, **Soft Soil (SS)** e **Soft Soil Creep (SSC)** — em
ensaios triaxiais **CD** e **CU** de uma argila mole normalmente adensada. As curvas q × ε1, εv × ε1, Δu × ε1,
o su e o módulo secante são obtidos em um simulador de ponto de tensão em Python e conferidos no PLAXIS SoilTest.
É o artigo-base da "Série 2 — comparação de modelos constitutivos" das ideias do projeto.

## Objetivos

- Mostrar, com parâmetros coerentes entre modelos, quanto cada modelo muda su, E50, Δu e a forma das curvas.
- Validar o simulador em Python contra o PLAXIS SoilTest (meta: erro < 2 % na curva inteira).
- Quantificar o efeito da velocidade de carregamento no SSC (su por década de velocidade).
- Gerar uma base para a equivalência MC ↔ HS (E do MC que reproduz o HS por nível de tensão) e para o banco sintético de ensaios.

## Procedimento

1. Modelos em p'–q no ponto de tensão (`modelos.py`), integração explícita com passos pequenos e multissuperfície de Koiter.
2. Driver de ensaio CD (σ'3 constante), CU (εv = 0) e edométrico (`ensaio.py`).
3. Parâmetros de uma argila mole NC coerentes entre modelos; cap do HS calibrado no edométrico (K0nc e Eoedref) (`parametros.py`).
4. Verificações: hipérbole do HS, su do MC, trajetória analítica do SS no CU, normalização por σ'3 (`verificacao.py`).
5. Comparação e figuras (`rodar_comparacao.py`) → `curvas_triaxial.csv`, `resumo_triaxial.csv`.
6. Validação no PLAXIS 2D SoilTest por script (`plaxis/triaxial_soiltest.py`, `RODAR_PLAXIS_TRIAXIAL.bat`).

## Principais resultados até agora

- CU, σ'3 = 200 kPa: su = 98 kPa (MC), 67 (HS), 67 (HSsmall), 71 (SS), 81 (SSC a 1 %/h); Af = 0,33 / 0,67 / 0,67 / 0,72 / 0,56.
- SSC: su = 73,5 / 80,6 / 88,4 kPa a 0,1 / 1 / 10 %/h (+9,6 % por década de velocidade).
- PLAXIS SoilTest × simulador: MC, SS e SSC com erro < 1 % em q e Δu; HS ≈ 10 % (PLAXIS mais rígido no início) e HSsmall com rigidez inicial muito maior no PLAXIS (42–50 × 5–7 MPa).

## Organização do repositório

| caminho | conteúdo |
|---|---|
| `README.md` | introdução e rascunho do artigo |
| `ROADMAP.md, DECISOES.md` | etapas e decisões |
| `modelos.py, ensaio.py, parametros.py` | simulador de ponto de tensão (5 modelos), ensaios e parâmetros |
| `verificacao.py, rodar_comparacao.py` | verificações e comparação |
| `curvas_triaxial.csv, resumo_triaxial.csv` | resultados do simulador |
| `RESULTADOS.md` | tabelas da Fase 0 e da validação no PLAXIS |
| `plaxis/` | scripts do SoilTest (2D), logs e resultados (`plaxis/resultados/`) |
| `figuras/` | figuras do artigo |
| `referencias/, docs/` | referências ABNT; manual anterior e regras COBRAMSEG |

## Relação com outros repositórios

- **dados-sim-skempton/02-A-modelos** faz o CU da argila NA com os mesmos 5 modelos (MCC no lugar do SS) e foca no A de Skempton. Há sobreposição: recomenda-se que este repositório fique com **curvas, rigidez e velocidade (CD + CU)** e o dados-sim-skempton com **Af/su e Δu**.
- **dados-sim-af-ocr** e **dados-sim-trajetorias-tensoes**: mostraram no SoilTest que o HSsmall do PLAXIS difere do HS (dilatância de Li & Dafalias) — mesmo problema da diferença HS/HSsmall aqui.
- Os projetos do PLAXIS (`plaxis/projetos/`, ~23 MB) ficaram só no PC; são regeneráveis pelo script.

---

# Rascunho do artigo — formato COBRAMSEG 2026

> Regras em [`docs/COBRAMSEG2026.md`](docs/COBRAMSEG2026.md): **4 a 8 páginas**, template oficial, sem divulgação comercial, resumo + abstract, referências ABNT. Texto entre **[colchetes]** indica o que falta escrever; o restante já é texto de rascunho a partir dos resultados do repositório.

**Tema do congresso sugerido:** Modelagem numérica / propriedades e comportamento de solos

**Título:** Ensaios triaxiais CD e CU em argila mole com cinco modelos constitutivos: o que muda entre Mohr-Coulomb, Hardening Soil, HS small, Soft Soil e Soft Soil Creep

**Title:** Drained and undrained triaxial tests on soft clay with five constitutive models: Mohr-Coulomb, Hardening Soil, HS small, Soft Soil and Soft Soil Creep

**Autores:** [AUTORES — nome completo, filiação (instituição/empresa), cidade, e-mail; coautores, se houver]

## RESUMO

[RESUMO — um parágrafo com contexto, objetivo, método, principais números e conclusão; mesmo conteúdo do abstract; conferir o limite de palavras no template (sugestão: até 200 palavras)]

[Rascunho] A escolha do modelo constitutivo muda a resistência e a deformabilidade previstas para a mesma argila.
Este trabalho compara cinco modelos do PLAXIS em ensaios triaxiais drenados e não drenados de uma argila mole
normalmente adensada, com parâmetros coerentes entre si. As respostas foram obtidas em um simulador de ponto de
tensão e conferidas no PLAXIS SoilTest. Na condição não drenada, o Mohr-Coulomb fornece su 38 % a 46 % maior que os
demais, porque não gera excesso de poropressão plástico (Af = 1/3). O Soft Soil Creep mostra ganho de su de cerca
de 10 % por década de velocidade. [completar com rigidez/E50, validação e mensagem prática]

**PALAVRAS-CHAVE:** Ensaio triaxial; modelos constitutivos; argila mole; resistência não drenada; PLAXIS.

## ABSTRACT

[ABSTRACT — tradução fiel do resumo para o inglês, depois que o resumo estiver fechado]

**KEYWORDS:** Triaxial test; constitutive models; soft clay; undrained strength; PLAXIS.

## 1 INTRODUÇÃO

[INTRODUÇÃO — o que colocar: uso crescente de modelos avançados em projeto; o problema de calibrar parâmetros "equivalentes"; objetivo: mostrar as diferenças com um conjunto único de parâmetros; 0,6 página]

## 2 MODELOS CONSTITUTIVOS

[FUNDAMENTAÇÃO — o que colocar: resumo de cada modelo em 3 a 4 linhas (superfícies, endurecimento, rigidez, fluência) e Tabela 1 com os parâmetros; 1 página]

Parâmetros comuns: φ' = 25°, c' = 0, ψ = 0; λ* = 0,10; κ* = 0,025; μ* = 0,004 (τ = 1 dia). HS: Eoed,ref = 1000; Eur,ref = 7200; E50,ref = 1250 kPa; m = 1; Rf = 0,9; α = 0,832; β = 0,0689. HS small: G0,ref = 12 000 kPa; γ0,7 = 1,5×10⁻⁴. MC: E = 2500 kPa; ν = 0,30. [Tabela 1]

## 3 METODOLOGIA

[METODOLOGIA — o que colocar: simulador de ponto de tensão, ensaios CD/CU a σ'3 = 200 kPa até 20 %, velocidades do SSC, verificações analíticas e validação no SoilTest; 1 página]

## 4 RESULTADOS E DISCUSSÃO

[RESULTADOS — o que colocar: Fig. 1 (curvas), Tabela 2 (resumo), Fig. 2 (validação), Fig. 3 (velocidade no SSC); discutir su do MC, rigidez do HS × SS, pico e amolecimento do SSC; 3,5 páginas]

![Fig. 1](figuras/Fig01_triaxial_5modelos.png)

**Figura 1.** Ensaios CD e CU com os cinco modelos (σ'3 = 200 kPa).

| modelo | CD q 20 % (kPa) | CD E50 (kPa) | CU su (kPa) | Δu pico (kPa) | Af |
|---|---|---|---|---|---|
| MC | 292,8 | 2500 | 98,4 | 65,6 | 0,33 |
| HS | 228,4 | 2231 | 67,5* | 90,2 | 0,67 |
| HS small | 228,4 | 2233 | 67,5* | 90,2 | 0,67 |
| SS | 292,8 | 4815 | 71,1 | 102,8 | 0,72 |
| SSC (1 %/h) | 292,8 | 5210 | 80,6 | 89,9 | 0,56 |

**Tabela 2.** Resumo do simulador (* q ainda crescendo em 20 %; no PLAXIS SoilTest: HS 69,9 e HS small 65,0 kPa).

![Fig. 2](figuras/Fig02_validacao_plaxis.png)

**Figura 2.** Simulador × PLAXIS SoilTest. MC, SS e SSC com erro < 1 %; HS e HS small: ver texto.

![Fig. 3](figuras/Fig03_ssc_velocidade.png)

**Figura 3.** SSC: su = 73,5; 80,6 e 88,4 kPa a 0,1; 1 e 10 %/h.

[completar a discussão: MC sem Δu plástico; HS muito mais deformável que o SS no cisalhamento com o mesmo Eoed/Eur
(E50 = 1,25·Eoed); SS/SSC com pico em ~1,5 % no CU; HS small do PLAXIS com rigidez inicial próxima de E0]

## 5 CONCLUSÕES

[CONCLUSÕES — o que colocar: 3 a 5 conclusões com números; limitação (um só nível de tensão, só NC); próximos passos (OCR, equivalência MC ↔ HS); 0,4 página]

## AGRADECIMENTOS

[AGRADECIMENTOS — opcional; instituições, licenças de software, quem cedeu dados]

## REFERÊNCIAS BIBLIOGRÁFICAS

[REFERÊNCIAS — ABNT NBR 6023, ordem alfabética; só o que for citado no texto. Lista de trabalho em [`referencias/REFERENCIAS.md`](referencias/REFERENCIAS.md)]

## Orçamento de páginas (meta: 8 páginas no template)

| parte | páginas | figuras/tabelas |
|---|---|---|
| Título, resumo, abstract | 0,6 | — |
| 1 Introdução | 0,6 | — |
| 2 Modelos | 1,0 | Tabela 1 |
| 3 Metodologia | 1,0 | — |
| 4 Resultados | 3,5 | Figs. 1–3, Tabela 2 |
| 5 Conclusões | 0,4 | — |
| Referências | 0,9 | — |

