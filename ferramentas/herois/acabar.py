"""Recorta e finaliza a arte bruta das heroínas, criada por gerar.py, e grava em assets/.

Uso:  python acabar.py PASTA_DA_ARTE_BRUTA
Os polígonos abaixo valem para as imagens escolhidas. Se gerar outras, confira o recorte e ajuste.
"""

import pathlib
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ASSETS = pathlib.Path(__file__).resolve().parents[2] / 'assets'
BRUTO = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.')


def caixa(s):
    return s.getchannel('A').point(lambda v: 255 if v > 60 else 0).getbbox()


def recortar(arq, lim=(10, 34), furo=60, inteiro=False):
    """Tira o fundo cinza liso, mesmo dentro de vãos, e limpa a borda do cinza que vazou."""
    im = (arq if isinstance(arq, Image.Image) else Image.open(arq)).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    # cor do fundo: ajuste suave (plano) pela moldura
    y, x = np.mgrid[0:h, 0:w]
    X = np.stack([np.ones_like(x), x / w, y / h, (x / w) ** 2, (y / h) ** 2, (x / w) * (y / h)], -1).astype(np.float32)
    b = 18
    m = np.zeros((h, w), bool)
    m[:b] = m[-b:] = m[:, :b] = m[:, -b:] = True
    for _ in range(4):
        c = np.linalg.lstsq(X[m], a[m], rcond=None)[0]
        bg = X @ c
        d = np.abs(a - bg).max(-1)
        m = d < 7
    d = np.asarray(Image.fromarray(np.clip(d * 4, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))).astype(np.float32) / 4
    al = np.clip((d - lim[0]) / (lim[1] - lim[0]), 0, 1)
    # só é fundo o que liga à borda ou forma um vão grande de cinza igual ao fundo
    f = Image.fromarray(((al < 0.5) * 255).astype(np.uint8))
    pad = Image.new('L', (w + 2, h + 2), 255)
    pad.paste(f, (1, 1))
    ImageDraw.floodfill(pad, (0, 0), 128)
    q = np.asarray(pad)[1:-1, 1:-1].copy()
    fundo = q == 128
    ilha = Image.fromarray(q)
    for yy in range(0, h, 3):
        for xx in range(0, w, 3):
            if ilha.getpixel((xx, yy)) == 255:
                ImageDraw.floodfill(ilha, (xx, yy), 64)
                z = np.asarray(ilha) == 64
                if z.sum() > furo and d[z].mean() < 6:
                    fundo |= z
                t = np.asarray(ilha).copy()
                t[z] = 0
                ilha = Image.fromarray(t)
    perto = np.asarray(Image.fromarray((fundo * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9))) > 0
    al = np.where(perto, al, 1.0)
    al = np.where(fundo & (al < 0.5), al, al)
    cor = np.where(al[..., None] > 0.02, (a - bg * (1 - al[..., None])) / np.maximum(al[..., None], 0.02), 0)
    out = Image.fromarray(np.dstack([np.clip(cor, 0, 255), al * 255]).astype(np.uint8), 'RGBA')
    if inteiro:
        return out
    return out.crop(Image.fromarray(((al > 0.3) * 255).astype(np.uint8)).getbbox())


def contorno(s, larg=1.6):
    """Contorno escuro fino, como nas artes originais; também cobre o resto de cinza da borda."""
    a = s.getchannel('A')
    dentro = a.filter(ImageFilter.MinFilter(3))
    W = Image.new('RGBA', (s.width + 8, s.height + 8))
    k = Image.new('L', W.size)
    k.paste(a, (4, 4))
    esc = k.point(lambda v: 255 if v > 110 else int(v * 0.6)).filter(ImageFilter.GaussianBlur(larg * 0.7)).point(lambda v: min(255, int(v * 1.7)))
    base = Image.new('RGBA', W.size, (14, 11, 14, 255))
    base.putalpha(esc)
    c = s.copy()
    c.putalpha(dentro)
    W.paste(c, (4, 4))
    base.alpha_composite(W)
    return base


def sem_cinza(s, pol, fundo=178, tol=26):
    """Dentro do polígono (cabelo), apaga o cinza do fundo preso entre os fios."""
    a = np.asarray(s).astype(np.float32).copy()
    m = Image.new('L', s.size)
    ImageDraw.Draw(m).polygon(pol, fill=255)
    c = a[..., :3]
    sat = c.max(-1) - c.min(-1)
    lum = c.mean(-1)
    g = np.clip(1 - (sat - 10) / 16, 0, 1) * np.clip(1 - (np.abs(lum - fundo) - tol) / 14, 0, 1) * (np.asarray(m) > 0)
    a[..., 3] *= 1 - g
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def fecha(s, alt):
    s = contorno(s)
    s = s.crop(caixa(s))
    return s.resize((round(s.width * alt / s.height), alt), Image.LANCZOS)


