"""Finaliza a arte bruta do Chefe Mundial, criada por gerar.py, e grava em assets/titans/.

De cada Titã saem 3 arquivos: _arena (fundo), _beirada (a frente da plataforma, que cobre os pés dele) e _corpo.
Uso:  python acabar.py PASTA_DA_ARTE_BRUTA [nome ...]
As beiradas abaixo valem para as imagens escolhidas. Se gerar outras, refaça os pontos.
"""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

SAIDA = pathlib.Path(__file__).resolve().parents[2] / 'assets/titans'
# linha da beirada na arena bruta (1216x832), da esquerda para a direita
BEIRADA = {
    'vorgath': [(0, 534), (164, 547), (361, 569), (459, 580), (547, 618), (656, 623), (755, 634), (771, 662), (765, 695), (831, 711), (875, 700), (940, 678), (1028, 647), (1094, 634), (1216, 607)],
    'hrimgar': [(0, 640), (300, 648), (560, 655), (640, 664), (700, 660), (780, 672), (860, 668), (930, 676), (1000, 655), (1080, 640), (1130, 622), (1216, 600)],
    'nhalgor': [(0, 832), (330, 832), (350, 740), (420, 708), (500, 694), (530, 676), (560, 652), (590, 660), (640, 652), (680, 642), (725, 662), (760, 650),
                (840, 640), (920, 642), (950, 645), (1000, 648), (1060, 632), (1130, 640), (1170, 622), (1216, 600)],
}
ESCUROS = {'nhalgor'}  # corpo escuro: todo cinza claro preso entre braço, chifre e asa é fundo
CONTORNO = {'nhalgor': (150, 26, 44)}  # o amarelo grosso do contorno vira um brilho da cor da arena


def arena(nome, bruto):
    im = Image.open(bruto / f'arena_{nome}.png').convert('RGB')
    corte = (0, im.height - round(im.width / 1.5), im.width, im.height)
    im.crop(corte).save(SAIDA / f'{nome}_arena.webp', quality=86, method=6)
    m = Image.new('L', im.size)
    ImageDraw.Draw(m).polygon(BEIRADA[nome] + [(im.width, im.height), (0, im.height)], fill=255)
    f = im.convert('RGBA')
    f.putalpha(m.filter(ImageFilter.GaussianBlur(9 if nome == 'hrimgar' else 3)))  # na neve a passagem é macia
    f.crop(corte).save(SAIDA / f'{nome}_beirada.webp', quality=86, method=6)


def corpo(nome, bruto):
    a = np.asarray(Image.open(bruto / f'titan_{nome}.png').convert('RGB')).astype(np.float32)
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w] / 1000
    X = np.stack([np.ones_like(x), x, y, x * x, y * y, x * y], -1).astype(np.float32)
    m = np.zeros((h, w), bool)
    m[:18] = m[-18:] = m[:, :18] = m[:, -18:] = True
    for _ in range(5):  # cor do fundo cinza, ajustada pela moldura
        bg = X @ np.linalg.lstsq(X[m], a[m], rcond=None)[0]
        m = np.abs(a - bg).max(-1) < 7
    # fundo é cinza sem cor e claro; a sombra suave em volta do corpo também sai
    sat = a.max(-1) - a.min(-1)
    falta = (bg - a).max(-1)
    d = np.maximum(falta - 34, (sat - 30) * 1.4)
    larg = 34
    if nome == 'hrimgar':  # gelo e barba são quase da cor do fundo, e aqui não há sombra em volta: corte fino
        d, larg = np.abs(a - bg).max(-1) - 7, 14
    d = ndimage.gaussian_filter(d, .7)
    al = np.clip(d / larg, 0, 1)
    vazio = al < .5
    rot, n = ndimage.label(vazio)
    tam = ndimage.sum(vazio, rot, range(1, n + 1))
    borda = set(np.unique(np.r_[rot[0], rot[-1], rot[:, 0], rot[:, -1]])) - {0}
    lisos = ndimage.mean(np.abs(a - bg).max(-1), rot, range(1, n + 1))
    fundo = np.isin(rot, [i + 1 for i in range(n) if i + 1 in borda or (tam[i] > (90 if nome in ESCUROS else 3000) and lisos[i] < 30)])
    al = np.where(ndimage.binary_dilation(fundo, iterations=3), al, 1)
    if nome in ESCUROS:
        cinza = ndimage.binary_opening((sat < 30) & (a.mean(-1) > 92), iterations=3)
        rot, n = ndimage.label(cinza)
        tam = ndimage.sum(cinza, rot, range(1, n + 1))
        vao = np.isin(rot, [i + 1 for i in range(n) if tam[i] > 700])
        al *= 1 - ndimage.gaussian_filter(ndimage.binary_dilation(vao, iterations=4).astype(np.float32), 1.2)
    corpos, n = ndimage.label(al > .5)
    maior = 1 + int(np.argmax(ndimage.sum(al > .5, corpos, range(1, n + 1))))
    al *= ndimage.binary_dilation(corpos == maior, iterations=2)
    al = np.minimum(al, ndimage.grey_erosion(al, size=(3, 3)) * .6 + al * .4)
    cor = np.where(al[..., None] > .02, (a - bg * (1 - al[..., None])) / np.maximum(al[..., None], .02), 0).clip(0, 255)
    if nome in CONTORNO:
        r, g, b = cor[..., 0], cor[..., 1], cor[..., 2]
        perto = ndimage.distance_transform_edt(al > .5) < 26
        k = np.clip((np.minimum(r, g) - b - 18) / 40, 0, 1) * perto
        k = np.maximum(k, np.clip((np.minimum(r, g) - b - 55) / 40, 0, 1))  # sobras de contorno no meio do corpo
        k = ndimage.gaussian_filter(k, .8)[..., None]
        lum = cor.max(-1, keepdims=True) / 255
        cor = cor * (1 - k) + np.array(CONTORNO[nome]) * lum * k
    out = Image.fromarray(np.dstack([cor, al * 255]).astype(np.uint8), 'RGBA')
    out = out.crop(Image.fromarray(((al > .3) * 255).astype(np.uint8)).getbbox())
    out.save(SAIDA / f'{nome}_corpo.webp', quality=88, method=6)


if __name__ == '__main__':
    SAIDA.mkdir(exist_ok=True)
    for nome in sys.argv[2:] or BEIRADA:
        arena(nome, pathlib.Path(sys.argv[1]))
        corpo(nome, pathlib.Path(sys.argv[1]))
        print(nome)
