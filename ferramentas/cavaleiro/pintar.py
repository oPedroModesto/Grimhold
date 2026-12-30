"""Dá ao cavalo renderizado o acabamento das artes da arena e monta o Guerreiro em cima."""
import sys,json,math,numpy as np
from pathlib import Path
RAIZ=Path(__file__).resolve().parents[2]
from PIL import Image,ImageDraw,ImageFilter
from scipy.ndimage import uniform_filter,gaussian_filter,map_coordinates,sobel
H=Image.open(RAIZ/'assets/sprites25d/hero_warrior_idle.png').convert('RGBA')
def recorte(pol,suave=.6):
    m=Image.new('L',(H.width*3,H.height*3)); ImageDraw.Draw(m).polygon([(x*3,y*3) for x,y in pol],fill=255); m=m.resize(H.size,Image.LANCZOS).filter(ImageFilter.GaussianBlur(suave)); a=np.array(H).astype(np.float32); a[...,3]*=np.array(m)/255; return a
COXA=[(228,303),(262,312),(293,318),(287,336),(281,352),(268,362),(262,380),(256,392),(258,404),(252,418),(204,428),(206,398),(196,384),(208,350),(210,328)]
PERNA=[(396,418),(420,418),(438,392),(452,412),(458,440),(448,470),(446,492),(438,498),(434,535),(446,555),(470,572),(490,606),(376,602),(376,550),(382,532),(372,500),(372,455),(378,440)]
ATRAS=[(228,302),(296,318),(290,400),(292,418),(276,445),(268,462),(252,492),(238,520),(206,560),(206,640),(130,640),(130,560),(166,480),(174,462),(190,420),(196,384),(208,350),(210,328)]
FRENTE=[(366,346),(384,344),(392,322),(402,332),(432,376),(500,420),(500,640),(365,640),(358,420),(358,362)]
def corpo_rider():
    a=np.array(H).astype(np.float32); 
    def masc(p):
        m=Image.new('L',H.size); ImageDraw.Draw(m).polygon(p,fill=255); return np.array(m.filter(ImageFilter.GaussianBlur(.6)))/255.
    mt=masc(ATRAS); a[...,3]*=1-masc(FRENTE)
    capa=np.roll(np.array(H).astype(np.float32),(18,96),(0,1)); yy,xx=np.mgrid[0:H.height,0:H.width]; capa[...,:3]*=np.array([.50,.46,.46]); capa[...,3]*=(yy<470+10*np.sin(xx*.21)+14*np.sin(xx*.09))   # capa refeita onde estava a perna
    m=mt[...,None]; al=a[...,3]*(1-mt)+capa[...,3]*mt; a[...,:3]=a[...,:3]*(1-m)+capa[...,:3]*m; a[...,3]=al; return a
CR,CX,PE=corpo_rider(),recorte(COXA),recorte(PERNA)
def pre(a): a=a.copy(); a[...,:3]*=a[...,3:]/255; return a
def por(dst,src,M):   # M: saída->origem (2x3), alfa pré-multiplicado
    h,w=dst.shape[:2]; yy,xx=np.mgrid[0:h,0:w]; sx=M[0][0]*xx+M[0][1]*yy+M[0][2]; sy=M[1][0]*xx+M[1][1]*yy+M[1][2]
    s=pre(src); esc=math.hypot(M[0][0],M[1][0]); s=gaussian_filter(s,(max(0,(esc-1)*.45),)*2+(0,)) if esc>1.05 else s
    o=np.stack([map_coordinates(s[...,k],[sy,sx],order=1,cval=0) for k in range(4)],-1); dst[:]=o+dst*(1-o[...,3:]/255)
def afim(pivo,dest,esc,ang):   # leva 'pivo' da arte para 'dest', girando 'ang'
    c,s=math.cos(-ang)/esc,math.sin(-ang)/esc; return [[c,-s,pivo[0]-c*dest[0]+s*dest[1]],[s,c,pivo[1]-s*dest[0]-c*dest[1]]]
def pincel(I,al):   # alisa sem perder as bordas, como tinta
    from skimage.restoration import denoise_bilateral
    return denoise_bilateral(np.clip(I,0,1),sigma_color=.055,sigma_spatial=2.6,win_size=9,channel_axis=-1).astype(np.float32)
