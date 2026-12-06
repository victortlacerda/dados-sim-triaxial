> Manual técnico original do repositório (antes era o README da raiz). O README da raiz agora traz a introdução e o rascunho do artigo.

# dados-sim-triaxial

Triaxial CID e CIU no ponto de tensão com cinco modelos do PLAXIS (MC, HS, HSsmall, Soft Soil, Soft Soil Creep),
em p'–q, integração explícita com passos pequenos e multi-superfície de Koiter.

- `modelos.py`: os 5 modelos (formulação do Material Models Manual)
- `ensaio.py`: driver CD (σ3' constante), CU (εv = 0) e edométrico
- `parametros.py`: argila mole NC com parâmetros coerentes entre modelos; calibra α e β do cap do HS no edométrico (K0nc e Eoedref)
- `verificacao.py`: hipérbole do HS, su do MC, trajetória analítica do SS no CU, normalização por σ3'
- `rodar_comparacao.py`: curvas, `curvas_triaxial.csv`, `resumo_triaxial.csv` e figuras

Rodar: `python verificacao.py` e `python rodar_comparacao.py` (≈10 s).
