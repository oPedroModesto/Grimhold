"""Modela e renderiza os itens de equipamento no Blender (Cycles), com fundo transparente.
uso: python modelar.py <pasta_saida> [filtro ...]     ex.: python modelar.py /tmp/r sword_ gelo
Depois rode pintar.py para dar o acabamento e gravar assets/items/*.webp."""
import os, sys, math, random, bpy, mathutils
from pathlib import Path
from temas import TEMAS, MODELOS
from texturas import gerar
TEX=gerar(os.environ.get('TEX','/tmp/itens_tex')).resolve()
V=mathutils.Vector; pi=math.pi; sin,cos=math.sin,math.cos
lerp=lambda a,b,t:a+(b-a)*t
R=random.Random(1); M={}; T={}; RAIZ=None

# ---------------- materiais ----------------
def hexa(h): return tuple((int(h[i:i+2],16)/255)**2.2 for i in (1,3,5))+(1,)
def rede(nome):
    m=bpy.data.materials.new(nome); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; co=n.new('ShaderNodeTexCoord').outputs['Object']
    def N(tipo,liga={},**v):                    # cria um nó, liga as entradas e preenche valores
        k=n.new('ShaderNode'+tipo)
        for a,b in v.items(): setattr(k,a,b)
        for a,b in liga.items():
            e=k.inputs[a]
            if isinstance(b,bpy.types.NodeSocket): l.new(b,e)
            else: e.default_value=b
        return k
    ruido=lambda esc,det=6,dist=0,vec=None: N('TexNoise',{'Vector':vec or co,'Scale':esc,'Detail':det,'Distortion':dist}).outputs[0]
    faixa_=lambda x,a,b,c=0,d=1: N('MapRange',{'Value':x,'From Min':a,'From Max':b,'To Min':c,'To Max':d}).outputs[0]
    mistura=lambda f,a,b,modo='MIX': (lambda k:k.outputs['Result'])(N('Mix',{'Factor':f,'A':a,'B':b},data_type='RGBA',blend_type=modo))
    def imagem(arq,esc,giro=(0,0,0)):
        g=N('Mapping',{'Vector':co,'Scale':(esc,)*3,'Rotation':giro}); k=N('TexImage',{'Vector':g.outputs[0]},projection='BOX',projection_blend=.25); k.image=bpy.data.images.load(str(TEX/arq),check_existing=True); k.image.colorspace_settings.name='Non-Color'; return k.outputs[0]
    ao=lambda d,dentro=False: N('AmbientOcclusion',{'Distance':d},samples=8,inside=dentro).outputs['AO']
    def relevo(camadas):
        nm=None
        for h,f,d in camadas: k=N('Bump',{'Height':h,'Strength':f,'Distance':d}); (l.new(nm,k.inputs['Normal']) if nm else None); nm=k.outputs[0]
        l.new(nm,b.inputs['Normal'])
    def quina(r=.018):
        bv=N('Bevel',samples=6); bv.inputs['Radius'].default_value=r; d=N('VectorMath',{0:bv.outputs[0],1:n.new('ShaderNodeNewGeometry').outputs['Normal']},operation='DOT_PRODUCT'); return faixa_(d.outputs['Value'],.99,.88)
    mult=lambda x,y: N('Math',{0:x,1:y},operation='MULTIPLY').outputs[0]
    b=n['Principled BSDF']; return m,b,l,N,ruido,faixa_,mistura,imagem,ao,relevo,quina,mult
rgb=lambda c,k=1:tuple(min(1,x*k) for x in c[:3])+(1,)
def metal(nome,cor,rug,ferrugem=None,gravado=0,martelo=.25):
    """Metal forjado: marteladas, riscos, sujeira nas frestas e quina polida pelo uso."""
    m,b,l,N,ruido,faixa_,mistura,imagem,ao,relevo,quina,mult=rede(nome); c=hexa(cor); mancha=ruido(3.2,8,.6); fino=ruido(26,9); risco=imagem('riscos.png',1.1); risco2=imagem('riscos.png',2.3,(.5,.9,1.3))
    base=mistura(faixa_(mancha,.30,.74),rgb(c,.62),rgb(c,.88)); base=mistura(faixa_(fino,.42,.62,0,.35),base,rgb(c,1.3)); base=mistura(mult(risco,.55),base,rgb(c,1.9))
    fresta=faixa_(ao(.10),.35,.88,1,0); suj=mult(fresta,faixa_(fino,.25,.6,.55,1)); alt=None
    if gravado: alt=imagem('arabesco.png',gravado); base=mistura(faixa_(alt,.22,.55,.88,0),base,(.012,.009,.007,1))
    base=mistura(quina(),base,rgb(c,1.75)); base=mistura(suj,base,(.018,.013,.010,1))
    met=faixa_(suj,0,1,1,.25)
    if ferrugem:
        f=mult(faixa_(ruido(4.5,10,.8),.44,.60),.92); base=mistura(f,base,mistura(ruido(30,8),rgb(hexa(ferrugem),.35),rgb(hexa(ferrugem),1.05))); met=N('Math',{0:met,1:f},operation='SUBTRACT',use_clamp=True).outputs[0]
    l.new(base,b.inputs['Base Color']); l.new(met,b.inputs['Metallic']); r=N('Math',{0:faixa_(ruido(9,8,.4),.3,.7,rug-.13,rug+.17),1:mult(suj,.4)},operation='ADD',use_clamp=True).outputs[0]
    if ferrugem: r=N('Math',{0:r,1:mult(f,.35)},operation='ADD',use_clamp=True).outputs[0]
    l.new(r,b.inputs['Roughness']); cel=N('TexVoronoi',{'Vector':co_(m),'Scale':8.5,'Smoothness':.6},feature='SMOOTH_F1').outputs[0]
    relevo([(cel,martelo,.022),(ruido(55,6),.16,.006),(risco,-.22,.004),(risco2,-.14,.003)]+([(alt,.85,.014)] if alt else [])); return m
def co_(m): return next(k for k in m.node_tree.nodes if k.type=='TEX_COORD').outputs['Object']
def couro(nome,cor):
    m,b,l,N,ruido,faixa_,mistura,imagem,ao,relevo,quina,mult=rede(nome); c=hexa(cor); mancha=ruido(4,9,.7); base=mistura(faixa_(mancha,.32,.7),rgb(c,.38),rgb(c,1.15)); grao=N('TexVoronoi',{'Vector':co_(m),'Scale':62},feature='DISTANCE_TO_EDGE').outputs[0]; vinco=ruido(9,10,2.2)
    base=mistura(faixa_(grao,0,.10,.5,0),base,rgb(c,.22)); base=mistura(mult(quina(.03),.75),base,rgb(c,2.6)); base=mistura(mult(imagem('riscos.png',.9),.35),base,rgb(c,2.4)); base=mistura(faixa_(ao(.12),.3,.85,.9,0),base,(.006,.004,.003,1))
    l.new(base,b.inputs['Base Color']); l.new(faixa_(mancha,.3,.7,.62,.38),b.inputs['Roughness']); b.inputs['Specular IOR Level'].default_value=.45; relevo([(vinco,.42,.03),(grao,.32,.006),(ruido(120,3),.12,.003)]); return m
def pano(nome,cor):
    m,b,l,N,ruido,faixa_,mistura,imagem,ao,relevo,quina,mult=rede(nome); c=hexa(cor); base=mistura(faixa_(ruido(3.5,8,.5),.3,.7),rgb(c,.38),rgb(c,.85)); tr=imagem('trama.png',1.15); base=mistura(faixa_(tr,.1,.6,.45,0),base,rgb(c,.3)); base=mistura(mult(quina(.03),.5),base,rgb(c,2.0)); base=mistura(faixa_(ao(.16),.25,.9,.92,0),base,rgb(c,.05))
    g=N('Mapping',{'Vector':co_(m),'Scale':(1.5,1.5,.8)}).outputs[0]; dobra=ruido(1.9,3,1.4,g)
    l.new(base,b.inputs['Base Color']); b.inputs['Roughness'].default_value=.86; b.inputs['Sheen Weight'].default_value=.25; b.inputs['Sheen Roughness'].default_value=.4; b.inputs['Specular IOR Level'].default_value=.2; relevo([(dobra,.6,.12),(ruido(14,5,.8),.22,.02),(tr,.45,.005)]); return m
def fosco(nome,cor,rug=.6,onda=0):
    m,b,l,N,ruido,faixa_,mistura,imagem,ao,relevo,quina,mult=rede(nome); c=hexa(cor)
    if onda: g=N('Mapping',{'Vector':co_(m),'Scale':(6,6,.55)}).outputs[0]; v=ruido(4,9,1.2,g)      # veios ao longo do cabo
    else: v=ruido(7,9,.5)
    base=mistura(faixa_(v,.32,.68),rgb(c,.28),rgb(c,1.2)); base=mistura(faixa_(ao(.10),.3,.85,.9,0),base,rgb(c,.08)); base=mistura(mult(quina(.02),.5),base,rgb(c,1.9)); l.new(base,b.inputs['Base Color']); l.new(faixa_(v,.3,.7,rug+.12,rug-.12),b.inputs['Roughness']); relevo([(v,.6 if onda else .3,.02),(ruido(60,4),.15,.005)]); return m
def cristal(nome,cor,emis):
    """Gema lapidada: absorve luz por dentro, com inclusões, e só um brilho leve no miolo."""
    m,b,l,N,ruido,faixa_,mistura,imagem,ao,relevo,quina,mult=rede(nome); c=hexa(cor); no=ruido(6.5,7,2.0); base=mistura(faixa_(no,.36,.66),rgb(c,.10),rgb(c,.95)); l.new(base,b.inputs['Base Color']); l.new(base,b.inputs['Emission Color'])
    b.inputs['Roughness'].default_value=.04; b.inputs['IOR'].default_value=1.9; b.inputs['Coat Weight'].default_value=1; b.inputs['Coat Roughness'].default_value=.02; b.inputs['Transmission Weight'].default_value=.30
    lw=N('LayerWeight',{'Blend':.5}).outputs['Facing']; l.new(faixa_(lw,0,.8,emis*.30,.0),b.inputs['Emission Strength']); return m
def escamas(nome,cor):
    """Pele de cobra: placas pequenas, claras no meio e escuras na emenda, com brilho úmido."""
    m,b,l,N,ruido,faixa_,mistura,imagem,ao,relevo,quina,mult=rede(nome); c=hexa(cor); g=N('Mapping',{'Vector':co_(m),'Scale':(1,1,.72)}).outputs[0]; cel=N('TexVoronoi',{'Vector':g,'Scale':30},feature='DISTANCE_TO_EDGE').outputs[0]
    base=mistura(faixa_(ruido(5,6,.8),.38,.62),rgb(c,.30),rgb(c,1.15)); base=mistura(faixa_(cel,.02,.16,.92,0),base,rgb(c,.06)); base=mistura(mult(faixa_(cel,.2,.42),.45),base,rgb(c,2.4)); base=mistura(faixa_(ao(.10),.3,.85,.9,0),base,(.004,.007,.002,1))
    l.new(base,b.inputs['Base Color']); b.inputs['Metallic'].default_value=.25; b.inputs['Roughness'].default_value=.34; b.inputs['Coat Weight'].default_value=.6; b.inputs['Coat Roughness'].default_value=.2; relevo([(faixa_(cel,0,.22),.75,.018),(ruido(70,4),.1,.003)]); return m
def preparar(t):
    M.clear(); T.clear(); T.update(t); fe=t.get('ferrugem')
    M['metal']=metal('metal',t['metal'],t.get('rug',.34),fe); M['metal2']=metal('metal2',t.get('metal2',t['metal']),t.get('rug',.34)+.06,fe,martelo=.35)
    M['gravado']=metal('gravado',t['metal'],t.get('rug',.34),fe,gravado=0 if fe else 1.35)
    M['ouro']=metal('ouro',t['friso'],.30,None,martelo=.10); M['ouro2']=metal('ouro2',t['friso'],.32,None,gravado=2.1,martelo=.05)
    M['couro']=couro('couro',t['couro']); M['pano']=pano('pano',t['pano']); M['pano2']=pano('pano2',t.get('pano2',t['couro'])); M['pelo']=fosco('pelo',t.get('pelo','#cfd3d4'),.8); M['madeira']=fosco('madeira',t.get('madeira','#5a3a22'),.6,1); M['osso']=fosco('osso',t.get('osso','#b9a88a'),.5)
    if t.get('escama'): M['escama']=escamas('escama',t['escama'])
    M['gema']=cristal('gema',t['gema'],t.get('brilho',1.2)); M['escuro']=fosco('escuro','#0b0b0d',.9)
    r=bpy.data.materials.new('runa'); r.use_nodes=True; b=r.node_tree.nodes['Principled BSDF']; c=hexa(t.get('runa',t['gema'])); b.inputs['Base Color'].default_value=c; b.inputs['Emission Color'].default_value=c; b.inputs['Emission Strength'].default_value=t.get('runas',0)*1.15; M['runa']=r

# ---------------- malhas ----------------
def obj(nome,vs,fs,mat,ang=38,bev=0,solido=0,sub=0,pai=None):
    me=bpy.data.meshes.new(nome); me.from_pydata([tuple(v) for v in vs],[],fs); me.validate(); me.update()
    o=bpy.data.objects.new(nome,me); bpy.context.collection.objects.link(o); me.materials.append(M[mat])
    import bmesh; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(ang))
    if solido: k=o.modifiers.new('s','SOLIDIFY'); k.thickness=solido; k.offset=0
    if bev: k=o.modifiers.new('b','BEVEL'); k.width=bev; k.segments=2; k.limit_method='ANGLE'
    if sub: k=o.modifiers.new('d','SUBSURF'); k.levels=k.render_levels=sub
    o.parent=pai or RAIZ; return o
