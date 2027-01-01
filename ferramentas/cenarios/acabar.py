"""Finaliza a arte bruta dos cenários, criada por gerar.py, e grava em assets/cenarios/ no formato da arena.

Uso:  python acabar.py PASTA_DA_ARTE_BRUTA [nome ...]
"""
import pathlib
import sys

from PIL import Image

SAIDA = pathlib.Path(__file__).resolve().parents[2] / 'assets/cenarios'
FORMATO = 1040 / 508  # tamanho em que BattleRenderer.drawBackdrop25D() desenha o fundo
ZONAS = ['forest', 'catacombs', 'swamp', 'citadel', 'glacier', 'abyss', 'sanctuary']


if __name__ == '__main__':
    SAIDA.mkdir(exist_ok=True)
    for nome in sys.argv[2:] or ZONAS:
        im = Image.open(pathlib.Path(sys.argv[1]) / f'{nome}.png').convert('RGB')
        sobra = (im.width - round(im.height * FORMATO)) // 2
        im.crop((sobra, 0, im.width - sobra, im.height)).save(SAIDA / f'{nome}.webp', quality=84, method=6)
        print(nome)
