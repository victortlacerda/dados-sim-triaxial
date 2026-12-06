# Validação no PLAXIS SoilTest

Dê dois cliques em `RODAR_PLAXIS_TRIAXIAL.bat`, na pasta dados-sim-triaxial.

1. Conecta ao PLAXIS Input na porta 10000 (senha de `senha_plaxis.txt`, procurada nesta pasta, na de cima e em
   `artigos-dados\geo-dados-sim`). Se o Input não estiver aberto, abre o PLAXIS 2D com o servidor de scripts: clique
   em **Continue** no aviso de licença. Funciona também com o PLAXIS 3D Input aberto na porta 10000.
2. Para cada modelo (MC, HS, HSsmall, SS, SSC): cria o material `TRX_<modelo>` no Input, abre o SoilTest com ele
   (`g_i.soiltest`), roda o Triaxial CD e CU em σ'3 = 200 kPa até 20 % (e uma rodada fina até 0,5 %) e fecha a janela.
   É o mesmo fluxo do `plaxis3d-automacao/soiltest`, validado no PLAXIS real.
3. Saídas em `resultados\`: `plaxis_<modelo>_<CD|CU>.csv`, `soiltest_<modelo>.json` (atributos aceitos, echo,
   erros) e a comparação com o simulador: `validacao_plaxis.png`, `.csv` e `.md` (meta: erro < 2 % de q máx).

Opções: `RODAR_PLAXIS_TRIAXIAL.bat --modelos HS,SS` · `--refazer`. Parar entre modelos: crie `PARAR_triaxial.txt`.

`triaxial_plaxis.py` (elemento axissimétrico no PLAXIS 2D) foi a 1.ª tentativa e não é mais usado.

## Diferenças esperadas em relação ao simulador
- HS/HSsmall: K0nc e Rf ficam nos padrões do PLAXIS (1 − sen φ' e 0,9, os mesmos do simulador); α e β do cap são
  calculados pelo PLAXIS. O simulador usa α = 0,832 e β = 0,0689, calibrados no edométrico.
- SSC: primeiro uso do Soft Soil Creep no SoilTest. O script procura um atributo de duração no Triaxial para impor
  a velocidade (CU 1 %/h, CD 0,1 %/h) e registra no json se conseguiu.
- c' = 0: se o SoilTest recusar, o script usa 0,1 kPa e registra.