def loft(secoes,mat,fechado=True,tampas=True,**k):
    n=len(secoes[0]); vs=[p for s in secoes for p in s]; fs=[]
    for i in range(len(secoes)-1):
        for j in range(n if fechado else n-1): a=i*n+j; b=i*n+(j+1)%n; fs.append((a,b,b+n,a+n))
    if tampas and fechado: fs+=[tuple(range(n)),tuple(range((len(secoes)-1)*n,len(secoes)*n))]
    return obj('loft',vs,fs,mat,**k)
def lamina(A,B,t,mat='metal',dupla=True,**k):
    """Folha entre duas bordas (x,z). dupla: fio nos dois lados; senão A é o fio e B o dorso."""
    S=[]
    for i,(a,b) in enumerate(zip(A,B)):
        a=V((a[0],0,a[1])); b=V((b[0],0,b[1])); e=t if not isinstance(t,(list,tuple)) else t[i]
        if dupla: q=[(0,0),(.27,.62),(.5,1),(.73,.62),(1,0),(.73,-.62),(.5,-1),(.27,-.62)]
        else: q=[(0,0),(.34,.78),(.8,1),(1,.8),(1,-.8),(.8,-1),(.34,-.78),(0,0)]
        S.append([a.lerp(b,u)+V((0,-w*e,0)) for u,w in q])
    return loft(S,mat,ang=k.pop('ang',16),**k)
def tubo(pts,raios,mat,n=14,**k):
    pts=[V(p) for p in pts]; S=[]; ref=V((0,1,0)); raios=raios if isinstance(raios,(list,tuple)) else [raios]*len(pts)
    for i,p in enumerate(pts):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized(); u=d.cross(ref); u=(u if u.length>.05 else d.cross(V((1,0,0)))).normalized(); w=d.cross(u)
        S.append([p+(u*cos(a)+w*sin(a))*max(raios[i],.0015) for a in (2*pi*j/n for j in range(n))])
    return loft(S,mat,**k)
def torno(perfil,mat,n=28,centro=(0,0,0),eixo='z',ang=40,achat=1,**k):
    c=V(centro); S=[]
    for r,z in perfil:
        s=[]
        for j in range(n):
            a=2*pi*(j+.5)/n; p=V((r*cos(a),r*sin(a)*achat,z)); s.append(c+(p if eixo=='z' else V((p.x,-p.z,p.y)) if eixo=='y' else V((p.z,p.y,p.x))))
        S.append(s)
    return loft(S,mat,ang=ang,**k)
def placa(pts,esp,mat,y=0,bev=.012,**k):
    n=len(pts); vs=[(x,y-esp/2,z) for x,z in pts]+[(x,y+esp/2,z) for x,z in pts]
    return obj('placa',vs,[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],mat,bev=bev,**k)
def gema(c,r,mat='gema',lados=8,alt=1,eixo='y',prof=.55):
    return torno([(.001,r*prof),(r*.55,r*prof),(r,r*.12),(r*.9,-r*.15),(.001,-r*.6)] if eixo=='y' else [(.001,-r*alt),(r,0),(r*.62,r*alt*.55),(.001,r*alt*.75)],mat,n=lados,centro=c,eixo=eixo,ang=5)
def esfera(c,r,mat,esc=(1,1,1),n=28):
    return loft([[V(c)+V((r*esc[0]*sin(f)*cos(a),r*esc[1]*sin(f)*sin(a),r*esc[2]*cos(f))) for a in (2*pi*j/n for j in range(n))] for f in (pi*(i+.02)/(15.04-1+.0) for i in range(15))],mat)
def ponta(a,b,r,mat='gema',lados=6):           # estilhaço de cristal
    a,b=V(a),V(b); return tubo([a,a.lerp(b,.12),a.lerp(b,.72),b],[r*.7,r,r*.8,.001],mat,n=lados,ang=5)
def chifre(a,ctrl,b,r,mat='osso',n=12,aneis=0):
    a,c,b=V(a),V(ctrl),V(b); ps=[a*(1-t)**2+c*2*t*(1-t)+b*t*t for t in (i/(n*3) for i in range(n*3+1))]
    return tubo(ps,[r*(1-i/(n*3))**.8*(1+(.07*sin(i*2.1) if aneis else 0)) for i in range(n*3+1)],mat)
def runas(p0,p1,n,tam,y):
    if not T.get('runas'): return
    for i in range(n):
        c=V((lerp(p0[0],p1[0],(i+.5)/n),0,lerp(p0[1],p1[1],(i+.5)/n))); h=[(-.3,-.5),(-.3,.5),(.35,.2),(.35,-.5),(0,0),(0,.5)]; q=[(0,-.5),(0,.5)]+R.sample(h,3)
        for lado in (-1,1): tubo([c+V((x*tam*.8,lado*y,z*tam)) for x,z in q],tam*.05,'runa',n=5)
def rebites(ps,r=.018,mat='ouro'):
    for p in ps: esfera(p,r,mat,n=10)
def faixa(c,r,h,mat='ouro',achat=1): torno([(r,-h/2),(r*1.12,-h/2),(r*1.16,0),(r*1.12,h/2),(r,h/2)],mat,centro=c,achat=achat,tampas=False)
def cabo(z0,z1,r,mat='couro',voltas=9,aneis=True):
    tubo([(0,0,z0),(0,0,z1)],r,mat)
    n=voltas*12; tubo([(r*1.04*cos(i/12*2*pi),r*1.04*sin(i/12*2*pi),lerp(z0,z1,i/n)) for i in range(n+1)],r*.24,mat,n=6)
    if aneis: faixa((0,0,z0),r*1.05,r*.9); faixa((0,0,z1),r*1.05,r*.9)

# ---------------- cobras ----------------
def cabeca(p,d,n,s,boca=.45,pai=None):
    """Cabeça de víbora: 'd' é para onde olha, 'n' é o alto da cabeça. Boca aberta, presas e uma gota de veneno."""
    p,d,n=V(p),V(d).normalized(),V(n); n=(n-d*n.dot(d)).normalized(); w=d.cross(n); k=dict(pai=pai)
    def queixo(d,n,perfil,cima,mat='escama'):
        S=[]
        for t,lar,alt in perfil: S.append([p+d*s*t+w*(s*lar*sin(a))+n*(s*alt*max(cos(a),-.12)*cima) for a in(2*pi*j/24 for j in range(24))])
        return loft(S,mat,ang=60,**k)
    queixo(d,n,[(-.25,.26,.26),(.0,.40,.34),(.25,.54,.42),(.5,.52,.44),(.8,.40,.34),(1.05,.30,.24),(1.2,.17,.14),(1.26,.03,.03)],1)
    q=mathutils.Quaternion(w,boca); d2,n2=q@d,q@n                       # queixo de baixo, girado para abrir a boca
    if (d2-d).dot(n)>0: q=mathutils.Quaternion(w,-boca); d2,n2=q@d,q@n
    queixo(d2,n2,[(-.2,.24,.20),(.2,.44,.22),(.6,.36,.17),(.95,.22,.10),(1.08,.03,.02)],-1)
    for l in(-1,1):
        o=esfera(p+d*s*.62+w*(l*s*.41)+n*s*.24,s*.105,'runa',n=12); o.parent=pai or RAIZ
        o=chifre(p+d*s*.5+w*(l*s*.30)+n*s*.40,p+d*s*.2+w*(l*s*.52)+n*s*.62,p-d*s*.2+w*(l*s*.60)+n*s*.60,s*.11,'escama',n=5); o.parent=pai or RAIZ
        a=p+d*s*.98+w*(l*s*.19)-n*s*.02; f=a-n*s*.58-d*s*.16; o=chifre(a,a-n*s*.32+d*s*.10,f,s*.075,n=5); o.parent=pai or RAIZ
        o=esfera(f-n*s*.05,s*.055,'gema',(1,1,1.5),n=10); o.parent=pai or RAIZ
def serpente(pts,r,olha=None,alto=(0,0,1),cab=1.9,pai=None,boca=.45):
    """Cobra pelo caminho dado, da ponta do rabo à cabeça."""
    P=[V(p) for p in pts]; P=[P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]; C=[]
    for i in range(1,len(P)-2):
        for j in range(8):
            t=j/8; a,b,c,d=P[i-1:i+3]; C.append(.5*(b*2+(c-a)*t+(a*2-b*5+c*4-d)*t*t+(b*3-a-c*3+d)*t**3))
    C.append(P[-2]); m=len(C)-1
    tubo(C,[r*(min(1,.06+(i/m)*2.6))*(1-.30*max(0,(i/m-.8)/.2)) for i in range(m+1)],'escama',n=16,pai=pai); cabeca(C[-1],olha or (C[-1]-C[-3]),alto,r*cab,boca,pai)
def naja(e,s):
    """Naja de frente com o capelo aberto, dentro do vazio 'e'."""
    L=[(0,.05),(.07,.14),(.20,.34),(.29,.55),(.27,.72),(.15,.86),(.05,.92)]; n=22
    def larg(z): 
        for (a,b),(c,d) in zip(L,L[1:]):
            if b<=z<=d: return lerp(a,c,(z-b)/(d-b))
        return .02
    for y0,mat,q in((0,'escama',1),(-.052,'ouro',.62)):
        S=[]
        for i in range(n+1): z=lerp(.06,.91 if q==1 else .74,i/n); g=larg(z)*q; S.append([V((s*g*x,s*(y0-.10*(1-abs(x)**1.6)+.03*abs(x)-.10*max(0,z-.6)+yy),s*z)) for x,yy in([(x/6,0) for x in range(-6,7)]+[(x/6,.05) for x in range(6,-7,-1)])])
        loft(S,mat,ang=60,pai=e)
    for i in range(5): z=.24+.11*i; g=larg(z)*.55; tubo([(s*g*x,s*(-.175+.075*abs(x)**1.6-.10*max(0,z-.6)),s*(z+.03*abs(x))) for x in(-1,-.6,-.2,.2,.6,1)],s*.012,'escama',n=6,pai=e)
    cabeca((0,-.12*s,.84*s),(0,-1,-.22),(0,-.2,1),s*.235,.5,e)
    tubo([(.0,0,.12*s),(-.10*s,-.03*s,-.02*s),(-.02*s,-.07*s,-.13*s),(.14*s,-.05*s,-.10*s),(.20*s,0,.02*s)],[.075*s,.075*s,.065*s,.045*s,.008*s],'escama',n=12,pai=e)

# ---------------- motivos: o enfeite que dá família às peças ----------------
def ornamento(c,tam,ang=0,y=0,mot=None):
    """Enfeite apontado para 'ang' (0 = para cima), na frente da peça."""
    mot=mot or T['motivo']; e=bpy.data.objects.new('e',None); bpy.context.collection.objects.link(e); e.parent=RAIZ; e.location=(c[0],y+(c[1] if len(c)>2 else 0),c[-1]); e.rotation_euler=(0,ang,0); k=dict(pai=e); s=tam
    if mot in('rude','sobrio'): placa([(-.22*s,0),(0,.75*s),(.22*s,0),(0,-.2*s)],.07*s+.02,'metal',**k)
    elif mot=='runico': placa([(-.3*s,.1*s),(0,s),(.3*s,.1*s),(0,-.35*s)],.08*s+.02,'ouro2',**k); placa([(-.1*s,.15*s),(0,.6*s),(.1*s,.15*s),(0,0)],.12*s+.03,'runa',bev=0,**k)
    elif mot=='solar':
        for i in range(-3,4): a=i*.36; h=s*(1 if i%2==0 else .68); u=V((sin(a),0,cos(a))); w=V((cos(a),0,-sin(a)))*.09*s; lamina([(p.x,p.z) for p in (u*.1*s-w,u*h*.5-w*.8,u*h)],[(p.x,p.z) for p in (u*.1*s+w,u*h*.5+w*.8,u*h*1.001)],.05*s,'ouro',**k)
    elif mot=='vazio':
        for i in (-2,-1,0,1,2): a=i*.42; h=s*(1.05-.2*abs(i)); o=ponta((0,0,0),(sin(a)*h,0,cos(a)*h),.12*s,'gema' if i%2==0 else 'metal'); o.parent=e
    elif mot=='brasa':
        for i in (-1,0,1): h=s*(1 if i==0 else .7); x=i*.2*s; lamina([(x-.12*s,0),(x-.15*s+i*.1*s,h*.4),(x+i*.12*s,h*.7),(x+i*.3*s+.04*s,h)],[(x+.12*s,0),(x+.12*s+i*.1*s,h*.4),(x+.1*s+i*.12*s,h*.66),(x+i*.3*s+.05*s,h)],.05*s,'metal',**k)
    elif mot=='torre': placa([(-.34*s,0),(-.34*s,.62*s),(-.2*s,.62*s),(-.2*s,.46*s),(-.08*s,.46*s),(-.08*s,.7*s),(.08*s,.7*s),(.08*s,.46*s),(.2*s,.46*s),(.2*s,.62*s),(.34*s,.62*s),(.34*s,0),(0,-.25*s)],.12*s,'metal2',**k); g=gema((0,-.07*s,.18*s),.12*s); g.parent=e
    elif mot=='lua':
        L=[]; Q=[]
        for i in range(17): a=lerp(-.75*pi,.75*pi,i/16)+pi; L.append((.5*s*sin(a),.45*s+.5*s*cos(a))); Q.append((.4*s*sin(a)*(1 if 0<i<16 else 1.25),.45*s+(.40*s*cos(a)+.13*s if 0<i<16 else .5*s*cos(a))))
        lamina(L,Q,.05*s,'ouro',**k); g=gema((0,-.04*s,.52*s),.13*s); g.parent=e
    elif mot=='gelo':
        for i,(a,h) in enumerate([(-.7,.62),(-.32,.85),(.05,1.12),(.4,.78),(.8,.55)]): o=ponta((0,.02*i,0),(sin(a)*h*s,-.05*s*(i%2),cos(a)*h*s),.13*s); o.parent=e
    elif mot=='espinho':
        for l in (-1,1): o=chifre((l*.06*s,0,0),(l*.55*s,-.1*s,.35*s),(l*.30*s,0,s),.11*s,'osso'); o.parent=e
        o=gema((0,-.06*s,.12*s),.14*s); o.parent=e
    elif mot=='cobra': naja(e,s*1.15)
    elif mot=='asa':
        for l in (-1,1):
            for i in range(5):
                a=l*(.35+i*.27); h=s*(1.1-.13*i); u=V((sin(a),0,cos(a))); w=V((cos(a),0,-sin(a)))*.085*s; b=V((l*.05*s,0,-.03*s*i)); f=lamina([(p.x,p.z) for p in (b-w*.4,b+u*h*.45-w,b+u*h*.8-w*.8,b+u*h)],[(p.x,p.z) for p in (b+w*.4,b+u*h*.45+w,b+u*h*.8+w*.7,b+u*h*1.001)],.035*s,'ouro' if i%2==0 else 'metal',**k); f.location=(0,-.012*i*s,0)
        g=gema((0,-.07*s,.02*s),.15*s); g.parent=e
