"""Acabamento pintado e montagem do atlas do cenário. uso: python acabar.py <pasta dos renders> <saída mundo/arte>"""
import sys,glob,json,numpy as np
from multiprocessing import Pool
from PIL import Image
sys.path.insert(0,sys.path[0]+'/../cavaleiro'); import pintar
ENT,SAI=sys.argv[1:3]
FAIXA={'chao':(2048,350),'chaoneve':(2048,350),'serra0':(1536,403),'serra1':(1536,288)}
def faz(n):
    f=f'{ENT}/{n}.png'
    if n not in FAIXA:
        a=pintar.pintar(f); r=np.array(Image.open(f).convert('RGBA')).astype(np.float32); m=((r[...,0]>250)&(r[...,1]>90)&(r[...,2]<205)&(r[...,0]-r[...,2]>50)&(r[...,3]>250))[...,None]
        q=np.array([255.,178,84]) if 'obsid' not in n and n!='forja' else np.array([255.,128,48]); a[...,:3]=np.where(m,q*(.9+.1*r[...,1:2]/255),a[...,:3]); return n,np.clip(a,0,255).astype(np.uint8)   # janelas e lava acesas
    im=Image.open(f).convert('RGBA'); w,h=im.size; e=Image.new('RGBA',(w+80,h)); [e.paste(im,(x,0)) for x in(40-w,40,40+w)]   # emenda sem costura
    t=f'/tmp/_{n}.png'; e.save(t); a=pintar.pintar(t)[:,40:40+w]; return n,np.array(Image.fromarray(a.astype(np.uint8),'RGBA').resize(FAIXA[n],Image.LANCZOS))
def ruido(h,w,sem,c0=4):
    r=np.random.default_rng(sem); o=np.zeros((h,w)); amp=1
    for k in range(6):
        n=c0*2**k; g=r.random((max(2,n*h//w)+3,n+3)); im=Image.fromarray((g*255).astype(np.uint8)).resize((w,h),Image.BICUBIC); o+=np.array(im)/255*amp; amp*=.55
    return (o-o.min())/(o.max()-o.min())
def ceu():   # quatro nuvens em 640x200 e a lua em 200x200, em cinza, para o mapa colorir
    from scipy.ndimage import gaussian_filter
    T=Image.new('RGBA',(840,800))
    for k in range(4):
        h,w=200,640; y,x=np.mgrid[0:h,0:w]; f=1-((x-w/2)/(w*.49))**2-(np.where(y>h*.62,(y-h*.62)/(h*.30),(y-h*.62)/(h*.60)))**2
        d=np.clip(ruido(h,w,k+3,5)*1.15-.78+f*.62,0,1); a=np.clip(d*3.4,0,1)*np.clip(f*2.2,0,1); g=gaussian_filter(d,5); L=np.clip(.62+(np.roll(g,-9,0)-np.roll(g,9,0))*-1.5+(.5-y/h)*.35,.25,1)
        T.paste(Image.fromarray(np.dstack([L*255]*3+[gaussian_filter(a,1.2)*235]).astype(np.uint8),'RGBA'),(0,k*200))
    h=200; y,x=np.mgrid[0:h,0:h]; r=np.hypot(x-99.5,y-99.5)/94; n=gaussian_filter(ruido(h,h,21,4),1.5); L=np.clip(1.02-np.clip((n-.5)*1.6,0,.34)-.22*r**4,0,1); T.paste(Image.fromarray(np.dstack([L*255]*3+[np.clip((1-r)*94,0,1)*255]).astype(np.uint8),'RGBA'),(640,0)); return T
def caixas(P,W):   # prateleiras, do mais alto para o mais baixo
    x=y=al=0; R={}
    for n,a in sorted(P.items(),key=lambda t:-t[1].shape[0]):
        h,w=a.shape[:2]
        if x+w>W: x=0; y+=al+3; al=0
        R[n]=(x,y,w,h); x+=w+3; al=max(al,h)
    return R,y+al
if __name__=='__main__':
    N=[f.split('/')[-1][:-4] for f in glob.glob(ENT+'/*.png')]
    with Pool(4) as p: A=dict(p.map(faz,N,1))
    M={}
    for n in FAIXA: Image.fromarray(A.pop(n),'RGBA').save(f'{SAI}/{n}.webp',quality=80,method=6)
    ceu().save(f'{SAI}/ceu.webp',quality=80,method=6); P={}
    for n,a in A.items():
        ys,xs=np.where(a[...,3]>6); b=(xs.min(),ys.min(),xs.max()+1,ys.max()+1); P[n]=a[b[1]:b[3],b[0]:b[2]]; h,w=a.shape[:2]
        M[n]=[0,0,0,0,round(w/2-b[0],1),round(h-.06*h-b[1],1)]                                             # âncora: centro da base
    for nome,teste in(('fundo',lambda n:n[-1].isdigit()),('marcos',lambda n:not n[-1].isdigit())):
        Q={n:a for n,a in P.items() if teste(n)}; R,H=caixas(Q,1680); T=Image.new('RGBA',(1680,H))
        for n,(x,y,w,h) in R.items(): T.paste(Image.fromarray(Q[n],'RGBA'),(x,y)); M[n][:4]=[x,y,w,h]
        T.save(f'{SAI}/{nome}.webp',quality=82,method=6); print(nome,T.size)
    open(f'{SAI}/../pecas.js','w').write('/* Gerado por ferramentas/mundo/acabar.py: posição de cada peça nos atlas [x, y, largura, altura, âncora x, âncora y]. */\nwindow.PECAS = '+json.dumps(dict(sorted(M.items()))).replace('], ','],\n  ').replace('{','{\n  ').replace('}','\n};')+'\n')
