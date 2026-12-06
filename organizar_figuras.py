"""Copia as figuras geradas pelos scripts para figuras/ com a numeração do artigo."""
import os, shutil

AQUI = os.path.dirname(os.path.abspath(__file__))
MAPA = [
    ('comparacao_triaxial_5modelos.png', 'Fig01_triaxial_5modelos.png'),
    ('plaxis/resultados/validacao_plaxis.png', 'Fig02_validacao_plaxis.png'),
    ('ssc_velocidade_cu.png', 'Fig03_ssc_velocidade.png'),
]

for src, nome in MAPA:
    s = os.path.join(AQUI, *src.split('/'))
    if os.path.exists(s):
        shutil.copy2(s, os.path.join(AQUI, 'figuras', nome))
        print('ok ', nome)
    else:
        print('falta', src)