def lascas(A,q=.05):                            # fio quebrado
    return [(x+R.uniform(-q,q)*(0<i<len(A)-1),z+R.uniform(-q,q)*.4*(0<i<len(A)-1)) for i,(x,z) in enumerate(A)]

# ---------------- armas ----------------
def folha(z0,L,w,mot,t=.045):
    """Lâmina reta de espada/adaga conforme o motivo."""
    N=26; A=[];B=[]
    for i in range(N+1):
        u=i/N; z=z0+L*u; pt=1 if u<.82 else max(0,(1-u)/.18); l=r=w*pt; cx=0
        if mot=='rude': l=r=w*(1-.12*u)*(1 if u<.88 else (1-u)/.12); 
        if mot=='runico': l=r=w*pt*(1+.22*(abs(u-.12)<.05))
        if mot=='solar': l=r=w*pt*(1+.16*sin(u*22))
        if mot=='vazio': l=w*pt*(1.15+.35*((u*5)%1)); r=w*pt*(1.15+.35*((u*5+.5)%1))
        if mot=='brasa': l=w*pt*(1+.45*((u*4+.3)%1)*(u<.8)); r=w*pt*(1+.45*((u*4)%1)*(u<.8))
        if mot=='torre': pt=1 if u<.9 else max(0,(1-u)/.1); l=r=w*1.35*pt*(1 if (u<.12 or u>.17) else .8)
        if mot=='lua': cx=w*1.5*sin(u*pi*.9)-w*1.2*u; l=w*pt; r=w*.8*pt
        if mot=='gelo': l=w*pt*(1.05+.3*(int(u*7)%2)); r=w*pt*(1.05+.3*(int(u*7+1)%2))
        if mot=='espinho': cx=w*.6*sin(u*3*pi); l=r=w*(1-u*.35)*min(1,(1-u)/.16)
        if mot=='cobra': cx=w*.62*sin(u*4.6*pi)*(1-.35*u); l=r=w*(1.02-.30*u)*min(1,(1-u)/.16)
        if mot=='asa': l=r=w*(.72+.5*sin(u*pi)**2)*min(1,(1-u)/.14)
        A.append((cx-l,z)); B.append((cx+r+1e-4,z))
    if mot=='rude': A=lascas(A,.016); B=lascas(B,.016)
    lamina(A,B,t,'metal')
    if mot=='gelo':
        for i in range(6): s=(-1)**i; z=z0+L*(.1+.12*i); ponta((s*w*.6,-t*.4,z),(s*w*2.1,-t,z+L*.16),w*.3)
    if mot=='vazio':
        lamina([(x*.32,z) for x,z in A],[(x*.32,z) for x,z in B],t*1.35,'gema')
    if mot=='cobra':                              # canal de veneno no meio da lâmina, escorrendo pelo fio
        G=[(lerp(a[0],b[0],.5),a[1],b[0]-a[0]) for a,b in zip(A,B)][2:-3]; lamina([(x-.13*q,z) for x,z,q in G],[(x+.13*q,z) for x,z,q in G],t*1.35,'gema')
        for i in(6,11,15,20): a=A[i] if i%2 else B[i]; esfera((a[0],-.012,a[1]-.02),.019,'gema',(1,1,1.9),n=10)
    if mot=='espinho':
        for i in range(4): s=(-1)**i; z=z0+L*(.12+.17*i); chifre((s*w*.7,0,z),(s*w*2.1,0,z+.02),(s*w*2.0,0,z+L*.13),w*.24)
    if mot in('runico','brasa','torre','lua','solar','asa'):
        k=lambda u:(w*1.5*sin(u*pi*.9)-w*1.2*u if mot=='lua' else 0); runas((k(.12),z0+L*.12),(k(.62),z0+L*.66),6 if L>1 else 4,w*.95,t*1.08)
def guarda(z,w,mot,s=1):
    if mot in('rude',): placa([(-w,z-.04),(-w,z+.05),(w,z+.05),(w,z-.04)],.12,'metal2',bev=.02)
    elif mot=='sobrio': placa([(-w,z+.09),(-w*.9,z-.02),(0,z-.07),(w*.9,z-.02),(w,z+.09),(w*.6,z+.06),(0,z+.06),(-w*.6,z+.06)],.13,'ouro2',bev=.02)
    elif mot=='torre': placa([(-w*1.15,z-.13),(-w*1.15,z+.13),(-w*.8,z+.13),(-w*.8,z+.06),(w*.8,z+.06),(w*.8,z+.13),(w*1.15,z+.13),(w*1.15,z-.13),(w*.7,z-.06),(-w*.7,z-.06)],.17,'metal2',bev=.025); placa([(-w*.7,z-.03),(-w*.7,z+.03),(w*.7,z+.03),(w*.7,z-.03)],.2,'ouro2')
    elif mot in('asa','lua','solar'):
        for l in(-1,1): chifre((0,0,z),(l*w*.8,0,z-.1),(l*w*1.15,0,z+(.22 if mot!='solar' else .02)),.075,'ouro')
        ornamento((0,z-.04),.30*s if mot!='asa' else .42*s,0 if mot!='lua' else pi,-.05)
    elif mot=='cobra':
        for l in(-1,1): serpente([(-l*w*.25,.05*l,z-.03),(l*w*.12,-.05,z+.02),(l*w*.55,0,z-.05),(l*w*.98,0,z-.03),(l*w*1.18,0,z+.10)],.052*(.8+.2*s),(l*.75,-.25,.62),(-l*.6,-.3,.75),1.75)
    elif mot=='espinho':
        for l in(-1,1): chifre((0,0,z),(l*w*1.1,0,z+.02),(l*w*1.0,0,z-.27),.085); chifre((0,0,z+.02),(l*w*.7,0,z+.06),(l*w*.72,0,z+.28),.06)
    else:
        for l in(-1,1): lamina([(0,z+.07),(l*w*.6,z+.05),(l*w*1.05,z+.17),(l*w*1.22,z+.06)],[(0,z-.07),(l*w*.6,z-.05),(l*w*.98,z-.02),(l*w*1.221,z+.05)],.06,'ouro' if mot!='gelo' else 'metal2')
        if mot in('gelo','vazio'):
            for l in(-1,1): ornamento((l*w*.8,z),.2*s,l*pi/2.6)
    if mot!='rude': placa([(-.09,z),(0,z+.13),(.09,z),(0,z-.13)],.2,'ouro2'); gema((0,-.1,z),.058 if mot!='sobrio' else .04)
def pomo(z,mot):
    if mot in('rude','sobrio'): esfera((0,0,z),.075,'metal2',(1,1,.85))
    elif mot=='torre': torno([(.05,.08),(.11,.05),(.11,-.05),(.05,-.09)],'metal2',n=6,centro=(0,0,z),ang=20); gema((0,-.10,z),.045)
    else: ornamento((0,z+.05),.17,pi); esfera((0,0,z+.03),.06,'ouro'); gema((0,-.055,z+.03),.04)
def sword(m): folha(-.30,1.42,.105 if m!='torre' else .12,m); guarda(-.33,.33,m); cabo(-.78,-.38,.05); pomo(-.86,m)
def dagger(m):
    N=26; A=[];B=[]; w=.17; onda={'cobra':.13,'lua':.10,'espinho':.07,'brasa':.05,'solar':.045,'vazio':.03}.get(m,0)
    for i in range(N+1):
        u=i/N; z=-.16+.86*u; k=(.62+.55*sin(min(1,u*1.25)*pi)**1.0)*min(1,(1-u)/.42)**.8; cx=onda*sin(u*(pi if m in('lua','cobra') else 3*pi)); q=1+(.22*((u*4)%1) if m in('brasa','vazio') else .14*(int(u*7)%2) if m=='gelo' else 0)*(u<.7)
        A.append((cx-w*k*q,z)); B.append((cx+w*k*(1 if m not in('gelo','vazio') else q)+1e-4,z))
    if m=='cobra':                                # curva de presa, da guarda até a ponta
        A=[];B=[]
        for i in range(N+1): u=i/N; c=-.05+.10*sin(u*pi*.75)+.19*u**2.6; k=.115*(1+.25*sin(min(1,u*1.6)*pi))*(1-u**2.2)**.9; A.append((c-k,-.16+.98*u-.05*u*u)); B.append((c+k+1e-4,-.16+.98*u-.05*u*u))
    if m=='rude': A=lascas(A,.02)
    if m=='torre': A=[(-w*(1 if u<.6 else (1-u)/.4),-.16+.86*u) for u in(i/N for i in range(N+1))]; B=[(-x+1e-4,z) for x,z in A]
    lamina(A,B,.05,'metal'); 
    if m!='rude': lamina([(a[0]*.45+b[0]*.55-.03*(1-i/N),a[1]*.9-.02) for i,(a,b) in enumerate(zip(A,B))],[(a[0]*.45+b[0]*.55+.03*(1-i/N)+.001,a[1]*.9-.02) for i,(a,b) in enumerate(zip(A,B))],.062,'escuro' if m not in('vazio','cobra') else 'gema')
    if m=='cobra': [esfera((q[0]*.97,-.012,q[1]-.02),.017,'gema',(1,1,1.9),n=10) for q in(A[8],B[13],A[18])]
    else: runas((0,-.04),(onda*.5,.36),3,.13,.068)
    if m=='gelo': [ponta((l*.10,-.02,.0+.16*i),(l*.30,-.05,.16+.2*i),.045) for l in(-1,1) for i in range(2)]
    if m=='espinho': [chifre((l*.13,0,.02+.18*i),(l*.32,0,.02+.18*i),(l*.30,0,.2+.18*i),.035) for l in(-1,1) for i in range(2)]
    guarda(-.2,.25,m,.7); cabo(-.60,-.26,.055,voltas=6)
    torno([(.055,-.03),(.085,-.03),(.085,.03),(.055,.03),(.055,-.03)],'ouro' if m!='rude' else 'metal2',centro=(0,0,-.70),eixo='y',tampas=False); gema((0,-.03,-.70),.05) if m!='rude' else 0
def machadinha(l,z,w,h,mot,t=.06):
    N=18; A=[];B=[]
    for i in range(N+1):
        u=i/N; a=lerp(-1,1,u); bico=1+.16*abs(a)**3; x=w*(1-.30*a*a)*(1 if mot!='torre' else 1.0+.12*(abs(a)<.8)); zz=z+a*h*bico
        if mot=='brasa': x*=1+.13*((u*4)%1)
        if mot=='gelo': x*=1+.14*(int(u*8)%2)
        if mot=='vazio': x*=1+.22*((u*3)%1)
        if mot=='solar': x*=1+.06*sin(u*30)
        if mot=='espinho': x*=1+.25*max(0,cos(u*6*pi))**6
        if mot=='lua': x=w*(1.05-.62*a*a); zz=z+a*h*1.5
        A.append((l*x,zz)); B.append((l*.05 if mot!='lua' else l*(.05+w*.35*(1-a*a)*0+.0+w*.18*a*a),z+a*h*(.42 if mot!='torre' else .75) if mot!='lua' else z+a*h*(.34+.9*abs(a)**3)))
    if mot=='rude': A=lascas(A,.02)
    lamina(A,B,t,'metal',dupla=False); 
    if mot not in('rude','sobrio'): runas((l*w*.62,z-h*.62),(l*w*.62,z+h*.62),5,.085,t*.93)
def axe(m):
    tubo([(0,0,-1.12),(0,0,.95)],.045,'madeira' if m in('rude','sobrio','runico','espinho') else 'metal2')
    machadinha(1,.56,.50,.36,m)
    if m in('rude',): placa([(-.17,.46),(-.17,.66),(0,.68),(0,.44)],.13,'metal2')
    elif m in('sobrio','runico'): lamina([(-.05,.70),(-.2,.62),(-.42,.52)],[(-.05,.42),(-.2,.48),(-.421,.51)],.06,'metal')
    else: machadinha(-1,.56,.42 if m!='torre' else .5,.30 if m!='torre' else .36,m)
    faixa((0,0,.86),.05,.08); faixa((0,0,.28),.05,.08); cabo(-1.0,-.35,.047,voltas=10)
    if m!='rude': ornamento((0,.9),.3,0); placa([(-.1,.56),(0,.74),(.1,.56),(0,.38)],.17,'ouro2'); gema((0,-.09,.56),.06); faixa((0,0,-.1),.048,.05)
    pomo(-1.16,m)
