"""Dá aos itens renderizados o acabamento final: nitidez, brilho das runas e gemas, e o fundo enfumaçado das artes atuais.
uso: python pintar.py <pasta_dos_png> [pasta_saida]"""
import sys, zlib, numpy as np
from pathlib import Path
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
from temas import TEMAS, MODELOS
LADO=512
def nuvem(rng,n,oit=5):
    a=np.zeros((n,n))
    for o in range(oit): k=2**(o+1)+1; a+=zoom(rng.random((k,k)),n/k,order=3)[:n,:n]/1.8**o
    return (a-a.min())/(a.max()-a.min())
def pintar(arq,saida):
    nome=arq.stem; t=TEMAS[MODELOS[nome]]; rng=np.random.default_rng(zlib.crc32(nome.encode())); im=np.array(Image.open(arq).convert('RGBA')).astype(np.float32)/255; n=im.shape[0]; k=n/512
    al=im[...,3]; c=im[...,:3]*al[...,None]; g=np.array([int(t['gema'][i:i+2],16)/255 for i in(1,3,5)])
    luz=np.clip((c.max(-1)-c.min(-1)-.38)*3,0,1)*np.clip((c.max(-1)-.55)*4,0,1)*(1 if t.get('runas') else 0)     # só gemas e runas brilham
    L=c.mean(-1); c=np.clip(c*1.10+(L-gaussian_filter(L,1.1*k))[...,None]*.7+(L-gaussian_filter(L,9*k))[...,None]*.22,0,1); L=c.mean(-1,keepdims=True); c=np.clip(L+(c-L)*1.02,0,1)   # nitidez de foto
    dentro=gaussian_filter(al,2*k); c=c*(1-(np.clip((1-dentro)*2,0,1)*.35)[...,None])
    yy,xx=np.mgrid[0:n,0:n]/n-.5; d=np.hypot(xx,yy*1.05); fum=nuvem(rng,n); base=np.array([.135,.135,.145])*(.80+.45*fum[...,None])*np.clip(1.12-d*1.45,.22,1)[...,None]; base=base*.86+.14*base*g*2.2
    halo=gaussian_filter(al,26*k)*.055*(1.3 if t.get('runas') else .4); base=base+halo[...,None]*(g*.75+.25)*(.55+.9*fum[...,None])
    sombra=gaussian_filter(np.roll(al,int(14*k),0),12*k)*.55; base=base*(1-sombra[...,None]); out=c+base*(1-al[...,None])
    brilho=(gaussian_filter(luz,5*k)*.40+gaussian_filter(luz,16*k)*.6)[...,None]*g; out=out+brilho*(1-out)
    if t.get('runas'):                            # fagulhas
        ps=np.argwhere(gaussian_filter(luz,20*k)>.012)
        for _ in range(26 if len(ps) else 0):
            y,x=ps[rng.integers(len(ps))]+rng.normal(0,26*k,2); r=rng.uniform(.5,1.35)*k; f=np.exp(-(((yy+.5)*n-y)**2+((xx+.5)*n-x)**2)/(2*r*r)); out=out+f[...,None]*(g*.8+.2)*rng.uniform(.3,.9)
    Image.fromarray((np.clip(out,0,1)*255).astype(np.uint8)).resize((LADO,LADO),Image.LANCZOS).save(saida/f'{nome}.webp',quality=82,method=6)
if __name__=='__main__':
    ent=Path(sys.argv[1]); sai=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parents[2]/'assets/items'; sai.mkdir(parents=True,exist_ok=True)
    for f in sorted(ent.glob('*.png')): pintar(f,sai)