def escudo(s, tipo):
    """Pose de defesa: a parada com o mesmo escudo mágico dos heróis originais."""
    s = s.resize((round(s.width * 600 / s.height), 600), Image.LANCZOS)
    k = 4
    c = Image.new('RGBA', (s.width * k, 600 * k))
    d = ImageDraw.Draw(c)
    e = lambda p: [(x * k, y * k) for x, y in p]

    def forma(p, cor, l, ench=None):
        if ench:
            d.polygon(e(p), fill=ench)
        d.line(e(p + [p[0], p[1]]), fill=cor, width=l * k, joint='curve')

    if tipo == 'w':
        X, Y = 0.63 * s.width, 260
        esc = 1.05
        q = lambda P: [(X + (x - 412) * esc, Y + (y - 240) * esc) for x, y in P]
        forma(q([(365, 133), (462, 133), (472, 250), (412, 357), (355, 250)]), (252, 228, 112, 255), 5, (230, 184, 60, 105))
        forma(q([(380, 152), (446, 152), (453, 244), (412, 326), (374, 244)]), (230, 160, 40, 255), 2)
        d.line(e(q([(412, 152), (412, 326)])), fill=(252, 236, 150, 200), width=2 * k)
        d.line(e(q([(377, 223), (451, 223)])), fill=(252, 236, 150, 200), width=2 * k)
        x, y = q([(412, 223)])[0]
        d.ellipse(e([(x - 14, y - 14), (x + 14, y + 14)]), outline=(255, 255, 240, 255), width=3 * k, fill=(252, 240, 170, 150))
    elif tipo == 'm':
        X, Y = 0.68 * s.width, 300
        hexa = lambda r: [(X + r * np.cos(t), Y + r * np.sin(t)) for t in np.arange(6) * np.pi / 3]
        forma(hexa(108), (192, 132, 252, 255), 5, (124, 58, 237, 105))
        forma(hexa(70), (250, 225, 120, 255), 3)
    else:
        X, Y = 0.56 * s.width, 270
        d.line(e([(X - 72, Y - 72), (X + 72, Y + 72)]), fill=(250, 225, 110, 255), width=5 * k)
        d.line(e([(X + 72, Y - 72), (X - 72, Y + 72)]), fill=(96, 165, 250, 255), width=5 * k)
    c = c.resize(s.size, Image.LANCZOS)
    g = c.copy()
    g.putalpha(g.getchannel('A').point(lambda v: v if v > 150 else 0))
    g = g.filter(ImageFilter.GaussianBlur(7))
    o = s.copy()
    o.alpha_composite(g)
    o.alpha_composite(c)
    return o


def ataque_w():
    s = recortar(BRUTO / 'warrior_attack.png', inteiro=True)
    a = np.asarray(s).copy()
    L = Image.new('L', s.size)
    d = ImageDraw.Draw(L)
    zona = L.copy()
    ImageDraw.Draw(zona).polygon([(600, 455), (780, 430), (1015, 760), (1010, 960), (890, 915), (745, 650), (640, 520), (612, 470)], fill=255)
    d.polygon(
        [
            (585, 440),
            (640, 455),
            (672, 430),
            (690, 470),
            (735, 548),
            (800, 618),
            (925, 775),
            (962, 850),
            (980, 918),
            (935, 898),
            (885, 850),
            (800, 715),
            (700, 555),
            (634, 462),
        ],
        fill=255,
    )
    fora = (np.asarray(zona) > 0) & (np.asarray(L) == 0)
    a[..., 3][fora] = 0
    s = Image.fromarray(a, 'RGBA')
    s = sem_cinza(s, [(150, 0), (520, 0), (480, 170), (370, 240), (150, 280)], 178, 22)
    return s