def scythe(m):
    pts=[(.05*sin(i/10*2*pi),0,lerp(-1.2,.84,i/10)) for i in range(11)]; tubo(pts,.043,'madeira' if m in('rude','sobrio','runico') else 'metal2')
    N=22;A=[];B=[]
    for i in range(N+1):
        u=i/N; a=lerp(.1,2.25,u); cx,cz=-.03,-.02; r=.94; x=cx-r*sin(a)*1.02; z=cz+r*cos(a)*.98; w=.26*(1-u)**.75*(1+.25*sin(u*pi)); 
        if m=='brasa': w*=1+.3*((u*5)%1)
        if m=='gelo': w*=1+.25*(int(u*9)%2)
        if m=='vazio': w*=1+.5*((u*4)%1)
        if m=='espinho': w*=.9+.2*sin(u*20)
        if m=='solar': w*=1+.14*sin(u*30)
        A.append((x+sin(a)*w,z-cos(a)*w)); B.append((x,z))
    if m=='rude': A=lascas(A,.014)
    lamina(A,B,.05,'metal',dupla=False)
    if m not in('rude','sobrio'):
        for i in range(2,12,2): p=(V((*A[i],0))+V((*B[i],0)))/2; runas((p.x-.01,p.y),(p.x+.01,p.y),1,.10,.055)
        ornamento((.05,.9),.36,pi*.35); 
        if m in('gelo','espinho','vazio'): ornamento((-.35,.86),.3,-.35)
    else: placa([(.02,.78),(.22,.84),(.02,.95)],.09,'metal2')
    placa([(-.1,.78),(-.1,.97),(.1,.99),(.1,.76)],.15,'ouro2' if m not in('rude',) else 'metal2'); 
    if m!='rude': gema((0,-.08,.875),.055)
    cabo(-.55,-.05,.048,voltas=8); faixa((.03,0,.45),.045,.05); pomo(-1.24,m)
def staff(m):
    pts=[(.035*sin(i*1.3),.02*cos(i*1.7),lerp(-1.2,.52,i/14)) for i in range(15)] if m in('rude','runico','espinho') else [(0,0,-1.2),(0,0,.52)]
    tubo(pts,[lerp(.036,.056,i/(len(pts)-1)) for i in range(len(pts))],'madeira' if m in('rude','sobrio','runico','espinho') else 'metal2'); cabo(-.42,.02,.052,voltas=8); z=.78
    if m!='rude': faixa((0,0,.45),.06,.09); faixa((0,0,.3),.055,.04)
    if m=='rude':
        for i,(dx,h) in enumerate([(-.17,.36),(.14,.42),(.02,.3)]): tubo([(0,0,.5),(dx*1.2,.03*i,.66),(dx*.7,0,.5+h)],[.05,.04,.008],'madeira'); 
        gema((0,0,.72),.075,eixo='z',lados=6,alt=1.4)
    elif m=='sobrio': esfera((0,0,z),.17,'gema'); [chifre((0,0,.5),(l*.32,0,.62),(l*.12,0,.99),.045,'ouro') for l in(-1,1)]; torno([(.05,-.02),(.13,.05),(.1,.1)],'ouro',centro=(0,0,.52))
    elif m=='runico': placa([(-.2,.62),(0,1.16),(.2,.62),(0,.45)],.12,'ouro2',bev=.02); gema((0,-.05,.7),.14,lados=6); ornamento((-.16,.62),.24,-.8); ornamento((.16,.62),.24,.8)
    elif m=='solar':
        torno([(.24,-.04),(.30,-.04),(.30,.04),(.24,.04),(.24,-.04)],'ouro',centro=(0,0,z),eixo='y',tampas=False); esfera((0,0,z),.17,'gema')
        for i in range(12): a=2*pi*i/12; h=.24 if i%2==0 else .15; u=V((sin(a),0,cos(a))); w=V((cos(a),0,-sin(a)))*.045; c=V((0,0,z))+u*.28; lamina([(p.x,p.z) for p in(c-w,c+u*h)],[(p.x,p.z) for p in(c+w,c+u*h*1.001)],.03,'ouro')
    elif m=='vazio':
        ponta((0,0,.5),(0,0,1.22),.13)
        for i in range(6): a=i/6*2*pi; ponta((.10*cos(a),.1*sin(a),.5),(.33*cos(a),.2*sin(a),1.0+.06*(i%2)),.05,'metal')
    elif m=='brasa':
        esfera((0,0,z),.16,'gema'); [lamina([(l*.05,.48),(l*.30,.66),(l*.25,.9),(l*.36,1.16)],[(l*.02,.56),(l*.18,.70),(l*.17,.9),(l*.359,1.16)],.05,'metal') for l in(-1,1)]; ornamento((0,.52),.30,-1.75); ornamento((0,.52),.30,1.75)
    elif m=='torre':
        torno([(.07,-.32),(.2,-.2),(.2,-.12)],'metal2',n=6,centro=(0,0,z),ang=20); torno([(.2,.12),(.22,.2),(.13,.3),(.03,.44)],'metal2',n=6,centro=(0,0,z),ang=20); esfera((0,0,z),.13,'gema')
        for i in range(6): a=2*pi*(i+.5)/6; tubo([(.18*cos(a),.18*sin(a),z-.14),(.18*cos(a),.18*sin(a),z+.14)],.026,'ouro')
    elif m=='lua': ornamento((0,.46),.80); esfera((0,0,.86),.12,'gema')
    elif m=='gelo': ornamento((0,.5),.62); ornamento((0,.5),.42,-1.15); ornamento((0,.5),.42,1.15); torno([(.06,-.08),(.15,0),(.1,.1)],'metal2',n=6,centro=(0,0,.5),ang=20)
    elif m=='espinho':
        esfera((0,0,z),.13,'gema'); [chifre((l*.03,0,.46),(l*.48,0,.55),(l*.10,0,1.14),.07,aneis=1) for l in(-1,1)]; [chifre((l*.03,-.04,.5),(l*.25,-.22,.6),(l*.06,-.1,.98),.035) for l in(-1,1)]
    elif m=='cobra':
        serpente([(.052*(1+.55*min(1,i/6))*sin(i*.9)*1.35,-.052*(1+.55*min(1,i/6))*cos(i*.9)*1.35,lerp(-.36,.56,i/30)) for i in range(31)][:-1]+[(0,.02,.60)],.046,(0,0,1),(0,-1,0),.6)
        ornamento((0,.50),.80); gema((0,-.20,.88),.085,lados=10); torno([(.05,-.05),(.12,0),(.06,.07)],'ouro',centro=(0,0,.50))
    elif m=='asa': ornamento((0,.55),.62); esfera((0,-.05,.72),.13,'gema'); torno([(.05,-.06),(.12,0),(.06,.08)],'ouro',centro=(0,0,.5))
    ornamento((0,-1.16),.2,pi) if m!='rude' else 0

def dobras(qtd,amp,larg=.16):
    """Pregas de tecido irregulares: cristas que nascem finas em cima e abrem para baixo."""
    P=[(R.uniform(-pi,pi),R.uniform(.55,1.25)*amp,R.uniform(.6,1.4)*larg,R.uniform(-.22,.22),R.uniform(0,.35)) for _ in range(qtd)]
    def f(a,u):
        t=0
        for c,h,w,der,ini in P:
            d=(a-c-der*u+pi)%(2*pi)-pi; k=max(0,u-ini)/(1-ini); t+=h*k**.8*math.exp(-(d/(w*(.55+.45*k)))**2)
        return t-amp*.45*u
    return f
def pelagem(pts,normais,comp,mat='pelo',esp=None):
    """Tufos de pelo cônicos e curvos sobre uma superfície."""
    vs=[];fs=[]; esp=esp or (.0105 if T['motivo']=='gelo' else .0078)
    for p,q in zip(pts,normais):
        n=(q+V((R.gauss(0,.33),R.gauss(0,.33),R.gauss(-.35,.33)))).normalized(); L=comp*R.uniform(.55,1.25); u=n.cross(V((.3,.2,1))).normalized(); w=n.cross(u); e=esp*R.uniform(.7,1.3); b=len(vs); cai=V((0,0,-L*.35))
        for t,g in((0,1),(.45,.8),(.8,.42)): vs+=[p+n*L*t+cai*t*t+(u*cos(a)+w*sin(a))*e*g for a in(0,2.1,4.2)]
        vs.append(p+n*L+cai)
        for k in(0,3): fs+=[(b+k+x,b+k+(x+1)%3,b+k+3+(x+1)%3,b+k+3+x) for x in range(3)]
        fs+=[(b+6+x,b+6+(x+1)%3,b+9) for x in range(3)]
    me=bpy.data.meshes.new('pelo'); me.from_pydata([tuple(v) for v in vs],[],fs); o=bpy.data.objects.new('pelo',me); bpy.context.collection.objects.link(o); me.materials.append(M[mat]); me.shade_smooth(); o.parent=RAIZ
def pelo_no_tubo(c,raio,qtd,comp,ref=None):     # c: caminho; cobre em volta dele
    c=[V(p) for p in c]; P=[];Q=[]
    for _ in range(qtd):
        i=R.randrange(len(c)-1); p=c[i].lerp(c[i+1],R.random()); d=(c[i+1]-c[i]).normalized(); u=d.orthogonal().normalized(); w=d.cross(u); a=R.uniform(0,2*pi); n=u*cos(a)+w*sin(a); P.append(p+n*raio); Q.append(n)
    tubo(c,raio,'pelo'); pelagem(P,Q,comp)
def cinta(pts,larg,mat='couro',esp=.022,fora=None):
    """Tira chata (correia) ao longo de um caminho; 'fora' dá a normal da superfície em cada ponto."""
    pts=[V(p) for p in pts]; S=[]
    for i,p in enumerate(pts):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized(); n=(fora(p) if fora else V((p.x,p.y,0))).normalized(); w=d.cross(n).normalized(); S.append([p+w*larg*x+n*esp*y for x,y in((-.5,0),(-.46,1),(0,1.25),(.46,1),(.5,0))])
    loft(S,mat,fechado=False,solido=.008,ang=50)

# ---------------- elmos, coroas e capuzes ----------------
def dome(rx,ry,z0,z1,mat,corte=None,n=56,h=24,bico=0,fn=None,**k):
    """Casca de cabeça: a=0 é a frente (-y). corte(a,u) devolve True onde fica aberto."""
    vs=[];fs=[]
    for i in range(h+1):
        u=i/h; f=u*pi/2; r=cos(f)**.62 if u<1 else .001; z=lerp(z0,z1,sin(f))
        for j in range(n): a=2*pi*j/n; p=V((rx*r*sin(a),-ry*r*cos(a)*(1+bico*max(0,cos(a))**8*(1-u)),z)); vs.append(fn(p,a,u) if fn else p)
    for i in range(h):
        for j in range(n):
            a=(2*pi*(j+.5)/n+pi)%(2*pi)-pi
            if corte and corte(a,(i+.5)/h): continue
            fs.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
    return obj('dome',vs,fs,mat,**k)
def saia(z0,z1,r0,r1,mat,n=56,frente=0,achat=.95,**k):
    S=[[V((lerp(r0,r1,u)*sin(a),-lerp(r0,r1,u)*achat*cos(a),lerp(z0,z1,u)-.10*frente*max(0,cos(a))**3*u)) for a in (2*pi*j/n for j in range(n))] for u in (0,.3,.7,1)]
    return loft(S,mat,tampas=False,solido=.035,**k)
