# Registro de decisões — dados-sim-triaxial

Cada entrada diz **o que** foi decidido, **por quê** e **onde** está no repositório.

### D01 — Parâmetros coerentes entre modelos a partir de uma única argila (φ' = 25°, λ* = 0,10, κ* = 0,025, μ* = 0,004)
- **Por quê:** diferenças entre curvas devem vir do modelo e não da escolha de parâmetros
- **Onde:** `parametros.py`, `RESULTADOS.md`

### D02 — Cap do HS calibrado no edométrico para reproduzir K0nc e Eoedref (α = 0,832; β = 0,0689)
- **Por quê:** garantir o mesmo comportamento de compressão que o SS
- **Onde:** `parametros.py`

### D03 — Integração explícita com passos pequenos e multissuperfície de Koiter
- **Por quê:** simplicidade e controle do erro em ponto material
- **Onde:** `modelos.py`

### D04 — SSC rodado com velocidade explícita (CU 1 %/h; CD 0,1 %/h) e `Triaxial.Duration` no SoilTest
- **Por quê:** o SSC depende da velocidade; sem isso a comparação não tem sentido
- **Onde:** `plaxis/triaxial_soiltest.py`

### D05 — PLAXIS SoilTest passa a ser a referência para HS e HSsmall; simulador fica como referência para MC, SS e SSC
- **Por quê:** simulador validado < 1 % para MC/SS/SSC; HS/HSsmall com ~10 % de diferença e causa em aberto
- **Onde:** `RESULTADOS.md`

### D06 — Achado "HSsmall ≈ HS acima de 0,05 %" retirado do artigo
- **Por quê:** não vale no PLAXIS (modificação de Benz, 2007, na lei de endurecimento)
- **Onde:** `RESULTADOS.md`

### D07 — Projetos .p2dx do PLAXIS (`plaxis/projetos/`) não vão para o GitHub
- **Por quê:** 23 MB de arquivos binários regeneráveis
- **Onde:** .gitignore

### D08 — Estrutura padrão da série artigos-dados (README = introdução + rascunho do artigo; ROADMAP.md; DECISOES.md; docs/; figuras/; referencias/)
- **Por quê:** deixar todos os repositórios com a mesma cara e o artigo pronto para preencher no formato COBRAMSEG 2026
- **Onde:** raiz do repositório; regras em docs/COBRAMSEG2026.md

### D09 — O README técnico anterior foi preservado em docs/README_tecnico.md (links corrigidos)
- **Por quê:** o README da raiz passou a ser o texto do artigo; o manual de uso continua disponível
- **Onde:** docs/README_tecnico.md

### D10 — figuras/ guarda cópias numeradas na ordem do artigo; os scripts não foram alterados
- **Por quê:** organizar as imagens sem arriscar quebrar caminhos dos scripts já validados
- **Onde:** figuras/README.md (índice com legenda, origem e script) e organizar_figuras.py
