"""Recorta os modelos dos pets, criados por gerar.py, e grava em assets/pets/<nome>.webp, todos virados para a direita.

Uso:  pip install pillow numpy scipy
      python acabar.py PASTA_DA_ARTE_BRUTA [nome ...]
Os pontos e limites abaixo valem para as imagens escolhidas. Se gerar outras, refaça.
"""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

SAIDA = pathlib.Path(__file__).resolve().parents[2] / 'assets/pets'
ALTURA = 440
# Contorno da raposa de gelo: o pelo na sombra tem a cor do fundo, então o corpo é marcado à mão
GELO = [(462, 115), (440, 130), (440, 220), (462, 290), (425, 360), (420, 420), (330, 510), (290, 560), (270, 630), (190, 690), (140, 770), (150, 850),
        (190, 885), (270, 890), (350, 870), (385, 912), (440, 918), (440, 880), (490, 890), (545, 895), (560, 940), (615, 942), (625, 925), (700, 925),
        (700, 890), (665, 860), (655, 740), (690, 650), (735, 540), (790, 400), (790, 310), (755, 260), (760, 160), (735, 95), (700, 95), (640, 160), (540, 160)]
GELO_VAOS = [[(512, 800), (528, 775), (545, 765), (540, 850), (520, 835)], [(580, 725), (600, 705), (618, 880), (598, 885)]]
# Chama solta na frente do focinho da raposa de brasa
CHAMA = [(330, 130), (400, 130), (425, 240), (443, 290), (443, 318), (462, 330), (480, 350), (520, 356), (520, 395), (340, 395)]


def cores(a):
    return a.max(-1) - a.min(-1), a.mean(-1)


def fundo_liso(a):
    """Cor do fundo em cada ponto, ajustada pela moldura da imagem."""
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w] / 1000
    X = np.stack([np.ones_like(x), x, y, x * x, y * y, x * y], -1).astype(np.float32)
    m = np.zeros((h, w), bool)
    m[:16] = m[-16:] = m[:, :16] = m[:, -16:] = True
    for _ in range(5):
        bg = X @ np.linalg.lstsq(X[m], a[m], rcond=None)[0]
        m = np.abs(a - bg).max(-1) < 7
    return bg


def fechar(al, vao=None, folga=4):
    """Tampa os buracos no corpo, menos os vãos grandes entre as pernas, e guarda só o corpo principal."""
    vazio = al < .5
    rot, n = ndimage.label(vazio)
    idx = range(1, n + 1)
    tam = ndimage.sum(vazio, rot, idx)
    meio = ndimage.center_of_mass(vazio, rot, idx)
    borda = set(np.unique(np.r_[rot[0], rot[-1], rot[:, 0], rot[:, -1]])) - {0}
    fora = np.isin(rot, [i + 1 for i in range(n) if i + 1 in borda or (vao and tam[i] > vao[0] and meio[i][0] > vao[1])])
    al = np.where(ndimage.binary_dilation(fora, iterations=3), al, 1)
    corpos, n = ndimage.label(al > .5)
    maior = 1 + int(np.argmax(ndimage.sum(al > .5, corpos, range(1, n + 1))))
    return al * ndimage.binary_dilation(corpos == maior, iterations=folga)


def limpar(a, bg, al):
    """Tira a cor do fundo que sobra nos pixels meio transparentes."""
    k = al[..., None]
    return np.where(k > .05, (a - bg * (1 - k)) / np.maximum(k, .05), 0).clip(0, 255)


def suave(x):
    return np.clip(ndimage.gaussian_filter(x, .8), 0, 1)


def raposa_brasa(im):
    c = np.array([160, 159, 157], np.float32)
    ImageDraw.Draw(im).polygon(CHAMA, fill=tuple(int(v) for v in c))
    a = np.asarray(im).astype(np.float32)
    sat, lum = cores(a)
    al = suave(np.maximum((sat - 26) / 26, (74 - lum) / 20))
    al[:930] = np.maximum(al[:930], np.clip((np.abs(a - c).max(-1)[:930] - 22) / 24, 0, 1))
    al = fechar(al, (1500, 720), 5)
    return limpar(a, c, al), al


def raposa_gelo(im):
    a, bg = np.asarray(im).astype(np.float32), np.array([125, 132, 137], np.float32)

    def mascara(poligonos):
        m = Image.new('L', im.size)
        for p in poligonos:
            ImageDraw.Draw(m).polygon(p, fill=255)
        return np.asarray(m) > 0
    m = mascara([GELO])
    pelo = np.clip((a.mean(-1) - bg.mean() - 10) / 40, 0, 1)
    al = np.where(ndimage.binary_erosion(m, iterations=9), 1, pelo * ndimage.binary_dilation(m, iterations=26))
    al[905:][~ndimage.binary_dilation(m, iterations=4)[905:]] = 0
    al = ndimage.gaussian_filter(np.where(mascara(GELO_VAOS), pelo * .6, al).astype(np.float32), 1)
    return limpar(a, bg, al) * np.array([.93, 1, 1.06]), al


def corpo_escuro(lum_max, sat_min, vao, limite=None):
    """Para pets escuros ou coloridos: a sombra no chão é cinza e mais clara que o corpo, e sai sozinha."""
    def f(im):
        a = np.asarray(im).astype(np.float32).copy()
        if limite:  # tinta escorrendo embaixo das garras do corvo
            a[limite[1]:] = a[0, 0]
        sat, lum = cores(a)
        d = np.maximum((lum_max - lum) / 20, (sat - sat_min) / 20)
        if limite:
            d[limite[0]:limite[1]][sat[limite[0]:limite[1]] > 60] = 0
        al = fechar(suave(d), vao)
        return a, np.minimum(al, ndimage.grey_erosion(al, size=(3, 3)))
    return f


def lobo(im):
    a = np.asarray(im).astype(np.float32)
    bg = fundo_liso(a)
    al = fechar(suave((np.abs(a - bg).max(-1) - 14) / 26), None, 3)
    return limpar(a, bg, al) * 1.15 + [0, 14, 20], al  # o jogo deixa as patas transparentes


# nome no jogo: (arquivo, recorte, vira para a direita)
PETS = {
    'fox_ember': ('raposa_brasa', raposa_brasa, False),
    'fox_frost': ('raposa_gelo', raposa_gelo, False),
    'fox_shadow': ('raposa_sombra', corpo_escuro(80, 22, (600, 620)), False),
    'ash_raven': ('corvo_cinzas', corpo_escuro(118, 35, (2500, 0), (775, 845)), True),
    'spectral_wolf': ('lobo_espectral', lobo, True),
    'abyss_dragon': ('dragao_abissal_realista', corpo_escuro(92, 24, (900, 740)), True),
    'venom_dragon': ('dragao_venenoso_realista', corpo_escuro(76, 30, (900, 0)), False),
}


def main(bruto, nomes):
    SAIDA.mkdir(exist_ok=True)
    for nome in nomes or PETS:
        arquivo, recorte, vira = PETS[nome]
        cor, al = recorte(Image.open(pathlib.Path(bruto) / f'{arquivo}.png').convert('RGB'))
        im = Image.fromarray(np.dstack([cor.clip(0, 255), al * 255]).astype(np.uint8), 'RGBA')
        im = im.crop(Image.fromarray(((al > .15) * 255).astype(np.uint8)).getbbox())
        if vira:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        im = im.resize((round(im.width * ALTURA / im.height), ALTURA), Image.LANCZOS)
        im.save(SAIDA / f'{nome}.webp', quality=88, method=6)
        print(nome, im.size)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