def helm(m):
    rx,ry=.50,.60; n,h=200,90; torre=m=='torre'
    def ponto(a,z,k=1.):
        if torre: q=1+.03*max(0,cos(a))**6; r=lerp(1.0,.93,(z+.62)/1.1) if z<.42 else .93
        elif z<.05: t=(.05-z)/.67; q=1+.07*max(0,cos(a))**8; r=1-.05*sin(t*pi)+.02*t
        else: t=min(1,(z-.05)/.62); r=max(.001,1-t**2.15)**.5; q=1+.07*max(0,cos(a))**8*(1-t)
        return V((rx*k*r*q*sin(a),-ry*k*r*q*cos(a),z))
    def abre(z):                                 # meia largura angular da abertura
        if torre: return .95 if .0<z<.075 else (.05 if -.40<z<.0 else 0)
        if m=='rude': return .72*max(0,1-max(0,(z+.12)/.20)**2.5)**.5 if z<.08 else 0
        olho=.88*max(0,1-abs((z-.005)/.115)**2.4)**.5 if abs(z-.005)<.115 else 0; return max(olho,(.075+.17*max(0,(-z-.12))**.8) if z<.0 else 0)
    topo=.48 if torre else .669; zs=[lerp(-.62,topo,(i/h)) if torre else (-.62+.67*(i/h*1.9) if i/h<1/1.9 else .05+.619*sin((i/h*1.9-1)/.9*pi/2)) for i in range(h+1)]; vs=[ponto(2*pi*j/n,z) for z in zs for j in range(n)]; fs=[]
    for i in range(h):
        for j in range(n):
            a=(2*pi*(j+.5)/n+pi)%(2*pi)-pi
            if abs(a)<abre((zs[i]+zs[i+1])/2): continue
            fs.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
    if torre: fs.append(tuple(range(h*n,h*n+n)))
    obj('casco',vs,fs,'metal',solido=.035,ang=50)
    dentro=[[ponto(2*pi*j/60,z,.90) for j in range(60)] for z in [lerp(-.60,topo*.92,i/20) for i in range(21)]]; loft(dentro,'escuro')
    F='metal2' if m=='rude' else 'ouro'
    if torre:
        for z in(.115,-.04): tubo([ponto(lerp(-1.25,1.25,i/40),z,1.03) for i in range(41)],.026,F)
        tubo([ponto(0,z,1.05) for z in(-.60,-.3,-.05)],.03,F); [esfera(ponto(l*(.25+.16*k),-.24-.10*q,1.02),.02,'escuro',n=8) for l in(-1,1) for k in range(3) for q in range(3)]
        tubo([ponto(2*pi*i/60,.40,1.02) for i in range(61)],.032,F)
    else:
        lado=[(abre(z),z) for z in(lerp(-.62,.118 if m!='rude' else .0795,i/160) for i in range(161)) if abre(z)>0]; C=[ponto(-a,z,1.025) for a,z in lado]+[ponto(a,z,1.025) for a,z in reversed(lado)]; tubo(C,.024 if m!='rude' else .03,F,n=10)
        if m!='rude':
            for l in(-1,1): tubo([ponto(l*(1.0+.12*sin(i/14*pi)),lerp(-.56,.20,i/14),1.015) for i in range(15)],.012,F,n=8)
        ar=[ponto(0,z,1.0) for z in(lerp(.13,.662,sin(i/24*pi/2)) for i in range(25))]+[ponto(pi,z,1.0) for z in(lerp(.662,.0,(i/24)**2) for i in range(1,25))]; tubo(ar,.03,F)
        if m!='rude':                            # crista gravada
            for l in(-1,1): S=[[ponto(l*w/max(.12,(ponto(pi/2,z).x/rx)),z,1.018) for w in(.06,.14,.22)] for z in(lerp(.14,.60,i/16) for i in range(17))]; loft(S,'ouro2',fechado=False,solido=.02,ang=60)
        if m!='rude': loft([[ponto(a,z,1.02) for a in(lerp(-1.1,1.1,j/40) for j in range(41))] for z in(.135,.20,.255)],'gravado',fechado=False,solido=.03,ang=50)
        tubo([ponto(lerp(-pi,pi,i/60),.28,1.02) for i in range(61)],.018,F) if m!='rude' else 0
    for l in(-1,1):
        rebites([ponto(l*a,-.52,1.02) for a in(.55,.85,1.15,1.45,1.8)],.020,F); esfera(ponto(l*pi/2,.02,1.02),.055,F,(.6,1,1))
        if m not in('rude','sobrio','torre'): esfera((l*.17,-.505,.005),.036,'runa',(1.5,.5,.42))
    if torre and T.get('runas'): [esfera((l*.19,-.56,.037),.03,'runa',(1.6,.5,.5)) for l in(-1,1)]
    if m=='rude': tubo([ponto(0,.10,1.03),ponto(0,-.10,1.06),ponto(0,-.30,1.05)],[.05,.045,.05],'metal2')
    for i in range(1 if m=='rude' else 3):       # guarda-nuca em lâminas
        z0=-.53-.085*i; r=.53+.055*i; loft([[V(((r+d)*sin(a),-(r+d)*1.17*cos(a),z0+dz-.10*max(0,cos(a))**3)) for a in(2*pi*j/90 for j in range(90))] for d,dz in((-.02,.04),(.02,-.02),(.085,-.11))],'metal' if i%2 else 'metal2',tampas=False,solido=.026,ang=50)
        if i==2: tubo([V(((r+.09)*sin(a),-(r+.09)*1.17*cos(a),z0-.115-.10*max(0,cos(a))**3)) for a in(2*pi*j/90 for j in range(91))],.017,F)
    if m=='sobrio': tubo([(0,-.5,.55),(0,-.2,.80),(0,.3,.76),(0,.6,.4)],[.03,.09,.09,.03],'pano')
    elif m=='runico': ornamento((0,.02),.5,0,-.70); [ornamento((l*.5,.12),.42,l*.55) for l in(-1,1)]
    elif m=='solar': ornamento((0,.10),.85,0,-.60); [ornamento((l*.5,.05),.4,l*1.1,-.05) for l in(-1,1)]
    elif m=='vazio': ornamento((0,.45),.62,0,-.2); [ornamento((l*.45,.2),.62,l*.75) for l in(-1,1)]
    elif m=='brasa': [chifre((l*.46,0,.12),(l*1.02,-.1,.18),(l*.80,-.1,1.02),.15,'metal2',aneis=1) for l in(-1,1)]; ornamento((0,.14),.42,0,-.66)
    elif m=='torre':
        for i in range(10): a=2*pi*(i+.5)/10; placa([(-.09,0),(-.09,.24),(.09,.24),(.09,0)],.08,'metal2').location=(.42*sin(a),-.51*cos(a),.44)
        gema((0,-.66,.24),.09); placa([(-.12,.24),(0,.36),(.12,.24),(0,.12)],.05,'ouro2',y=-.60)
    elif m=='lua': ornamento((0,.2),.9,0,-.52)
    elif m=='gelo': ornamento((0,.42),.6,0,-.3); [ornamento((l*.42,.30),.55,l*.7) for l in(-1,1)]
    elif m=='espinho': [chifre((l*.44,0,.2),(l*1.1,0,.55),(l*.42,-.2,1.0),.13,aneis=1) for l in(-1,1)]; [chifre((l*.5,-.2,-.3),(l*.95,-.5,-.35),(l*.6,-.8,-.12),.08) for l in(-1,1)]
    elif m=='asa': [ornamento((l*.52,.0),.72,l*.35) for l in(-1,1)]; ornamento((0,.2),.35,0,-.68)
def crown(m):
    n=60; r=.70; ac=.86; H=.20; pr=lambda a,z,k=1:V((r*k*sin(a),-r*ac*k*cos(a),z))
    base='metal' if m=='rude' else 'gravado' if m in('gelo','vazio','brasa','torre') else 'ouro2'
    loft([[pr(2*pi*j/n,z,k) for j in range(n)] for z,k in((-.46,1),(-.46+.08,1.03),(-.10,1.03),(-.06,1.06))],base,tampas=False,solido=.05)
    for z in(-.45,-.09): tubo([pr(2*pi*j/48,z,1.05) for j in range(49)],.035,'ouro' if m!='rude' else 'metal2')
    q=dict(rude=6,sobrio=8,torre=8).get(m,10)
    for i in range(q):
        a=2*pi*i/q; g=i%2==0; h=(.62 if g else .40)*(1.25 if i==0 else 1); c=pr(a,-.08,1.05); e=bpy.data.objects.new('p',None); bpy.context.collection.objects.link(e); e.parent=RAIZ; e.location=c; e.rotation_euler=(.10*cos(a)*0,0,a); p=None
        if m=='gelo' or m=='vazio': ps=[ponta((0,0,-.03),(0,0,h*1.05),.085,'gema' if g or m=='gelo' else 'metal'),ponta((.09,0,-.03),(.15,0,h*.5),.05)]
        elif m=='espinho': ps=[chifre((0,0,-.05),(.10*(-1)**i,-.22,h*.4),(0,.04,h*1.1),.075)]
        elif m=='torre': ps=[placa([(-.16,-.05),(-.16,h*.75),(-.06,h*.75),(-.06,h*.55),(.06,h*.55),(.06,h*.75),(.16,h*.75),(.16,-.05)],.07,'metal2')]
        elif m=='rude': ps=[placa([(-.17,-.05),(-.02,h*.62),(.16,-.05)],.05,'metal2')]
        elif m=='brasa': ps=[lamina([(-.12,-.04),(-.15,h*.35),(-.02,h*.7),(.06,h*1.1)],[(.12,-.04),(.10,h*.35),(.08,h*.65),(.061,h*1.1)],.045,'metal2')]
        elif m=='lua' and g: ps=[]; ornamento((c.x,c.y,-.05),.52); 
        elif m=='asa' and i in(0,2,8): ps=[]; ornamento((c.x,c.y-.03,-.05),.62 if i==0 else .5)
        else: ps=[lamina([(-.11,-.04),(-.05,h*.28),(-.10,h*.42),(0,h)],[(.11,-.04),(.05,h*.28),(.10,h*.42),(.001,h)],.05,base)]
        for p in ps: p.parent=e
        if m!='rude' and cos(a)>-.2: gm=gema((0,0,0),.095 if i==0 else .06,lados=8); gm.parent=e; gm.location=(0,-.03,-.19)
def hood(m):
    simples=m=='rude'; felpa=m in('espinho','rude'); rasgo=.13 if m in('rude','espinho','vazio','brasa') else 0; fd=dobras(16,.075,.14)
    corte=lambda a,u:abs(a)<.80*(1-(u/.60)**2.2)**.5 if u<.60 else False
    def fn(p,a,u):
        cai=1-u; tr=max(0,-cos(a)); k=1+.8*fd(a,cai)*(1-.85*max(0,cos(a))**6)*min(1,(1-u)*4)+.035*sin(u*19+2.2*sin(a*2))*(abs(sin(a))**2)*(1-u)*1.2
        q=V((p.x*k,p.y*k,p.z)); f=max(0,cos(a))**4; q.y-=.16*f*u*(1-u)*2.4; q.z+=.05*f*u; q.y+=.42*tr*u*(1-u)*2; q.z-=.12*tr*u*u; return q
    dome(.58,.62,-.42,.80,'pano',corte,n=260,h=90,fn=fn,solido=.035,ang=80); dome(.50,.53,-.42,.70,'escuro')
    def boca(k,dy):
        L=[]
        for i in range(81):
            t=lerp(-1,1,i/80); a=t*.80; u=.60*(1-min(1,abs(t))**2)**(1/2.2); f=u*pi/2; r=cos(f)**.62; L.append(fn(V((.58*r*sin(a),-.62*r*cos(a),lerp(-.42,.80,sin(f)))),a,u)*k+V((0,dy,0)))
        return L
    B=boca(1.0,-.012); C=[p+(p-V((0,p.y,-.05))).normalized()*.075+V((0,.055,0)) for p in B]
    tubo(B,.030,'couro' if simples else 'ouro' if not felpa else 'couro')
    if not simples: loft([[p+V((0,-.012,0)),p.lerp(q,.5)+V((0,-.022,0)),q+V((0,-.008,0))] for p,q in zip(B,C)],'ouro2',fechado=False,solido=.014,ang=70)
    def manto(z0,z1,r0,r1,mat,f,galao,prof=.80):
        S=[]
        for i in range(26):
            u=i/25; s=[]
            for q in range(260): a=2*pi*q/260; k=1+f(a,u); g=lerp(r0,r1,u**.75)*k; s.append(V((g*sin(a),-g*prof*cos(a),lerp(z0,z1,u**1.25)-.14*u*max(0,cos(a))**2-(rasgo*(.5+.5*sin(a*23+3*sin(a*5))) if i==25 else 0))))
            S.append(s)
        loft(S,mat,tampas=False,solido=.026,ang=80)
        if galao: loft([[p+V((p.x,p.y,.4)).normalized()*.015 for p in s+[s[0]]] for s in S[21:]],'ouro2',fechado=False,solido=.013,ang=70)
        return S
    pregas=dobras(17,.15,.13); manto(-.30,-.98,.50,.96,'pano',pregas,not rasgo); manto(-.24,-.60,.55,.93,'pano2' if not simples else 'couro',pregas,not simples and not rasgo)
    if felpa:                                     # gola de pele
        P=[];Q=[]
        for _ in range(11000): a=R.uniform(-pi,pi); u=R.random(); v=.62*u; g=lerp(.55,.93,v**.75)*1.02+.01; P.append(V((g*sin(a),-g*.80*cos(a),-.24-.36*v**1.25-.14*v*max(0,cos(a))**2))); Q.append(V((sin(a),-cos(a),.45-.5*u)))
        pelagem(P,Q,.13)
    fora=lambda p:V((0,-1,.25))
    for l in(-1,1): cinta([(l*.52,-.44,-.35),(l*.29,-.67,-.46),(l*.08,-.76,-.54)],.085,fora=fora); rebites([(l*.41,-.59,-.39),(l*.205,-.745,-.475)],.02,'metal2' if simples else 'ouro')
    placa([(-.12,-.54),(-.07,-.43),(.07,-.43),(.12,-.54),(.07,-.65),(-.07,-.65)],.05,'metal2' if simples else 'ouro2',y=-.80); gema((0,-.83,-.54),.062) if not simples else esfera((0,-.83,-.54),.035,'metal2')
    if m not in('rude','sobrio'):
        ornamento((0,.42),.30 if m!='cobra' else .38,0,-.64)
        if T.get('runas'): [tubo([(l*(.085+.05*k),-.50,-.055+.016*k) for k in(0,1,2,3)],[.004,.017,.013,.001],'runa') for l in(-1,1)]
        if m!='asa': [ornamento((l*.70,-.50),.40,l*.6) for l in(-1,1)]

# ---------------- peitorais ----------------
def corpo(z,k=1,quilha=0):                      # cintura -> ombros
    P=[(-.86,.47,.33),(-.62,.41,.29),(-.42,.42,.30),(-.1,.52,.36),(.18,.58,.38),(.40,.55,.33),(.56,.40,.26),(.66,.24,.22)]
    for (a,ra,da),(b,rb,db) in zip(P,P[1:]):
        if z<=b: t=max(0,(z-a)/(b-a)); t=t*t*(3-2*t); return lerp(ra,rb,t)*k,lerp(da,db,t)*k
    return P[-1][1]*k,P[-1][2]*k
def tronco(z0,z1,mat,k=1,passos=18,quilha=0,onda=0,n=72,fn=None,**kw):
    S=[]
    for i in range(passos+1):
        z=lerp(z0,z1,i/passos); w,d=corpo(z,k); s=[]
        for j in range(n):
            a=2*pi*j/n; c=max(0,cos(a)); q=1+quilha*c**10+onda*sin(a*11+z*3); x=w*math.copysign(abs(sin(a))**.86,sin(a)); s.append(V((x*q,-d*math.copysign(abs(cos(a))**.8,cos(a))*q,z+(fn(a) if fn else 0))))
        S.append(s)
    return loft(S,mat,tampas=False,solido=.03,**kw)