def pintar(arq):
    a=np.array(Image.open(arq).convert('RGBA')).astype(np.float32)/255; al=a[...,3]; c=a[...,:3]*al[...,None]
    c=pincel(c,al); L=c.mean(-1); det=L-gaussian_filter(L,4.5); c=c+det[...,None]*1.25                         # pincelada + contraste local
    c=np.clip(c,0,1); c=c/(1+.35*c)*1.12; c=c**1.18*1.12; L=c.mean(-1,keepdims=True); c=L+(c-L)*1.08
    e=np.hypot(sobel(gaussian_filter(L[...,0],1.1),0),sobel(gaussian_filter(L[...,0],1.1),1)); borda=np.clip((e-.35)/.9,0,1)*.55
    dentro=gaussian_filter(al,2.4); contorno=np.clip((1-dentro)*2.6,0,1)*.92; k=(1-np.maximum(borda,contorno*al))[...,None]
    fora=np.clip(gaussian_filter(al,1.5)*2.4,0,1); c=c*k+np.array([.028,.022,.026])*(1-k)*al[...,None]; al2=np.maximum(al,fora); c=c+np.array([.028,.022,.026])*np.clip(al2-al,0,1)[...,None]
    c=np.where(c>.55,.55+(c-.55)*.35,c)                                                                      # segura brilhos estourados
    return np.dstack([np.clip(c,0,1),al2])*255
def linha(dst,pts,esp,cor):
    h,w=dst.shape[:2]; m=Image.new('L',(w*2,h*2)); d=ImageDraw.Draw(m); q=[(x*2,y*2) for x,y in pts]; d.line(q,fill=255,width=int(esp*2),joint='curve'); m=np.array(m.resize((w,h),Image.LANCZOS))/255.; dst[:]=np.dstack([np.full((h,w),v) for v in cor]+[np.full((h,w),255.)])*m[...,None]+dst*(1-m[...,None])
def compor(arq,fase,gal,mov):
    J=json.load(open(arq[:-4]+'.json')); a=pintar(arq); h,w=a.shape[:2]; pm=J['px_m']*w; E=pm*.00325
    s=(J['sela'][0]*w,J['sela'][1]*h); pit=-J['pitch']; b=(J['boca'][0]*w,J['boca'][1]*h); fr=(J['frente'][0]*w,J['frente'][1]*h)
    m=(s[0]+.17*pm,s[1]-.20*pm); pts=[(lerp3(b[0]-.02*pm,m[0],t),lerp3(b[1]-.02*pm,m[1],t)+math.sin(t*math.pi)*.22*pm) for t in np.linspace(0,1,24)]; linha(a,pts,pm*.022,(14,10,10)); linha(a,pts,pm*.012,(74,44,30))
    incl=.10*gal+pit*.55+.02*math.sin(2*math.pi*fase)*mov
    # capa ao vento: deforma a arte a partir do ombro
    y,x=np.mgrid[0:H.height,0:H.width].astype(np.float32); f=np.clip((236-x)/236,0,1)*np.clip((y-150)/90,0,1); amp=(6+13*gal)*mov
    dy=amp*f*np.sin(2*math.pi*fase-(236-x)*.021)+f*f*46*gal; dx=amp*.5*f*np.cos(2*math.pi*fase-(236-x)*.017)
    P=pre(CR); W=np.stack([map_coordinates(P[...,k],[y+dy,x+dx],order=1,cval=0) for k in range(4)],-1); al=np.maximum(W[...,3:],1e-3); W[...,:3]=W[...,:3]/al*255; W=np.clip(W,0,255)
    por(a,W,afim((268,322),(s[0]-.01*pm,s[1]-.03*pm),E,incl))
    q=(s[0]-.02*pm,s[1]-.02*pm); ac=-1.02+incl*.4; por(a,CX,afim((252,318),q,E*1.02,ac))
    v=(-30*E*1.02,96*E*1.02); jo=(q[0]+v[0]*math.cos(ac)-v[1]*math.sin(ac),q[1]+v[0]*math.sin(ac)+v[1]*math.cos(ac)); por(a,PE,afim((418,436),jo,E*.96,.20-.05*gal+.04*math.sin(2*math.pi*fase+1)*mov))
    al=np.maximum(a[...,3:],1e-3); a[...,:3]=np.where(a[...,3:]>0,a[...,:3]/al*255,0); return Image.fromarray(np.clip(a,0,255).astype(np.uint8),'RGBA')
lerp3=lambda a,b,t:a+(b-a)*t
if __name__=='__main__':
    for arq,fase,gal,mov,out in (l.split(',') for l in sys.argv[1:]): compor(arq,float(fase),float(gal),float(mov)).save(out)
