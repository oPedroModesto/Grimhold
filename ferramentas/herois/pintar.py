"""Pinta a versão menina de cada classe a partir da arte original (que é a versão menino).

O corpo fica mais esguio e o cabelo é pintado fio a fio, por trás ou por cima da figura.
Uso:  pip install pillow numpy && python ferramentas/herois/pintar.py [guerreira|maga|ladina]
Saída: assets/hero_<classe>_f.webp e assets/sprites25d/hero_<classe>_f_<pose>.webp
"""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

RAIZ = pathlib.Path(__file__).resolve().parents[2] / 'assets'
SS = 4  # o cabelo é pintado 4x maior e reduzido no fim

# contorno, sombra, base, luz, brilho
LOIRO = [(26, 18, 13), (74, 52, 32), (134, 100, 62), (190, 154, 102), (240, 218, 168)]
PRATA = [(24, 22, 32), (70, 66, 86), (124, 120, 144), (180, 176, 198), (238, 234, 246)]
COBRE = [(24, 11, 9), (66, 28, 18), (116, 54, 32), (166, 90, 54), (222, 156, 108)]


def curva(pontos, n=70):
    """Catmull-Rom que passa por todos os pontos."""
    p = np.array(pontos, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, len(p) - 3 - 1e-6, n)
    i = t.astype(int)
    f = (t - i)[:, None]
    a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


def cor(paleta, v):
    v = float(np.clip(v, 0, 1)) * (len(paleta) - 1)
    i = min(int(v), len(paleta) - 2)
    return tuple(int(a + (b - a) * (v - i)) for a, b in zip(paleta[i], paleta[i + 1]))


def normais(c):
    d = np.gradient(c, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    return np.stack([-d[:, 1], d[:, 0]], 1)


def fio(dr, pts, larg, tinta):
    for k in range(len(pts) - 1):
        w = larg[k]
        if w < .5:
            continue
        dr.line([tuple(pts[k]), tuple(pts[k + 1])], fill=tinta, width=max(1, round(w)))
        if w > 3:
            x, y = pts[k + 1]
            dr.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=tinta)