def ombreira(l,z,camadas,mat,r=.27,aba=.85,friso=True,abre=.6):
    for i in range(camadas):
        k=1-.10*i; cx=l*(.60+.075*i); cz=z-.135*i; S=[]
        for a in range(9):
            f=lerp(.10,aba,a/8); S.append([V((cx+l*r*k*sin(f*pi/2)*cos(t)*1.12+l*.02,-r*k*sin(f*pi/2)*sin(t)*1.18,cz+r*k*cos(f*pi/2)*(1.0 if i==0 else .75))) for t in(lerp(-pi*abre,pi*abre,j/28) for j in range(29))])
        loft(S,mat,fechado=False,solido=.03,ang=60)
        if friso: tubo(S[-1],.016,'ouro',n=8)
def gola(mat,r=.27):
    torno([(r+.03,-.10),(r-.02,-.02),(r+.03,.06),(r+.055,.07)],mat,centro=(0,0,.60),achat=.92,tampas=False,solido=.03); torno([(.001,0),(r,0)],'escuro',centro=(0,0,.585),achat=.92,tampas=False); tubo([((r+.055)*sin(a),-(r+.055)*.92*cos(a),.67) for a in(2*pi*j/50 for j in range(51))],.018,'ouro' if T['motivo']!='rude' else mat,n=8)
def mangas(mat):
    for l in(-1,1): tubo([(l*.44,0,.36),(l*.66,-.02,.20),(l*.76,-.04,-.10)],[.20,.185,.17],mat,n=28); tubo([(l*.755,-.04,-.085),(l*.77,-.04,-.13)],[.15,.15],'escuro',n=28)
def plate(m):
    simples=m=='rude'; F='metal2' if simples else 'ouro'; mangas('couro')
    tronco(-.66,.02,'metal2',.97,quilha=.05,ang=50)
    for i in range(4): tronco(-.66+.15*i,-.50+.15*i,"gravado" if i%2 and not simples else "metal2",1.045-.012*i,passos=3,quilha=.10,fn=lambda a:.07*max(0,cos(a))**3,ang=50)
    bico=lambda a:0
    S=[]                                          # placa do peito, com borda em V
    for i in range(15):
        u=i/14; s=[]
        for j in range(72):
            a=2*pi*j/72; f=max(0,cos(a)); z=lerp(-.12-.16*f**4,.55,u); w,d=corpo(z,1.09); pe=.075*math.exp(-((abs(math.sin(a))-.42)/.25)**2)*math.exp(-((z-.22)/.24)**2)*(cos(a)>0); q=1+pe+.05*f**14; s.append(V((w*q*math.copysign(abs(sin(a))**.86,sin(a)),-d*q*math.copysign(abs(cos(a))**.8,cos(a)),z)))
        S.append(s)
    loft(S,'metal',tampas=False,solido=.035,ang=50); tubo(S[0]+[S[0][0]],.024,F,n=8); tubo([s[0]+V((0,-.012,0)) for s in S],.017,F,n=8)
    if not simples:
        for l in(-1,1):
            tubo([s[l*(4+int(i*.45))%72]+V((0,-.012,0)) for i,s in enumerate(S)][1:],.015,'ouro',n=8); tubo([s[l*(8+i%2*0)%72]+V((0,-.012,0)) for i,s in enumerate(S)][4:],.012,'ouro',n=8)
            rebites([S[1][l*k%72]+V((0,-.03,.035)) for k in(3,6,9,12)],.02)
    for i in range(9 if not simples else 0):      # escarcelas
        a=lerp(-1.6,1.6,i/8); w,d=corpo(-.70,1.10); e=placa([(-.10,.04),(.10,.04),(.115,-.20),(0,-.30-.05*(i%2)),(-.115,-.20)],.035,'metal' if i%2 else 'metal2'); e.location=(w*sin(a),-d*cos(a),-.66); e.rotation_euler=(-.18*cos(a),0,a); rebites([(w*1.08*sin(a),-d*1.16*cos(a),-.74)],.022)
    tubo([V((corpo(-.66,1.13)[0]*sin(a),-corpo(-.66,1.13)[1]*cos(a)*1.02,-.64)) for a in(2*pi*j/60 for j in range(61))],.042,'couro'); placa([(-.10,-.73),(-.10,-.55),(.10,-.55),(.10,-.73)],.06,F,y=-.40)
    gola('metal2'); n=1 if simples else 3; [ombreira(l,.40,n,'metal',.31 if m!='torre' else .35,aba=.95,friso=not simples) for l in(-1,1)]
    for l in(-1,1): tubo([(l*.27,-.12,.60),(l*.31,-.36,.40),(l*.31,-.43,.20)],.034,'couro'); placa([(l*.31-.045,.24),(l*.31-.045,.34),(l*.31+.045,.34),(l*.31+.045,.24)],.04,F,y=-.44)
    if simples: rebites([(x,-.44,z) for x in(-.16,.16) for z in(-.02,.12)],.024,'metal2'); return
    placa([(0,.36),(.15,.14),(0,-.16),(-.15,.14)],.07,'ouro2',y=-.485); gema((0,-.53,.12),.10)
    if m!='sobrio':
        [ornamento((l*.72,.58),dict(asa=.66,gelo=.55,lua=.46,torre=.42).get(m,.52),l*(.42 if m!='torre' else .1)) for l in(-1,1)]; runas((0,-.50),(0,-.24),2,.12,.44)
        ornamento((0,.24),.28 if m not in('gelo','vazio') else .22,0,-.48)
def leather(m):
    simples=m=='rude'; F='metal2' if simples else 'ouro'; felpa=m in('rude','espinho'); mangas('pano'); tronco(-.70,.56,'couro',.98,quilha=.03,ang=60)
    sup=lambda a,z,k:V(((corpo(z,k)[0])*math.copysign(abs(sin(a))**.86,sin(a)),-(corpo(z,k)[1])*math.copysign(abs(cos(a))**.8,cos(a)),z))
    if simples:                                   # tiras largas costuradas
        for i in range(4): tronco(-.62+.26*i,-.38+.26*i,'couro',1.035+.008*i,passos=3,ang=60)
        for x in(-.05,.05): rebites([sup(x*3,z,1.09) for z in(-.5,-.24,.02,.28)],.022,F)
    else:                                         # escamas sobrepostas, com rebite
        for li in range(11):
            z=-.62+.105*li; n=30
            for q in range(n):
                a=2*pi*(q+.5*(li%2))/n
                if cos(a)<-.25: continue
                w=pi/n*1.12; S=[[sup(a+w*x*(1 if t<.72 else (1-(t-.72)*2.1)),z+.10-.175*t-(.02*(1-x*x) if t==1 else 0),1.035+.055*t+.012*(1-x*x)) for x in(-1,-.5,0,.5,1)] for t in(0,.4,.72,1)]
                loft(S,'couro',fechado=False,solido=.013,ang=60); esfera(sup(a,z+.055,1.085),.0095,F,n=6)
    for i in range(13):                           # tiras da saia, em duas camadas
        for cam in(1,0):
            a=lerp(-1.95,1.95,(i+.5*cam)/12); w,d=corpo(-.70,1.06+.05*(1-cam)); c=V((w*sin(a),-d*cos(a),-.64)); S=[[c+V((cos(a)*x+sin(a)*(.02+.10*u),sin(a)*x-cos(a)*(.02+.10*u),-(.34+.09*cam)*u-(.045*(1-abs(x)/.075) if u==1 else 0))) for x in(-.075,-.037,0,.037,.075)] for u in(0,.33,.66,1)]; loft(S,'couro' if not cam else 'pano2',fechado=False,solido=.02,ang=60)
            if not cam: rebites([c+V((sin(a)*(.055+.10*u),-cos(a)*(.055+.10*u),-.34*u)) for u in(.45,.72)],.017,F); (placa([(-.05,-.05),(0,.03),(.05,-.05),(0,-.11)],.02,'ouro2') if not simples else V((0,0,0))) if False else None
    volta=lambda z,k:[sup(2*pi*q/80,z,k) for q in range(81)]
    for z,la in((-.60,.13),(-.27,.085)):
        cinta(volta(z,1.13),la); placa([(-.085,z-.075),(-.085,z+.075),(.085,z+.075),(.085,z-.075)],.04,'ouro2' if not simples else F,y=-corpo(z,1.20)[1]); placa([(-.045,z-.035),(-.045,z+.035),(.045,z+.035),(.045,z-.035)],.05,'escuro',y=-corpo(z,1.20)[1]-.004); placa([(-.012,z-.05),(-.012,z+.05),(.012,z+.05),(.012,z-.05)],.06,F,y=-corpo(z,1.20)[1]-.01)
    for l in((1,) if m in('rude','sobrio') else (1,-1)):
        X=[]
        for q in range(21): u=q/20; X.append(sup(l*lerp(-.85,.80,u),lerp(.52,-.24,u),1.13))
        cinta(X,.085); rebites([p+V((0,-.03,0)) for p in X[3:19:3]],.015,F)
    gola('couro'); [ombreira(l,.40,2 if simples else 3,'couro',.29,aba=.95,friso=not simples) for l in(-1,1)]
    if not simples: [rebites([(l*(.60+.075*i+.29*(1-.1*i)*1.05*sin(.95*pi/2)*cos(t)*.93),-.29*(1-.1*i)*sin(t)*1.12-.012,.40-.135*i+.07) for t in(.35,.8,1.25)],.014,F) for l in(-1,1) for i in range(3)]
    if felpa:
        P=[];Q=[]
        for _ in range(9500): a=R.uniform(-pi,pi); u=R.random(); g=lerp(.26,.50,u); P.append(V((g*1.08*sin(a),-g*.74*cos(a),lerp(.70,.47,u)))); Q.append(V((sin(a),-cos(a),.6-.6*u)))
        pelagem(P,Q,.13)
    if m not in('rude','sobrio'):
        placa([(0,.27),(.11,.12),(0,-.05),(-.11,.12)],.06,'ouro2',y=-.475); gema((0,-.515,.11),.075); [ornamento((l*.70,.56 if m!='cobra' else .47),.44,l*.5) for l in(-1,1)]; ornamento((0,.18),.24,0,-.48) if m!='cobra' else 0
        if m=='cobra': serpente([(-.20,-.52,-.16),(-.40,-.48,.10),(-.47,-.36,.42),(-.40,-.02,.70),(-.05,.26,.78),(.36,.06,.72),(.47,-.32,.46),(.30,-.55,.26),(.10,-.62,.30)],.072,(-.45,-.85,.0),(0,-.1,1),1.7)

