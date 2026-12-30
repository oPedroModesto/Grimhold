"""Junta os 25 quadros na folha usada pelo mapa.
Antes, na mesma pasta, gere q/<galope|passo><0-11>.png e q/parado0.png com:
  python cavalo.py galope 12 0 q/galope0.png 1100 16
Requer: pip install bpy numpy scipy scikit-image pillow"""
from concurrent.futures import ProcessPoolExecutor as X
import warnings; warnings.filterwarnings('ignore')
from pintar import compor,RAIZ
from PIL import Image
Q=[('galope',i,i/12,1,1) for i in range(12)]+[('passo',i,i/12,0,.55) for i in range(12)]+[('parado',0,0,0,0)]
W,H=600,450
def um(q):
    g,i,f,gal,m=q; im=compor(f'q/{g}{i}.png',f,gal,m); return im.convert('RGBa').resize((W,H),Image.LANCZOS).convert('RGBA')
if __name__=='__main__':
    with X(4) as x: L=list(x.map(um,Q))
    S=Image.new('RGBA',(W*5,H*5))
    for k,i in enumerate(L): S.paste(i,(k%5*W,k//5*H))
    S.save(RAIZ/'mundo/arte/cavaleiro.webp',quality=84,method=6)