def mecha(tam, pontos, larg, paleta, sem=0, fios=90, luz=0., pontas=.3, contorno=1.3, esp=1.0, soltos=True, raiz=.34):
    """Uma mecha feita de cachos menores, cada um com sua luz e seu comprimento, mais alguns fios soltos.
    larg: larguras (raio) ao longo da curva; luz clareia ou escurece tudo; raiz: sombra de onde o cabelo sai."""
    r = np.random.default_rng(sem)
    im = Image.new('RGBA', (tam[0] * SS, tam[1] * SS))
    dr = ImageDraw.Draw(im)
    c = curva(pontos) * SS
    n = len(c)
    t = np.linspace(0, 1, n)
    w = np.interp(t, np.linspace(0, 1, len(larg)), larg) * SS
    nor = normais(c)
    grupos = max(3, round(fios / 13)) if soltos else 3
    ordem = r.permutation(grupos)
    if soltos:                                             # fios soltos por trás, nas bordas
        for _ in range(max(4, fios // 14)):
            u = r.choice([-1, 1]) * r.uniform(.8, 1.35)
            pts = c + nor * ((u * (1 + .5 * t) + .22 * np.sin(t * r.uniform(4, 9) + r.uniform(0, 6)) * t) * w)[:, None]
            fio(dr, pts, .9 * SS * esp * np.clip((1 - t) / .4, 0, 1), cor(paleta, .3 + r.normal(0, .08)) + (255,))
    for k in ordem:
        uc = (k + .5) / grupos * 2 - 1 + r.normal(0, .06)
        lg = 1.5 / grupos
        f1, f2, amp = r.uniform(3.5, 7), r.uniform(0, 6), r.uniform(.06, .16)
        fim = 1 - (pontas * (.25 + .75 * abs(uc)) * r.uniform(.4, 1.1) if soltos else 0)
        eixo = uc * (1 + .15 * t) + amp * np.sin(t * f1 + f2) * np.clip(t * 2, 0, 1)
        fecha = np.clip((fim - t) / .4, 0, 1) ** .6        # o cacho afina até a ponta
        tom = r.normal(0, .06) - .20 * abs(uc) ** 1.6 - .08 * uc
        feixe = []
        for _ in range(max(9, fios // grupos)):
            u = r.uniform(-1, 1)
            pts = c + nor * ((eixo + u * lg * (.15 + .85 * fecha)) * w)[:, None]
            g = r.uniform(.9, 1.9) * SS * esp * np.clip((fim - r.random() * .06 - t) / .25, 0, 1) ** .7
            feixe.append((u, pts, g))
        for u, pts, g in feixe:                            # contorno escuro, como no resto da arte
            fio(dr, pts, g + (g > .3) * contorno * SS, paleta[0] + (255,))
        faixa = .5 + .5 * np.sin(t * r.uniform(6, 10) + f2)
        for u, pts, g in feixe:
            v = .58 + tom + luz - .24 * abs(u + .25) ** 1.4 + r.normal(0, .07)
            v = v + .20 * (faixa - .4) - raiz * np.exp(-t / .13) - .12 * t ** 3
            for q in range(0, n - 1, 5):                   # a cor muda ao longo do fio
                fio(dr, pts[q:q + 6], g[q:q + 6], cor(paleta, v[q]) + (255,))
        for u, pts, g in feixe[::4]:                       # brilho fino onde o cacho vira
            if abs(u + .2) < .5:
                m = np.clip(faixa * 1.7 - .9, 0, 1) * np.clip((t - .1) / .15, 0, 1)
                fio(dr, pts, g * .45 * m, cor(paleta, .92 + tom + luz) + (255,))
    return im.resize(tam, Image.LANCZOS)


def tranca(tam, pontos, larg, paleta, sem=0, gomos=11, luz=0., fios=34, contorno=1.3):
    """Trança: gomos alternados e uma ponta solta amarrada com couro."""
    r = np.random.default_rng(sem)
    c = curva(pontos, 200)
    nor = normais(c)
    w = np.interp(np.linspace(0, 1, 200), np.linspace(0, 1, len(larg)), larg)
    im = Image.new('RGBA', tam)
    passo = 200 / (gomos + 1.5)
    ponta = [tuple(c[int(k)]) for k in np.linspace(gomos * passo, 199, 4)]
    im.alpha_composite(mecha(tam, ponta, [w[-1] * .7, w[-1] * 1.25, w[-1] * .5], paleta, sem + 99, fios + 6, luz, .5, contorno))
    for g in range(gomos - 1, -1, -1):
        lado = 1 if g % 2 else -1
        a, b = int(g * passo), min(199, int((g + 1.75) * passo))
        m = (a + b) // 2
        q = w[m]
        gomo = [c[a] + nor[a] * lado * q * .75, c[m] + nor[m] * lado * q * .55, c[b] - nor[b] * lado * q * .35]
        im.alpha_composite(mecha(tam, gomo, [q * .35, q * .62, q * .22], paleta, sem + g, fios, luz + .04 + r.normal(0, .03), .12, contorno, soltos=False, raiz=.26))
    k = int(gomos * passo)
    dr = ImageDraw.Draw(im)
    q = w[k] * .75
    p1, p2 = c[k] - nor[k] * q, c[k] + nor[k] * q
    dr.line([tuple(p1), tuple(p2)], fill=(30, 18, 12, 255), width=max(3, int(q * .9)))
    dr.line([tuple(p1), tuple(p2)], fill=(110, 70, 40, 255), width=max(1, int(q * .4)))
    return im


def recorte(tam, poligono, macio=1.2):
    m = Image.new('L', (tam[0] * 2, tam[1] * 2))
    ImageDraw.Draw(m).polygon([(x * 2, y * 2) for x, y in poligono], fill=255)
    return m.resize(tam, Image.LANCZOS).filter(ImageFilter.GaussianBlur(macio))


def esconder(camada, *poligonos, macio=1.2):
    """Apaga o cabelo dentro dos polígonos: é o que fica atrás do elmo, do capuz ou da arma."""
    a = camada.getchannel('A')
    for p in poligonos:
        a = ImageChops.multiply(a, ImageChops.invert(recorte(camada.size, p, macio)))
    camada.putalpha(a)
    return camada


def sombra(img, camada, dx=3, dy=5, raio=5, forca=.55):
    """Sombra do cabelo sobre a figura, sem sair da silhueta."""
    s = ImageChops.offset(camada.getchannel('A'), dx, dy).filter(ImageFilter.GaussianBlur(raio)).point(lambda v: int(v * forca))
    s = ImageChops.multiply(s, img.getchannel('A'))
    preto = Image.new('RGBA', img.size, (4, 3, 6, 255))
    preto.putalpha(s)
    img.alpha_composite(preto)


def apertar(img, pontos):
    """Estreita (s<1) ou alarga (s>1) o corpo em volta de (cx, cy), só dentro do raio."""
    a = np.asarray(img.convert('RGBA')).astype(np.float32)
    al = a[..., 3:] / 255
    a = np.concatenate([a[..., :3] * al, a[..., 3:]], 2)
    h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    sx = x.copy()
    for cx, cy, rx, ry, s in pontos:
        g = np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2))
        sx += (x - cx) * (1 / s - 1) * g
    sx = np.clip(sx, 0, w - 1.001)
    i = sx.astype(int)
    f = (sx - i)[..., None]
    yi = y.astype(int)
    o = a[yi, i] * (1 - f) + a[yi, i + 1] * f
    o[..., :3] /= np.maximum(o[..., 3:] / 255, 1e-3)
    return Image.fromarray(np.clip(o, 0, 255).astype(np.uint8), 'RGBA')


def montar(base, atras=(), frente=()):
    """Junta as camadas: cabelo de trás, figura, cabelo da frente com sombra."""
    out = Image.new('RGBA', base.size)
    for c in atras:
        out.alpha_composite(c)
    corpo = base.copy()
    for c in frente:
        sombra(corpo, c)
        corpo.alpha_composite(c)
    out.alpha_composite(corpo)
    return out


def abrir(nome):
    return Image.open(RAIZ / nome).convert('RGBA')


def salvar(img, nome, escala_x=1.):
    if escala_x != 1:
        img = img.resize((round(img.width * escala_x), img.height), Image.LANCZOS)
    img.save(RAIZ / nome, quality=90, method=6)
    print(nome, img.size)


def defesa(pronta, classe):
    """A pose de defesa original é a parada menor, com o escudo mágico por cima. Traz só o escudo."""
    parada, orig = abrir(f'sprites25d/hero_{classe}_idle.png'), abrir(f'sprites25d/hero_{classe}_defend.png')
    esc = orig.height / parada.height
    tam = (round(parada.width * esc), orig.height)
    def cabe(i):
        q = Image.new('RGBA', orig.size)
        q.paste(i.resize(tam, Image.LANCZOS), (0, 0))
        return q
    a, b = cabe(parada), orig
    d = np.abs(np.asarray(a).astype(int) - np.asarray(b).astype(int)).max(2)
    m = Image.fromarray(((d > 26) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
    m = m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1))
    return Image.composite(b, cabe(pronta), m)


def guerreira():
    img = apertar(abrir('sprites25d/hero_warrior_idle.png'), [(312, 262, 75, 45, .88)])
    t = img.size
    atras = [mecha(t, [(335, 80), (285, 84), (225, 100), (160, 142), (84, 150)], [14, 28, 34, 27, 9], LOIRO, 1, 170),
             mecha(t, [(325, 95), (270, 104), (215, 138), (165, 190), (110, 205)], [12, 20, 22, 16, 6], LOIRO, 2, 90, -.12)]
    elmo = [(300, 60), (300, 108), (330, 140), (360, 150), (372, 60)]
    frente = [esconder(tranca(t, [(302, 104), (290, 140), (296, 185), (288, 232), (292, 268)], [11, 13, 12, 10, 8], LOIRO, 5, 9), elmo)]
    parada = montar(img, atras, frente)
    salvar(parada, 'sprites25d/hero_warrior_f_idle.webp', .9)
    salvar(defesa(parada, 'warrior'), 'sprites25d/hero_warrior_f_defend.webp', .9)

    img = apertar(abrir('sprites25d/hero_warrior_attack.png'), [(290, 235, 70, 40, .9)])
    t = img.size
    atras = [mecha(t, [(370, 70), (325, 50), (265, 34), (200, 50), (120, 32)], [14, 26, 32, 26, 8], LOIRO, 1, 170),
             mecha(t, [(360, 90), (300, 72), (235, 76), (180, 100), (118, 92)], [12, 20, 22, 16, 6], LOIRO, 2, 90, -.12)]
    salvar(montar(img, atras), 'sprites25d/hero_warrior_f_attack.webp', .9)

    img = abrir('hero_warrior.jpg')
    t = img.size
    elmo = [(408, 130), (398, 200), (388, 292), (412, 312), (436, 345), (540, 414), (598, 372), (622, 200), (560, 70), (470, 80)]
    ombro = [(655, 470), (662, 350), (700, 372), (745, 430), (745, 600), (690, 560)]
    frente = [mecha(t, [(420, 250), (372, 300), (300, 372), (232, 470), (170, 600), (120, 690)], [30, 52, 62, 56, 40, 12], LOIRO, 3, 420, -.12, esp=1.0, contorno=.7),
              mecha(t, [(585, 330), (622, 380), (640, 450), (628, 530)], [18, 26, 24, 8], LOIRO, 4, 170, -.12, esp=1.0, contorno=.7),
              tranca(t, [(432, 300), (412, 380), (424, 480), (408, 590), (420, 700), (412, 770)], [34, 38, 37, 34, 29, 24], LOIRO, 5, 10, -.05, fios=80, contorno=.8)]
    for c in frente:
        esconder(c, elmo)
    esconder(frente[1], ombro)
    salvar(montar(img, (), frente).convert('RGB'), 'hero_warrior_f.webp')


def maga():
    img = apertar(abrir('sprites25d/hero_mage_idle.png'), [(255, 255, 60, 45, .86)])
    t = img.size
    cajado = [(215, 300), (208, 286), (368, 158), (378, 170)]
    mao = [(364, 150), (385, 135), (410, 150), (400, 185), (370, 188)]
    frente = [mecha(t, [(262, 78), (250, 112), (240, 160), (244, 215), (228, 268)], [7, 15, 19, 16, 5], PRATA, 1, 110),
              mecha(t, [(318, 84), (324, 120), (318, 165), (328, 215), (318, 262)], [6, 13, 16, 13, 4], PRATA, 2, 90, -.06)]
    for c in frente:
        esconder(c, cajado, mao)
    parada = montar(img, (), frente)
    salvar(parada, 'sprites25d/hero_mage_f_idle.webp', .91)
    salvar(defesa(parada, 'mage'), 'sprites25d/hero_mage_f_defend.webp', .91)

    img = apertar(abrir('sprites25d/hero_mage_attack.png'), [(228, 205, 50, 32, .88)])
    t = img.size
    cajado = [(0, 235), (0, 215), (190, 138), (330, 72), (350, 60), (350, 82), (205, 152)]
    mao = [(196, 128), (225, 118), (246, 132), (240, 152), (205, 152)]
    atras = [mecha(t, [(255, 55), (215, 62), (170, 48), (120, 66), (70, 56)], [10, 18, 20, 15, 5], PRATA, 3, 110, -.05)]
    frente = [mecha(t, [(247, 72), (230, 98), (205, 118), (172, 122), (140, 140)], [6, 13, 15, 12, 4], PRATA, 1, 90),
              mecha(t, [(303, 82), (300, 112), (284, 145), (268, 172), (240, 192)], [5, 11, 13, 10, 3], PRATA, 2, 80, -.06)]
    for c in frente:
        esconder(c, cajado, mao)
    salvar(montar(img, atras, frente), 'sprites25d/hero_mage_f_attack.webp', .91)

    img = rosto_maga(abrir('hero_mage.jpg'))
    t = img.size
    capuz = [(566, 222), (500, 278), (470, 318), (452, 380), (440, 440), (424, 486), (300, 500), (300, 180), (560, 150)]
    direita = [(634, 215), (650, 300), (664, 400), (668, 486), (760, 486), (760, 200)]
    frente = [mecha(t, [(556, 225), (494, 310), (468, 400), (446, 500), (404, 610), (372, 740), (330, 880)], [12, 22, 27, 38, 54, 52, 16], PRATA, 1, 420, -.02, esp=1.0, contorno=.7),
              mecha(t, [(624, 222), (640, 310), (650, 400), (648, 500), (672, 620), (660, 740), (676, 830)], [8, 13, 17, 26, 36, 32, 9], PRATA, 2, 280, -.10, esp=1.0, contorno=.7)]
    for c in frente:
        esconder(c, capuz, direita, macio=2)
    salvar(montar(img, (), frente).convert('RGB'), 'hero_mage_f.webp')


def rosto_maga(img):
    """Pele lisa, olhos maiores com cílios e um véu do nariz para baixo, como na figura de corpo inteiro."""
    t, original = img.size, img.copy()
    pele = recorte(t, [(478, 300), (520, 240), (640, 235), (645, 380), (600, 480), (470, 470), (440, 420)], 8)
    liso = img.filter(ImageFilter.MedianFilter(9)).filter(ImageFilter.GaussianBlur(7))
    img = Image.composite(liso, img, pele)
    # sobrancelhas e olhos
    c = Image.new('RGBA', (t[0] * SS, t[1] * SS))
    dr = ImageDraw.Draw(c)
    e = lambda *p: [(x * SS, y * SS) for x, y in p]
    def traco(pts, larg, tinta):
        q = curva(pts, 60) * SS
        fio(dr, q, np.interp(np.linspace(0, 1, 60), np.linspace(0, 1, len(larg)), larg) * SS, tinta)
    traco([(496, 293), (518, 280), (548, 288), (566, 302)], [1, 5, 6, 3], (38, 28, 40, 255))
    traco([(594, 303), (612, 290), (630, 287), (640, 292)], [3, 5, 4, 1], (38, 28, 40, 255))
    for (x0, y0, x1, y1), (ix, iy) in (((503, 317, 552, 321), (529, 316)), ((595, 321, 632, 318), (612, 317))):
        m = (x0 + x1) / 2
        olho = np.vstack([curva([(x0, y0), (m, y0 - 8), (x1, y1 + 1)], 30), curva([(x1, y1 + 2), (m, y0 + 8), (x0, y0)], 30)])
        dr.polygon(e(*olho), fill=(128, 108, 128, 255))
        r = 9
        for k, tinta in ((r, (52, 20, 92)), (r - 2, (138, 72, 220)), (r - 5, (206, 150, 255))):
            dr.ellipse(e((ix - k, iy - k), (ix + k, iy + k)), fill=tinta + (255,))
        dr.ellipse(e((ix - 3, iy - 3), (ix + 3, iy + 3)), fill=(20, 8, 34, 255))
        dr.ellipse(e((ix + 2, iy - 5), (ix + 5, iy - 2)), fill=(255, 250, 255, 255))
        traco([(x0 - 9, y0 - 7), (x0 + 4, y0 - 7), (m, y0 - 9), (x1, y1)], [1, 5, 8, 4], (18, 10, 22, 255))
        traco([(x0, y0 + 1), (m, y0 + 9), (x1, y1 + 1)], [2, 2, 1], (60, 34, 54, 255))
    img.alpha_composite(c.resize(t, Image.LANCZOS).filter(ImageFilter.GaussianBlur(.7)))
    # véu
    borda = [(452, 352), (500, 362), (550, 352), (588, 338), (618, 350), (648, 356)]
    poli = [tuple(p) for p in curva(borda, 60)] + [(652, 420), (636, 490), (618, 540), (596, 556), (574, 606), (548, 560), (500, 540), (450, 490), (440, 420)]
    m = recorte(t, poli, 1)
    yy, xx = np.mgrid[0:t[1], 0:t[0]].astype(float)
    v = np.asarray(original.convert('L').filter(ImageFilter.GaussianBlur(9))).astype(float) / 255 * .95 + .07  # volume do rosto
    for a, b, k in ((.10, 24, 0), (.07, 13, 2), (.04, 7, 4)):                                # dobras caindo do nariz
        v += a * np.sin((yy - ((xx - 585) / 60) ** 2 * 22 + .25 * (xx - 585)) / b + k) * np.clip((yy - 385) / 90, 0, 1)
    v += np.random.default_rng(3).normal(0, .02, v.shape)
    v = np.clip(v, .02, .8)[..., None]
    rgb = np.array([13, 11, 18]) * (1 - v) + np.array([150, 112, 172]) * v
    pano = Image.fromarray(np.dstack([rgb, np.full(v.shape[:2], 255)]).astype(np.uint8), 'RGBA')
    pano.putalpha(m)
    img.alpha_composite(pano)
    c = Image.new('RGBA', (t[0] * SS, t[1] * SS))
    dr = ImageDraw.Draw(c)
    traco([(x, y + 1) for x, y in borda], [8] * 6, (40, 28, 22, 255))
    traco(borda, [4] * 6, (176, 138, 72, 255))
    capuz = [(440, 520), (400, 520), (440, 420), (452, 330), (462, 345), (450, 430)]
    img.alpha_composite(esconder(c.resize(t, Image.LANCZOS), capuz))
    return img


def ladina():
    img = apertar(abrir('sprites25d/hero_rogue_idle.png'), [(228, 262, 60, 40, .86)])
    t = img.size
    lam1 = [(143, 64), (160, 90), (205, 135), (285, 205), (320, 225), (290, 245), (225, 200), (170, 145)]
    lam2 = [(376, 82), (360, 140), (300, 195), (235, 250), (205, 265), (190, 235), (230, 222), (290, 170), (345, 125)]
    atras = [mecha(t, [(262, 60), (205, 72), (150, 92), (92, 82), (40, 104)], [12, 24, 27, 20, 6], COBRE, 1, 150),
             mecha(t, [(250, 85), (190, 100), (135, 128), (85, 128), (36, 160)], [10, 17, 18, 13, 4], COBRE, 2, 80, -.12)]
    frente = [tranca(t, [(250, 82), (234, 118), (216, 160), (214, 205), (206, 250)], [9, 12, 12, 10, 8], COBRE, 5, 9, .05),
              mecha(t, [(312, 88), (320, 125), (312, 165), (322, 205), (312, 240)], [6, 12, 14, 11, 4], COBRE, 3, 80, .02)]
    for c in frente:
        esconder(c, lam1, lam2)
    parada = montar(img, atras, frente)
    salvar(parada, 'sprites25d/hero_rogue_f_idle.webp', .88)
    salvar(defesa(parada, 'rogue'), 'sprites25d/hero_rogue_f_defend.webp', .88)

    img = abrir('hero_rogue.jpg')
    t = img.size
    arma = [(860, 200), (820, 340), (720, 480), (610, 580), (560, 540), (640, 470), (780, 310)]
    mao = [(465, 560), (500, 530), (560, 560), (610, 560), (690, 600), (690, 690), (520, 690)]
    frente = [tranca(t, [(446, 235), (426, 330), (402, 430), (388, 540), (404, 650), (392, 740)], [18, 30, 35, 35, 31, 26], COBRE, 5, 10, -.02, fios=80, contorno=.8),
              mecha(t, [(590, 215), (618, 310), (640, 400), (632, 490), (650, 570), (630, 640)], [9, 22, 32, 34, 26, 8], COBRE, 3, 280, -.06, esp=1.0, contorno=.7),
              mecha(t, [(512, 192), (474, 214), (448, 256), (440, 310)], [5, 10, 9, 3], COBRE, 6, 90, -.08, esp=.9, contorno=.6)]
    for c in frente:
        esconder(c, arma, mao)
    salvar(montar(img, (), frente).convert('RGB'), 'hero_rogue_f.webp')


if __name__ == '__main__':
    todas = {'guerreira': guerreira, 'maga': maga, 'ladina': ladina}
    for nome in sys.argv[1:] or todas:
        todas[nome]()