def robe(m):
    simples=m=='rude'; frio=m=='gelo'; rasgo=.16 if m in('rude','vazio','brasa','espinho') else 0; N=300
    def medida(z):
        K=[(.62,.20,.18),(.52,.36,.25),(.38,.47,.29),(.15,.45,.31),(-.28,.36,.27),(-.60,.45,.33),(-1.05,.60,.44),(-1.55,.76,.56)]
        for (a,ra,da),(b,rb,db) in zip(K,K[1:]):
            if z>=b: t=min(1,max(0,(a-z)/(a-b))); t=t*t*(3-2*t) if a>-.3 else t; return lerp(ra,rb,t),lerp(da,db,t)
        return K[-1][1:]
    def tecido(z0,z1,k,mat,f,abre=None,nz=44,barra=0):
        S=[]
        for i in range(nz+1):
            u=i/nz; z=lerp(z0,z1,u); w,d=medida(z); ab=abre(z) if abre else 0; s=[]
            for q in range(N):
                a=lerp(ab,2*pi-ab,q/(N-1)) if abre else 2*pi*q/N; g=max(0,(-.05-z)/1.4)**.8; r=k+f(a,g) + .010*sin(a*23+z*9); x=(w*r)*sin(a); y=-(d*r)*cos(a); s.append(V((x,y,z-(barra*(.5+.5*sin(a*31+2*sin(a*7)))*(u>.97))-.05*g*max(0,cos(a)))))
            S.append(s)
        loft(S,mat,fechado=not abre,tampas=False,solido=.022,ang=80); return S
    def galao(S,cols,mat='ouro2',fora=.016):     # fita bordada acompanhando a borda
        def p(s,q): c=V((0,0,s[q].z)); n=(s[q]-c); n.z=0; return s[q]+n.normalized()*fora
        loft([[p(s,q) for q in cols] for s in S],mat,fechado=False,solido=.014,ang=60)
    def barrado(S,linhas,mat='ouro2',fora=.016):
        loft([[s[q]+V((s[q].x,s[q].y,0)).normalized()*fora for q in range(len(s))] for s in S[linhas:]],mat,fechado=False,solido=.014,ang=60)
    tecido(.52,-1.50,.95,'pano2',dobras(15,.10,.13),barra=rasgo*.6)                 # túnica de baixo
    ab=lambda z:.16+.40*max(0,(-.30-z)/1.2)**.8+.16*max(0,(z-.05)/.5); C=tecido(.56,-1.40,1.07,'pano',dobras(19,.20,.12),ab,barra=rasgo)
    if not simples:
        galao(C,range(0,13)); galao(C,range(N-13,N))
        if not rasgo and not frio: barrado(C,40)
    # mangas em sino, com a boca aberta caindo
    for l in(-1,1):
        f=dobras(8,.26,.26); S=[]; c0,c1,c2=V((l*.42,.02,.38)),V((l*.76,.03,.02)),V((l*.80,-.20,-.52))
        for i in range(31):
            u=i/30; c=c0*(1-u)**2+c1*2*u*(1-u)+c2*u*u; r=lerp(.175,.15,min(1,u*2)) if u<.5 else lerp(.15,.29,((u-.5)*2)**1.4); d=((c1-c0)*(1-u)+(c2-c1)*u).normalized(); a1=d.cross(V((0,1,0))).normalized(); a2=d.cross(a1); s=[]
            for q in range(90): a=2*pi*q/90; g=r*(1+f(a-pi,u)); p=c+a1*g*cos(a)*.86+a2*g*sin(a); p.z-=.22*max(0,(u-.5)*2)**2*(.5+.5*sin(a*1))+rasgo*.5*(i==30)*(.5+.5*sin(a*13)); s.append(p)
            S.append(s)
        loft(S,'pano',tampas=False,solido=.02,ang=80); loft([[c2.lerp(p,.92)+V((0,.02,.03)) for p in S[-3]],[V((l*.79,-.13,-.36))+(p-c2)*.4 for p in S[-3]]],'escuro',ang=80)
        if frio: pelo_no_tubo(S[-1]+[S[-1][0]],.035,1200,.10)
        elif not simples and not rasgo: loft([[p+(p-c2).normalized()*.012 for p in s] for s in S[26:]],'ouro2',tampas=False,solido=.012,ang=60)
    # romeira sobre os ombros
    def romeira(z0,z1,r1,mat,f,frente=.10):
        S=[]
        for i in range(20):
            u=i/19; s=[]
            for q in range(200): a=2*pi*q/200; k=1+f(a,u)*.9; s.append(V((lerp(.20,r1,u**.75)*k*sin(a),-lerp(.18,r1*.62,u**.75)*k*cos(a),lerp(z0,z1,u**1.7)-frente*u*max(0,cos(a))**2-(rasgo*.6*(.5+.5*sin(a*29)) if i==19 else 0))))
            S.append(s)
        loft(S,mat,tampas=False,solido=.024,ang=80); return S
    H=romeira(.63,.08,.70,'pano',dobras(12,.15,.16)) if not simples else romeira(.62,.22,.60,'pano',dobras(9,.10,.22))
    if not simples and not rasgo: loft([[p+V((p.x,p.y,0)).normalized()*.014 for p in s+[s[0]]] for s in H[16:]],'ouro2',fechado=False,solido=.012,ang=60)
    if frio:                                      # gola e ombros de pele
        P=[];Q=[]
        for _ in range(8500):
            a=R.uniform(-pi,pi); u=R.random()**.8*.56; q=V((lerp(.20,.70,u**.75)*sin(a),-lerp(.18,.434,u**.75)*cos(a),lerp(.65,.08,u**1.7)-.10*u*max(0,cos(a))**2))
            P.append(q); Q.append(V((sin(a)*.75,-cos(a)*.75,.75-.7*u)))
        pelagem(P,Q,.15); pelo_no_tubo([(.21*sin(a),-.19*cos(a),.68-.07*max(0,cos(a))) for a in(2*pi*q/40 for q in range(41))],.075,2200,.12)
        barra=[p+V((0,0,.0)) for p in C[-1][::3]]; pelo_no_tubo(barra,.035,3400,.10)
    else:
        G=[[V((lerp(.21,.33,u)*sin(a),-lerp(.19,.27,u)*cos(a),lerp(.58,.90,u)-.30*u*max(0,cos(a))**2)) for a in(lerp(.30,2*pi-.30,q/60) for q in range(61))] for u in(0,.25,.5,.75,1)]
        loft(G,'pano',fechado=False,solido=.026,ang=75); torno([(.001,0),(.22,0)],'escuro',centro=(0,0,.585),achat=.9,tampas=False)
        if not simples: loft([[p+V((p.x,p.y,0)).normalized()*.02 for p in s] for s in G[3:]],'ouro2',fechado=False,solido=.012,ang=60)
        else: tubo([(.24*sin(a),-.24*cos(a),.64) for a in(2*pi*q/30 for q in range(31))],.05,'pano')
    # cinto, fivela e pontas
    anel=lambda z,k,a:V((medida(z)[0]*k*sin(a),-medida(z)[1]*k*cos(a),z))
    if simples: [tubo([anel(-.28+dz,1.16,2*pi*q/60) for q in range(61)],.024,'madeira',n=8) for dz in(0,.045)]; tubo([(.06,-.34,-.28),(.09,-.40,-.55),(.07,-.42,-.80)],.022,'madeira'); return
    loft([[anel(-.28+dz,k,2*pi*q/90) for q in range(90)] for dz,k in((-.085,1.15),(-.07,1.19),(.07,1.19),(.085,1.15))],'couro',tampas=False,solido=.02,ang=60)
    for dz in(-.09,.09): tubo([anel(-.28+dz,1.18,2*pi*q/90) for q in range(91)],.013,'ouro',n=8)
    S=[[V((x*(1+.10*u),-.375-.16*u-.012*sin(x*40+u*3),lerp(-.34,-1.18,u)-(.10*(1-abs(x)/.13) if u==1 else 0))) for x in(lerp(-.13,.13,q/16) for q in range(17))] for u in(k/16 for k in range(17))]; loft(S,'pano',fechado=False,solido=.018,ang=75)
    for q in((0,1,2),(14,15,16)): loft([[s[k]+V((0,-.014,0)) for k in q] for s in S],'ouro2',fechado=False,solido=.012)
    runas((0,-1.00),(0,-.55),3,.13,.50)
    placa([(-.13,-.28),(-.08,-.17),(.08,-.17),(.13,-.28),(.08,-.39),(-.08,-.39)],.06,'ouro2',y=-.375); gema((0,-.42,-.28),.065)
    placa([(0,.36),(.09,.24),(0,.10),(-.09,.24)],.05,'ouro2',y=-.36 if not frio else -.46); gema((0,-.40 if not frio else -.50,.23),.055)
    if frio:
        for l in(-1,1):                           # ombreira gravada sob a pele, com poucos cristais
            for i in range(2): ombreira(l*1.0,.42-.10*i,1,'gravado',.20,aba=.9)
            for a,h in((.25,.30),(.6,.38),(.95,.26)): ponta((l*(.62+.10*a),-.04,.48-.05*a),(l*(.62+.10*a+h*sin(a)),-.08,.48-.05*a+h*cos(a)),.045)
            tubo([(l*.10,-.45,.22),(l*.05,-.49,.13),(0,-.50,.14)],.012,'ouro',n=8)
    elif m!='sobrio': [ornamento((l*.56,.40),dict(asa=.50,lua=.44).get(m,.46),l*.55,-.06) for l in(-1,1)]

# ---------------- botas ----------------
def bota(m,metal,lado):
    """Uma bota de frente para -y, com a sola em z=0."""
    c='metal' if metal else 'couro'; P=[(0,.10,1.30,.27,.26),(0,.09,1.05,.25,.25),(0,.08,.78,.225,.235),(0,.07,.5,.19,.20),(0,.03,.30,.185,.215),(0,-.10,.20,.19,.20),(0,-.30,.155,.20,.155),(0,-.52,.115,.18,.11),(0,-.70,.085,.10,.07),(0,-.76,.075,.02,.03)]
    S=[]; pt=[V(p[:3]) for p in P]; F=[]
    for i in range(len(P)-1):
        for t in(0,.34,.67): F.append([lerp(P[i][j],P[i+1][j],t) for j in range(5)])
    F.append(list(P[-1])); C=[V(f[:3]) for f in F]
    for i,f in enumerate(F):
        d=(C[min(i+1,len(C)-1)]-C[max(0,i-1)]).normalized(); up=d.cross(V((1,0,0))).normalized(); S.append([V(f[:3])+V((f[3]*sin(a),0,0))+up*f[4]*cos(a)*(1.0) for a in(2*pi*j/40 for j in range(40))])
        for p in S[-1]: p.z=max(p.z,.03)
    loft(S,c,ang=60); 
    def lado_(y): return .172*max(0,1-((y-.07)/.215)**2)**.5 if y>.07 else (.172+.012*sin(pi*(.07-y)/.43) if y>-.36 else .172*max(0,1-((-.36-y)/.43)**1.9)**.6)
    ys=[lerp(.284,-.789,k/36) for k in range(37)]; cont=[(lado_(y),y) for y in ys]+[(-lado_(y),y) for y in reversed(ys)][1:-1]; ns=len(cont); q0='escuro' if not metal else 'metal2'
    loft([[V((x*k,(y+.25)*k-.25,z)) for x,y in cont] for z,k in((-.035,1.0),(-.03,1.05),(.045,1.06),(.055,1.02))],q0,ang=50); salto=[(lado_(y),y) for y in ys if y>-.02]; salto=salto+[(-x,y) for x,y in reversed(salto)][:-1]; loft([[V((x*k,y,z)) for x,y in salto] for z,k in((-.10,.96),(-.03,1.03))],q0,ang=50)
    if not metal: tubo([V((x*1.045,(y+.25)*1.045-.25,.062)) for x,y in cont+[cont[0]]],.010,'couro',n=6)
    anel=lambda z,k,h,mat:torno([(.245*k*(.8+.2*z),-h/2),(.262*k*(.8+.2*z),0),(.245*k*(.8+.2*z),h/2)],mat,centro=(0,.085,z),tampas=False,solido=.02)
    if metal:
        for i in range(5):                       # escarpe em lâminas
            y=-.06-.125*i; w=(.222,.228,.226,.212,.175)[i]; h=(.40,.355,.30,.245,.195)[i]; T0=[[V((w*k*sin(a),y+dy,.03+h*k*cos(a)*1.05)) for a in(lerp(-pi/2,pi/2,j/20) for j in range(21))] for dy,k in((.05,.99),(-.10,1.05))]; loft(T0,'metal2' if i%2 else 'metal',fechado=False,solido=.02,ang=60)
        torno([(.18,.98),(.25,1.12),(.31,1.36),(.29,1.42)],'metal',centro=(0,.09,0),tampas=False,solido=.03,ang=50)
        K=[[V((.33*k*sin(a),.09-.33*k*cos(a),z)) for a in(lerp(-1.1,1.1,j/16) for j in range(17))] for z,k in((1.05,.80),(1.2,1.0),(1.42,1.08),(1.62,.80))]; loft(K,'metal2',fechado=False,solido=.03,ang=50); tubo(K[-1],.016,'ouro') if m!='rude' else 0
        placa([(-.07,.42),(-.10,.95),(0,1.06),(.10,.95),(.07,.42),(0,.34)],.04,'metal2' if m=='rude' else 'ouro2',y=-.165)
        if m!='rude': runas((0,.50),(0,.92),4,.10,.195)
        for z in(.55,.85): anel(z,1.02,.07,'couro')
        if m!='rude': gema((0,-.27,1.30),.07)
    else:
        felpa=m in('rude','espinho','sobrio'); rr=lambda z:lerp(.20,.262,min(1,max(0,(z-.45)/.75))); cy=lambda z:lerp(.05,.09,min(1,max(0,(z-.3)/.6)))
        pf=dobras(9,.10,.22); L=[[V((g*(1+pf(a,u))*sin(a),.09-g*(1+pf(a,u))*cos(a),z)) for a in(2*pi*q/90 for q in range(90))] for u,(g,z) in((0,(.27,1.34)),(.1,(.315,1.36)),(.5,(.335,1.26)),(1,(.35,1.10)))]; loft(L,'couro' if felpa else 'pano',tampas=False,solido=.028,ang=75)
        if felpa: pelo_no_tubo([(.30*sin(a),.09-.30*cos(a),1.33) for a in(2*pi*q/30 for q in range(31))],.045,3000,.10)
        else: loft([[p+V((p.x,p.y-.09,0)).normalized()*.014 for p in s_+[s_[0]]] for s_ in L[2:]],'ouro2',fechado=False,solido=.012,ang=60)
        for i in range(5): z=.30+.045*i; tubo([(.205*(1+.02*i)*sin(a),.035+.012*i-.215*cos(a),z+.018*sin(a*3+i)+.03*cos(a)) for a in(2*pi*q/40 for q in range(41))],.021,'couro')      # rugas do tornozelo
        frente_=lambda z:cy(z)-rr(z)-.018
        for i in range(6): z=.55+.085*i; [cinta([(x0,frente_(z)+.012,z),(0,frente_(z)-.012,z+.03),(-x0,frente_(z)+.012,z+.06)],.020,'escuro',.010,fora=lambda p:V((0,-1,0))) for x0 in(-.075,.075)]; rebites([(x0,frente_(z)+.008,z) for x0 in(-.085,.085)],.012,'metal2' if m=='rude' else 'ouro')
        for z in((.50,.98) if m=='rude' else (.47,.76,1.04)):
            g=rr(z)*1.045+.004; cinta([(g*sin(a),cy(z)-g*cos(a),z+.02*sin(a)) for a in(2*pi*q/50 for q in range(51))],.075); a=lado*.75; e=placa([(-.05,-.048),(-.05,.048),(.05,.048),(.05,-.048)],.025,'metal2' if m=='rude' else 'ouro2'); e.location=((g+.03)*sin(a),cy(z)-(g+.03)*cos(a),z+.02*sin(a)); e.rotation_euler=(0,0,a); e=placa([(-.027,-.024),(-.027,.024),(.027,.024),(.027,-.024)],.032,'escuro'); e.location=((g+.032)*sin(a),cy(z)-(g+.032)*cos(a),z+.02*sin(a)); e.rotation_euler=(0,0,a)
        Y=[(.21*sin(t),-.33-.02*cos(t)*0,.05+.255*cos(t)) for t in(lerp(-1.45,1.45,q/24) for q in range(25))]; cinta(Y,.07,fora=lambda p:V((p.x,0,p.z))); tubo([(x*.95,-.52,z*.80+.01) for x,y,z in Y],.009,'escuro',n=6)
        if m!='rude': gema((0,-.27,1.24),.045)
    if m not in('rude','sobrio'):
        s=.42; ornamento((lado*.27,.08,1.22),s,lado*.5); ornamento((0,-.29 if metal else -.25,1.34 if metal else 1.24),.26); 
        if m=='cobra': serpente([((.27-.03*max(0,1-i/9))*sin(i*.62+lado),.08-(.27-.03*max(0,1-i/9))*cos(i*.62+lado),lerp(.48,1.02,i/17)) for i in range(18)],.034,(0,-1,.1),(0,0,1),1.7)
        if m in('gelo','vazio','espinho','brasa','asa'): ornamento((lado*.2,.12,.42),.32,lado*1.0)
