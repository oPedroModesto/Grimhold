"""Gera as texturas de relevo usadas nos materiais: arabescos gravados, riscos de uso e trama de tecido."""
import math, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
N=1024
def grava(a,arq): a=(a-a.min())/(a.max()-a.min()); Image.fromarray((a*255).astype(np.uint8)).save(arq)
def ladrilho(desenha,sup=2):                    # desenha nas 9 posições para emendar nas bordas
    im=Image.new('L',(N*sup,N*sup),0); d=ImageDraw.Draw(im)
    for ox in(-N,0,N):
        for oy in(-N,0,N): desenha(lambda pts,w,v=255: d.line([((x+ox)*sup,(y+oy)*sup) for x,y in pts],fill=v,width=int(w*sup),joint='curve'),lambda x,y,r,v=255: d.ellipse([(x+ox-r)*sup,(y+oy-r)*sup,(x+ox+r)*sup,(y+oy+r)*sup],fill=v))
    return np.array(im.resize((N,N),Image.LANCZOS)).astype(float)/255
def arabesco(linha,ponto):
    P=N/4
    for i in range(4):
        for j in range(4):
            cx,cy=(i+.5)*P,(j+.5)*P
            for sx in(-1,1):
                for sy in(-1,1):                 # volutas espelhadas
                    f=[]; 
                    for k in range(70): t=k/69; a=t*3.6*math.pi; r=P*.21*(1-t)**.8; f.append((cx+sx*(P*.24-r*math.cos(a)),cy+sy*(P*.22-r*math.sin(a))))
                    linha(f,9); ponto(*f[-1],9); linha([(cx,cy+sy*P*.5),(cx+sx*P*.10,cy+sy*P*.38),(cx+sx*P*.03,cy+sy*P*.2)],8)
            linha([(cx-P*.09,cy),(cx,cy-P*.16),(cx+P*.09,cy),(cx,cy+P*.16),(cx-P*.09,cy)],7); ponto(cx,cy,11); ponto(cx+P/2,cy,8); ponto(cx,cy+P/2,8)
def gerar(p):
    p=Path(p); p.mkdir(parents=True,exist_ok=True)
    if (p/'trama.png').exists(): return p
    a=ladrilho(arabesco); grava(gaussian_filter(a,3.2,mode='wrap')+.35*gaussian_filter(a,1.2,mode='wrap'),p/'arabesco.png')
    rng=np.random.default_rng(4)
    def riscos(linha,ponto,s=[]):
        if not s:
            for _ in range(520): x,y=rng.random(2)*N; an=rng.normal(.6,.9); c=rng.exponential(75)+12; s.append((x,y,x+c*math.cos(an),y+c*math.sin(an),rng.integers(40,255)))
        for x,y,u,v,k in s: linha([(x,y),((x+u)/2+3,(y+v)/2-3),(u,v)],1.0,int(k))
    grava(ladrilho(riscos),p/'riscos.png')
    y,x=np.mgrid[0:N,0:N]; f=2*math.pi*96/N; u,v=np.sin(x*f),np.sin(y*f); par=((x*96//N*1+y*96//N)%2)*2-1; grava(np.where(par>0,.6+.4*np.abs(u),.35+.4*np.abs(v))+rng.normal(0,.06,(N,N)),p/'trama.png')
    return p