def ataque_m():
    """O raio não leva contorno: vira luz translúcida, somada depois do corpo."""
    im = Image.open(BRUTO / 'mage_attack.png').convert('RGB')
    a = np.asarray(im).astype(np.float32)
    z = Image.new('L', im.size)
    ImageDraw.Draw(z).polygon(
        [(535, 40), (1088, 40), (1088, 440), (690, 440), (700, 352), (738, 338), (735, 316), (690, 309), (645, 306), (600, 285), (548, 215)], fill=255
    )
    zn = np.asarray(z) > 0
    s = np.asarray(recortar(BRUTO / 'mage_attack.png', inteiro=True)).copy()
    s[..., 3][zn] = 0
    corpo = contorno(Image.fromarray(s, 'RGBA'))
    bg = np.median(a[430:900, 760:1070].reshape(-1, 3), 0)
    lum = a.mean(-1)
    cr = np.minimum(a[..., 0], a[..., 2]) - a[..., 1]
    al = np.clip(np.maximum((cr - 8) / 75, (lum - bg.mean() - 6) / 60), 0, 1) * np.asarray(z.filter(ImageFilter.GaussianBlur(3))) / 255
    al = np.where(a.min(-1) < 90, 0, al)
    c = np.clip((a - bg * (1 - al[..., None])) / np.maximum(al[..., None], 0.12), 0, 255)
    raio = Image.fromarray(np.dstack([c, al * 255]).astype(np.uint8), 'RGBA')
    corpo.alpha_composite(raio, (4, 4))
    corpo = corpo.crop(caixa(corpo))
    return corpo.resize((round(corpo.width * 560 / corpo.height), 560), Image.LANCZOS)


def adaga():
    """A Ladina saiu com uma adaga só: copia a lâmina para a outra mão, por trás do punho."""
    i = Image.open(BRUTO / 'rogue_idle.png').convert('RGBA').crop((375, 195, 690, 505))
    lamina = i.transpose(Image.FLIP_LEFT_RIGHT).rotate(-62, resample=Image.BICUBIC, expand=True)
    m = Image.new('L', lamina.size)
    d = ImageDraw.Draw(m)
    d.polygon(
        [
            (271, 9),
            (248, 60),
            (228, 112),
            (214, 170),
            (198, 235),
            (178, 300),
            (163, 372),
            (186, 376),
            (204, 322),
            (216, 268),
            (227, 215),
            (241, 150),
            (255, 105),
            (266, 60),
        ],
        fill=255,
    )
    lamina.putalpha(ImageChops.multiply(lamina.getchannel('A'), m.filter(ImageFilter.GaussianBlur(0.8))))
    return lamina.resize((int(lamina.width * 0.8), int(lamina.height * 0.8)), Image.LANCZOS)


def parada_w():
    s = recortar(BRUTO / 'warrior_idle.png')
    return sem_cinza(s, [(90, 0), (445, 0), (330, 120), (330, 320), (60, 340)])


def parada_m():
    i = Image.open(BRUTO / 'mage_idle.png').convert('RGB')
    m = Image.new('L', i.size)  # resto de mão dentro da manga
    ImageDraw.Draw(m).polygon([(238, 384), (262, 380), (272, 392), (268, 425), (252, 440), (238, 432)], fill=255)
    i.paste(Image.new('RGB', i.size, (28, 15, 40)), (0, 0), m.filter(ImageFilter.GaussianBlur(2.5)))
    return recortar(i)


def parada_r():
    corpo = recortar(BRUTO / 'rogue_idle.png', inteiro=True)
    s = Image.new('RGBA', corpo.size)
    d = ImageDraw.Draw(s)
    d.line([(699, 440), (711, 497)], fill=(40, 26, 20, 255), width=13)
    d.ellipse([702, 488, 722, 508], fill=(120, 118, 120, 255), outline=(25, 20, 22, 255), width=3)
    s.alpha_composite(adaga(), (699 - int(172 * 0.8), 432 - int(382 * 0.8)))
    s.alpha_composite(corpo)
    s = s.crop(caixa(s))
    s = sem_cinza(s, [(0, 0), (330, 0), (250, 190), (0, 300)], 150, 50)
    return sem_cinza(s, [(0, s.height - 130), (s.width, s.height - 130), (s.width, s.height), (0, s.height)], 150, 60)  # sombra no chão


def salvar(s, nome):
    s.save(ASSETS / nome, quality=90, method=6)
    print(nome, s.size)


if __name__ == '__main__':
    for classe, corte in (('warrior', (0, 0, 1024, 1024)), ('mage', (0, 0, 850, 850)), ('rogue', (0, 0, 1024, 1024))):
        salvar(Image.open(BRUTO / f'retrato_{classe}.png').convert('RGB').crop(corte), f'hero_{classe}_f.webp')
    for classe, parada in (('warrior', parada_w), ('mage', parada_m), ('rogue', parada_r)):
        s = fecha(parada(), 640)
        salvar(s, f'sprites25d/hero_{classe}_f_idle.webp')
        salvar(escudo(s, classe[0]), f'sprites25d/hero_{classe}_f_defend.webp')
    salvar(fecha(ataque_w(), 600), 'sprites25d/hero_warrior_f_attack.webp')
    salvar(ataque_m(), 'sprites25d/hero_mage_f_attack.webp')