def par(m,metal):
    global RAIZ; raiz=RAIZ
    for l,(x,y,g) in((-1,(-.40,.25,-.62)),(1,(.40,-.15,-.50))):
        e=bpy.data.objects.new('bota',None); bpy.context.collection.objects.link(e); e.parent=raiz; e.location=(x,y,-.80); e.rotation_euler=(0,0,g); RAIZ=e; bota(m,metal,l)
    RAIZ=raiz
def greaves(m): par(m,True)
def treads(m): par(m,False)

# ---------------- joias ----------------
def signet(m):
    S=[]; n=72; ouro='metal' if m=='rude' else 'gravado' if m in('gelo','vazio','brasa','torre') else 'ouro2'
    for i in range(n+1):
        a=2*pi*i/n; alto=(.5+.5*cos(a)); w=lerp(.11,.27,alto**2.2); e=lerp(.045,.10,alto**2)*(1+(.18*sin(a*14) if m in('espinho','brasa') else 0)); c=V((sin(a),0,cos(a)))
        S.append([c*(.56+e*u)+V((0,w*v,0)) for u,v in((-.7,-.8),(-.7,.8),(.2,1),(1,.7),(1.15,0),(1,-.7),(.2,-1))])
    loft(S,ouro,tampas=False,ang=40); [tubo([V((sin(a),0,cos(a)))*(.585+.03*cos(a))+V((0,l*lerp(.10,.25,(.5+.5*cos(a))**2.2),0)) for a in(2*pi*i/60 for i in range(61))],.022,'metal2' if m=='rude' else 'ouro') for l in(-1,1)]
    def topo(lados,r,g,alt=1.0): torno([(r*.75,.52),(r*1.12,.64),(r*1.16,.74),(r*.95,.77)],'ouro' if m!='rude' else 'metal2',n=lados,centro=(0,0,0),ang=25); torno([(r*.95,.72),(r*.98,.80),(r*.62,.72+.17*alt),(.001,.72+.18*alt)],g,n=lados,ang=5)
    if m=='rude': topo(8,.22,'metal2',.4); return
    topo(dict(sobrio=12,runico=6,solar=16,vazio=5,brasa=8,torre=4,lua=20,gelo=6,espinho=8,asa=10,cobra=14)[m],dict(sobrio=.20,torre=.30).get(m,.26),'gema',dict(gelo=1.9,vazio=2.2,torre=.8).get(m,1.2))
    if m=='sobrio': return
    if m=='cobra':                                # cobra enrolada na pedra
        serpente([(lerp(.50,.35,min(1,i/9))*sin(i*.52-2.2),-lerp(.40,.35,min(1,i/9))*cos(i*.52-2.2),lerp(.36,.86,i/22)) for i in range(23)]+[(.18,-.30,1.04)],.062,(-.35,-.90,-.12),(0,-.1,1),1.9); return
    for l in(-1,1):
        if m in('runico','solar','brasa','gelo','vazio','asa','lua'): ornamento((l*.26,.70),.34,l*.95,-.02)
        if m=='espinho': chifre((l*.30,-.1,.62),(l*.62,-.1,.78),(l*.20,-.12,1.12),.07); chifre((l*.30,.14,.62),(l*.62,.14,.78),(l*.20,.12,1.08),.06)
        if m=='torre': placa([(l*.36,.52),(l*.36,.9),(l*.46,.9),(l*.46,.52)],.34,'metal2')
    for i in range(3): [gema((l*(.47+.07*i),-.20+.05*i,.40-.17*i),.05-.006*i) for l in(-1,1)]
def elo(c,ang,s,mat='metal2',vira=0):
    c=V(c); q=mathutils.Euler((0,ang,0)).to_matrix(); g=mathutils.Euler((0,0,vira)).to_matrix(); tubo([c+q@(g@V((.055*s*sin(a),0,.085*s*cos(a)))) for a in(2*pi*i/16 for i in range(17))],.017*s,mat,n=8)
def pendant(m):
    for l in(-1,1):
        P=[V((l*lerp(.04,.72,(i/11)**.8),.02,lerp(.44,1.22,(i/11)**1.35))) for i in range(12)]
        for i,p in enumerate(P): d=(P[min(i+1,11)]-P[max(i-1,0)]); elo(p,math.atan2(d.x,d.z),1.0,vira=pi/2.3*(i%2))
    torno([(.05,-.05),(.075,0),(.05,.05)],'ouro' if m!='rude' else 'metal2',centro=(0,0,.40),tampas=False,solido=.02); c=(0,-.22); r=.34; F='ouro' if m not in('rude','gelo','vazio','brasa','torre') else 'metal'
    aro=lambda k,n,mat=F,cz=c[1]:torno([(r*k*.82,-.05),(r*k*.86,.05),(r*k*1.02,.05),(r*k*1.08,-.05),(r*k*.82,-.05)],mat,n=n,centro=(0,0,cz),eixo='y',tampas=False,ang=30)
    tubo([(0,0,.36),(0,0,.12)],.035,F)
    if m=='rude': aro(1,24); placa([(-.05,-.5),(-.05,.05),(.05,.05),(.05,-.5)],.05,'metal2'); placa([(-.27,-.27),(-.27,-.17),(.27,-.17),(.27,-.27)],.05,'metal2'); return
    if m=='sobrio': aro(.95,32); gema((0,-.02,-.22),.27,lados=12); ornamento((0,-.52),.22,pi); return
    if m=='runico': aro(1.0,6); gema((0,-.02,-.22),.27,lados=6); [ornamento((r*1.0*sin(a),-.22+r*1.0*cos(a)),.26,a) for a in(2*pi*i/6 for i in range(6))]; return
    if m=='solar': aro(.9,40); esfera((0,-.02,-.22),.25,'gema',(1,.6,1)); [lamina([(.33*sin(a-.12),-.22+.33*cos(a-.12)),(h*sin(a),-.22+h*cos(a))],[(.33*sin(a+.12),-.22+.33*cos(a+.12)),(h*sin(a)*1.001,-.22+h*cos(a))],.035,'ouro') for i in range(16) for a,h in((2*pi*i/16,.72 if i%2==0 else .54),)]; return
    if m=='vazio': ponta((0,0,.18),(0,0,-.86),.20); [ponta((.12*sin(a),0,-.2+.12*cos(a)),(.60*sin(a),-.03,-.25+.55*cos(a)),.07,'metal') for a in(2*pi*(i+.5)/7 for i in range(7))]; return
    if m=='brasa': aro(1,8); esfera((0,-.02,-.22),.24,'gema',(1,.6,1)); [ornamento((.32*sin(a),-.22+.32*cos(a)),.34,a) for a in(-2.6,-1.6,1.6,2.6,pi)]; return
    if m=='torre': placa([(-.36,.14),(.36,.14),(.36,-.3),(0,-.74),(-.36,-.3)],.10,'metal2',bev=.03); placa([(-.27,.06),(.27,.06),(.27,-.26),(0,-.60),(-.27,-.26)],.14,'ouro2',bev=.02); gema((0,-.08,-.2),.19,lados=4); rebites([(x,-.06,z) for x,z in((-.31,.09),(.31,.09),(-.31,-.28),(.31,-.28),(0,-.68))],.03); return
    if m=='lua': ornamento((0,-.72),1.12); gema((0,-.03,-.12),.17,lados=10); [ponta((x,0,-.72+abs(x)*.3),(x,0,-1.0+abs(x)*.9),.04) for x in(-.18,0,.18)]; return
    if m=='gelo': aro(.72,6); gema((0,-.03,-.22),.2,lados=6); [ornamento((.22*sin(a),-.22+.22*cos(a)),.40 if i%2==0 else .28,a) for i in range(6) for a in(2*pi*i/6+pi,)]; return
    if m=='espinho': esfera((0,-.02,-.22),.22,'gema',(1,.6,1.15)); [chifre((l*.06,0,.12),(l*.62,0,.05),(l*.10,-.02,-.86),.085,aneis=1) for l in(-1,1)]; [chifre((l*.28,0,-.10),(l*.55,0,-.0),(l*.62,0,.22),.055) for l in(-1,1)]; return
    if m=='cobra':                                # frasco de veneno abraçado pela cobra
        torno([(.001,-.40),(.17,-.38),(.255,-.24),(.265,-.08),(.20,.08),(.085,.17),(.08,.25),(.001,.25)],'gema',n=40,centro=(0,0,-.32),ang=60); torno([(.085,.17),(.12,.19),(.12,.25),(.09,.28),(.09,.42),(.03,.47),(.001,.47)],'ouro',centro=(0,0,-.32)); torno([(.001,-.47),(.08,-.44),(.19,-.38),(.17,-.33)],'ouro2',centro=(0,0,-.32))
        serpente([(lerp(.16,.325,min(1,i/7))*sin(i*.6+.4),-lerp(.16,.325,min(1,i/7))*cos(i*.6+.4),lerp(-.80,-.10,i/22)) for i in range(23)]+[(.20,-.30,.06)],.058,(-.45,-.85,-.05),(0,-.1,1),1.95); return
    if m=='asa': aro(.62,30); gema((0,-.04,-.22),.19,lados=10); [ornamento((l*.16,-.30),.62,l*.75) for l in(-1,1)]; ornamento((0,-.42),.25,pi,mot='solar')

# ---------------- cena ----------------
VISTA={'sword':(1.03,45,18),'dagger':(.88,45,18),'axe':(1.12,40,16),'scythe':(1.16,38,-14),'staff':(1.16,42,14),'helm':(1.0,0,30),'crown':(.98,0,18),'hood':(1.02,0,24),'plate':(1.06,0,14),'leather':(1.06,0,-14),'robe':(1.16,0,16),'greaves':(.92,0,0),'treads':(.92,0,0),'signet':(.86,14,-34),'pendant':(1.12,0,12)}
ELEV={'crown':17,'signet':24,'greaves':12,'treads':14,'helm':6,'hood':4}
HDRI,HGIRO,HFORCA=os.environ.get('HDRI','interior.exr'),float(os.environ.get('HGIRO',40)),float(os.environ.get('HFORCA',.55))
def luz(pos,e,cor,tam):
    L=bpy.data.lights.new('l','AREA'); L.energy=e; L.color=cor; L.size=tam; o=bpy.data.objects.new('l',L); bpy.context.collection.objects.link(o); o.location=pos; o.rotation_euler=V(pos).to_track_quat('Z','Y').to_euler()
def render(nome,tema,saida,px=int(os.environ.get("PX",768)),amostras=int(os.environ.get("AMOSTRAS",48))):
    global RAIZ,R
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; R=random.Random(nome); sub,_=nome.split('_',1); t=dict(TEMAS[tema]); preparar(t)
    RAIZ=bpy.data.objects.new('raiz',None); bpy.context.collection.objects.link(RAIZ); globals()[sub](t['motivo'])
    esc,giro,vira=VISTA[sub]; RAIZ.rotation_mode='QUATERNION'; RAIZ.rotation_quaternion=mathutils.Quaternion((0,1,0),math.radians(giro))@mathutils.Quaternion((0,0,1),math.radians(vira))
    s.render.engine='CYCLES'; s.cycles.samples=amostras; s.cycles.use_denoising=True; s.cycles.max_bounces=6; s.render.film_transparent=True; s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; s.view_settings.exposure=-.55
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; n=w.node_tree.nodes; l=w.node_tree.links; e=n.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(str(Path(bpy.utils.resource_path('LOCAL'))/'datafiles/studiolights/world'/HDRI)); g=n.new('ShaderNodeMapping'); g.inputs['Rotation'].default_value=(0,0,math.radians(HGIRO)); q=n.new('ShaderNodeTexCoord'); l.new(q.outputs['Generated'],g.inputs[0]); l.new(g.outputs[0],e.inputs[0]); hs=n.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=.45; l.new(e.outputs[0],hs.inputs['Color']); l.new(hs.outputs[0],b.inputs[0]); b.inputs[1].default_value=HFORCA
    luz((-2.6,-4.2,3.8),520,(1,.94,.86),1.8); luz((3.4,1.9,2.6),300,(.72,.82,1),1.2); luz((-3.2,2.2,1.2),150,tuple(.35+.65*x for x in hexa(t['gema'])[:3]) if t.get('runas') else (1,.7,.45),1.4); luz((.6,-4,-3),60,(1,.75,.55),2.5)
    # enquadra pela caixa real do objeto
    bpy.context.view_layer.update(); el=math.radians(ELEV.get(sub,0)); d=V((0,-cos(el),sin(el))); up=V((0,sin(el),cos(el))); dg=bpy.context.evaluated_depsgraph_get(); xs=[];zs=[]
    for o in s.objects:
        if o.type=='MESH': e=o.evaluated_get(dg); me=e.to_mesh(); mw=e.matrix_world; k=[mw@v.co for v in me.vertices]; xs+=[p.x for p in k]; zs+=[p.dot(up) for p in k]; e.to_mesh_clear()
    if sub=='pendant': zs=[min(z,.98) for z in zs]
    c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=max(max(xs)-min(xs),max(zs)-min(zs))*1.13; co=bpy.data.objects.new('c',c); bpy.context.collection.objects.link(co); s.camera=co
    co.location=d*12+V(((max(xs)+min(xs))/2,0,0))+up*((max(zs)+min(zs))/2); co.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    s.render.resolution_x=s.render.resolution_y=px; s.render.filepath=saida; s.render.image_settings.color_mode='RGBA'; bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    pasta=Path(sys.argv[1]); pasta.mkdir(parents=True,exist_ok=True); f=sys.argv[2:]
    for nome,tema in MODELOS.items():
        if (not f or any(x in nome for x in f)) and not (pasta/f'{nome}.png').exists(): render(nome,tema,str(pasta/f'{nome}.png'))
