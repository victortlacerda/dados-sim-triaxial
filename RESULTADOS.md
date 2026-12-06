# Resultados — Fase 0 (argila mole NC, triaxial isotrópico, σ3' = 200 kPa)

Parâmetros: φ' = 25°, c' = 0, ψ = 0; λ* = 0,10, κ* = 0,025, μ* = 0,004 (τ = 1 dia); HS: Eoed,ref = 1000, Eur,ref = 7200, E50,ref = 1250 kPa, m = 1, Rf = 0,9, α = 0,832, β = 0,0689; HSsmall: G0,ref = 12 000 kPa, γ0,7 = 1,5e-4; MC: E = 2500 kPa, ν = 0,30; SSC: CU 1 %/h, CD 0,1 %/h.

| modelo | CD q 5% (kPa) | CD q 20% | CD εv 20% (%) | CD E50 (kPa) | CU su (kPa) | ε pico (%) | Δu pico (kPa) | Af | p'f (kPa) | CU Eu50 (kPa) |
|---|---|---|---|---|---|---|---|---|---|---|
| MC | 125 | 292.8 | 4.685 | 2500 | 98.38 | 6.822 | 65.59 | 0.3333 | 200 | 2885 |
| HS | 112.5 | 228.4 | 5.538 | 2231 | 67.48 | 20 | 90.22 | 0.6686 | 154.8 | 3258 |
| HSsmall | 112.6 | 228.4 | 5.536 | 2233 | 67.48 | 20 | 90.23 | 0.6686 | 154.8 | 3264 |
| SS | 201 | 292.8 | 7.222 | 4815 | 71.12 | 1.572 | 102.8 | 0.7227 | 144.6 | 1.909e+04 |
| SSC | 203 | 292.8 | 7.842 | 5210 | 80.6 | 1.492 | 89.85 | 0.5574 | 163.9 | 2.167e+04 |

HS e HSsmall: q ainda crescendo em 20% no CU (su ≥ valor indicado).

SSC, su por velocidade (CU): 0,1 %/h = 73,5; 1 %/h = 80,6; 10 %/h = 88,4 kPa (+9,6% por década).

## Achados
- MC superestima su (trajetória vertical, Δu = q/3).
- Com o mesmo Eoed e Eur, E50 = 1,25·Eoed deixa o HS muito mais deformável que o SS no cisalhamento.
- HSsmall ≈ HS acima de ~0,05% no NC isotrópico (plasticidade ativa desde q = 0).
- SS/SSC: alta rigidez inicial no CU e pico em ~1,5%; o SSC amolece após o pico.

# Validação contra o PLAXIS SoilTest (05/12/2026)

Rodada real: `RODAR_PLAXIS_TRIAXIAL.bat` (triaxial_soiltest.py), PLAXIS 2D Input + SoilTest, mesmos parâmetros,
σ'3 = 200 kPa, CD e CU até 20 %, 10 casos sem erro (≈ 50 s no total). Erro = máx |PLAXIS − simulador| / q máx,
para ε1 de 0,01 a 20 %. Figura: `plaxis/resultados/validacao_plaxis.png`.

| caso | erro q | erro Δu | q 20 % (ou su) PLAXIS × simulador | Esec 0,01 % (MPa) PLAXIS × sim | passa (< 2 %) |
|---|---|---|---|---|---|
| MC CD | 0,0 % | — | 292,8 × 292,8 | 2,50 × 2,50 | sim |
| MC CU | 0,7 % | 0,8 % | su 99,1 × 98,4 | 2,87 × 2,88 | sim |
| SS CD | 0,1 % | — | 292,8 × 292,8 | 9,67 × 9,82 | sim |
| SS CU | 0,5 % | 0,7 % | su 71,2 × 71,1 | 21,8 × 21,9 | sim |
| SSC CD | 0,4 % | — | 292,8 × 292,8 | 15,9 × 15,9 | sim |
| SSC CU | 0,7 % | 0,4 % | su 80,8 × 80,6 | 21,9 × 21,9 | sim |
| HS CD | 9,9 % | — | 246,5 × 228,4 | 5,89 × 4,19 | não |
| HS CU | 10,4 % | 6,5 % | su 69,9 × 67,5 | 7,65 × 5,36 | não |
| HSsmall CD | 9,7 % | — | 245,8 × 228,4 | **42,3 × 5,19** | não |
| HSsmall CU | 11,3 % | 10,2 % | su 65,0 × 67,5 | **50,2 × 6,63** | não |

## Leitura
- **MC, Soft Soil e Soft Soil Creep validados** (erro < 1 % em q e Δu, curva inteira, inclusive o pico e o
  amolecimento do SSC no CU e a fluência pela duração do ensaio). O atributo `Triaxial.Duration` do SoilTest impõe a
  velocidade no SSC; `muModified` é o nome do μ*. Primeira rodada do SSC no SoilTest.
- **HS:** o PLAXIS é mais rígido no cisalhamento (Esec inicial 5,9 × 4,2 MPa no CD, 7,7 × 5,4 no CU), mas a
  deformação volumétrica bate (εv 20 %: 5,8 × 5,5 %), então o cap (α = 0,832, β = 0,0689) está coerente. A curva
  q × ε1 do PLAXIS fica perto da hipérbole pura (sem cap) mesmo com o cap ativo. Testado no simulador: acoplar o γp
  à deformação plástica do cap reduz o erro do CD de 9,9 % para 4–5 %, mas não explica a rigidez inicial maior
  (razão ≈ 1,18 em ε → 0, onde a hipérbole dá 2·E50). Causa ainda em aberto.
- **HSsmall:** no PLAXIS a rigidez a pequenas deformações aparece mesmo no NC isotrópico (Esec 42–50 MPa em 0,01 %,
  perto de E0), e a curva fica mais macia que a do HS em grandes deformações (su 65,0 × 69,9). O simulador estava
  errado aqui: o HSsmall do PLAXIS não deixa a plasticidade cisalhante dominar desde q = 0 (modificação da lei de
  endurecimento de Benz, 2007). **O achado 3 da Fase 0 ("HSsmall ≈ HS acima de 0,05 %") não vale para o PLAXIS** e
  sai do artigo até o simulador ser corrigido.
- Para o artigo, o PLAXIS SoilTest passa a ser a referência dos modelos HS e HSsmall; o simulador vale como
  referência para MC, SS e SSC (verificado contra solução fechada e contra o PLAXIS).
