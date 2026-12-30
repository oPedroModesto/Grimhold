"""Cavalo de guerra modelado por campos de distância e renderizado no Blender (Cycles).
uso: python cavalo.py <gait> <quadros> <indice> <saida.png>   gait: galope | passo | parado"""
import sys, math, json, numpy as np
from skimage.measure import marching_cubes
V=lambda *a: np.array(a,dtype=np.float32)
lerp=lambda a,b,t:a+(b-a)*t
rng=np.random.default_rng(7)

# ---------------- pose ----------------
PASSO=[.5,.75,0,.25]; GALOPE=[.12,.56,0,.44]          # traseira longe, dianteira longe, traseira perto, dianteira perto
def pose(gait,f):
    g=1. if gait=='galope' else 0.; par=1. if gait=='parado' else 0.
    duty=lerp(.62,.30,g); sweep=lerp(.66,1.25,g); alt=lerp(.17,.36,g); bal=math.sin(f*2*math.pi)
    P=dict(g=g,f=f)
    P['pitch']=bal*.075*g
    P['dz']=(1-par)*lerp(math.sin(f*4*math.pi)*.018,.06+math.cos(f*2*math.pi+.6)*.075,g)
    P['neck']=lerp(math.sin(f*4*math.pi)*.035*(1-par),-.30-bal*.11,g)      # inclina o pescoço
    P['head']=lerp(math.sin(f*4*math.pi+.6)*.03*(1-par),.16+bal*.07,g)
    def T(p):                                            # referencial do tronco -> mundo
        x,y,z=p; z-=1.3; c,s=math.cos(P['pitch']),math.sin(P['pitch'])
        return V(x*c-z*s, y, x*s+z*c+1.3+P['dz'])
    P['T']=T; P['patas']=[]
    for i in range(4):
        fr=i%2==1; y=(.175 if fr else .165)*(1 if i<2 else -1)
        p=(f+lerp(PASSO[i],GALOPE[i],g))%1
        if p<duty: fx=sweep*(.5-p/duty); fz=0; voo=0; u=0
        else:
            u=(p-duty)/(1-duty); fx=sweep*(-.5+u*u*(3-2*u)); voo=math.sin(math.pi*u); fz=alt*voo*(1.15 if fr else 1)
        if par: fx=[.10,-.05,-.12,.05][i]; fz=0; voo=0
        base=(.50+.08*g) if fr else (-.66-.04*g)
        foot=V(base+fx,y,.16+fz)
        rel=fx/ (sweep/2)
        if fr:
            omb=T((.60+.05*rel*g,y*1.02,1.13)); cot=T((.41+.11*rel*g+.03*rel,y*1.1,.93+.05*voo*g)); a,b=.41,.375; lado=-1
            j0=cot
        else:
            omb=T((-.52,y*.95,1.20)); cot=T((-.36+.13*rel*g+.05*rel,y*1.18,.91+.06*voo)); a,b=.47,.45; lado=1; j0=cot
        d=foot-j0; L=float(math.hypot(d[0],d[2])); m=a+b-.004
        if L>m: foot=j0+d*(m/L); d=foot-j0; L=m
        an=math.atan2(d[2],d[0]); k=math.acos(max(-1,min(1,(a*a+L*L-b*b)/(2*a*L))))
        # joelho dobra para a frente, jarrete para trás
        an2=an+k if fr else an-k
        jo=j0+V(math.cos(an2)*a,0,math.sin(an2)*a)
        dob=voo*(1.25 if fr else .95)
        casco=foot+V(.075-.17*min(1,dob),0,-.115+.05*voo)
        P['patas'].append(dict(fr=fr,omb=omb,cot=cot,jo=jo,bol=foot,casco=casco,voo=voo,y=y))
    nb=T((.50,0,1.30)); an=math.radians(57)+P['neck']+P['pitch']
    P['nb']=nb; P['nuca']=nb+V(math.cos(an)*.86,0,math.sin(an)*.86); P['nan']=an
    hn=math.radians(-50)+P['neck']*.25+P['head']+P['pitch']; P['han']=hn
    P['foc']=P['nuca']+V(math.cos(hn)*.62,0,math.sin(hn)*.62)
    return P

# ---------------- campo ----------------
def cone(p,a,b,ra,rb,sy=1.):
    q=p-a; q=q*V(1,1/sy,1); d=(b-a)*V(1,1/sy,1); h=np.clip((q@d)/float(d@d),0,1)
    return np.linalg.norm(q-h[...,None]*d,axis=-1)-(ra+(rb-ra)*h)
def elip(p,c,r,ang=0.):
    q=p-c; ca,sa=math.cos(ang),math.sin(ang); x=q[...,0]*ca+q[...,2]*sa; z=-q[...,0]*sa+q[...,2]*ca
    q=np.stack([x/r[0],q[...,1]/r[1],z/r[2]],-1); k=np.linalg.norm(q,axis=-1); return (k-1)*min(r)*(.55+.45*np.minimum(k,2)/1.)
def smin(a,b,k):
    h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def corpo(p,P):
    T=P['T']; pi=P['pitch']; e=lambda c,r,a=0:elip(p,T(c),r,a+pi); c=lambda a,b,ra,rb,s=1.:cone(p,T(a),T(b),ra,rb,s)
    d=e((.02,0,1.17),(.70,.335,.375)); d=smin(d,e((.38,0,1.20),(.37,.32,.41)),.10)
    d=smin(d,e((-.50,0,1.25),(.39,.33,.335)),.10); d=smin(d,c((.36,0,1.50),(-.45,0,1.46),.085,.10,1.3),.12)
    d=smin(d,c((-.62,0,1.38),(-.86,0,1.32),.12,.055),.08)
    for s in (1,-1):
        d=smin(d,c((.34,s*.13,1.46),(.60,s*.17,1.14),.10,.115,.8),.06)       # escápula
        d=smin(d,c((.60,s*.14,1.14),(.42,s*.20,.98),.115,.10,.9),.05)       # braço
        d=smin(d,e((-.60,s*.17,1.16),(.23,.145,.29),.35),.06)                 # glúteo
        d=smin(d,e((.66,s*.095,1.18),(.12,.11,.18)),.05)                      # peitoral
    nb,nu,fo=P['nb'],P['nuca'],P['foc']; ax=V(math.cos(P['nan']),0,math.sin(P['nan'])); pr=V(ax[2],0,-ax[0])  # pr: garganta
    n=cone(p,nb-ax*.06+pr*.03,nu-ax*.02,.33,.130,.62); n=smin(n,cone(p,nb-pr*.13+ax*.1,nu-ax*.10-pr*.055,.12,.07,.75),.08)
    n=smin(n,cone(p,nb+pr*.10,nu+pr*.05-ax*.08,.16,.075,.8),.06); d=smin(d,n,.13)
    hx=(fo-nu)/.62; hp=V(hx[2],0,-hx[0])                                      # hp: lado do queixo
    if hp[2]>0: hp=-hp
    h=cone(p,nu+hx*.03+hp*.015,nu+hx*.33+hp*.005,.124,.092,.80); h=smin(h,cone(p,nu+hx*.30,fo-hx*.05,.087,.078,.86),.05)
    h=smin(h,elip(p,nu+hx*.15+hp*.085,V(.145,.074,.12),math.atan2(hx[2],hx[0])),.04)   # bochecha
    h=smin(h,cone(p,fo-hx*.07+hp*.045,fo-hx*.02+hp*.05,.043,.036),.03)
    for s in (1,-1):
        h=smin(h,cone(p,nu+hx*.15+V(0,s*.075,0)-hp*.055,nu+hx*.24+V(0,s*.062,0)-hp*.04,.032,.02),.025)
        h=np.maximum(h,-(np.linalg.norm(p-(fo-hx*.025+V(0,s*.062,0)-hp*.012),axis=-1)-.020))
        o=nu-hx*.02-hp*.09+V(0,s*.055,0); h=smin(h,cone(p,o,o-hp*.10-hx*.05+V(0,s*.02,0),.034,.008,.8),.015); h=smin(h,cone(p,o-hp*.10-hx*.05+V(0,s*.02,0),o-hp*.155-hx*.045+V(0,s*.012,0),.022,.003,.8),.03)
    d=smin(d,h,.05)
    for L in P['patas']:
        s=1 if L['y']>0 else -1; dn=V(0,0,-1)
        if L['fr']:
            l=cone(p,L['omb'],L['cot'],.12,.105,.85); l=smin(l,cone(p,L['cot'],lerp(L['cot'],L['jo'],.55),.100,.066,.9),.05)
            l=smin(l,cone(p,lerp(L['cot'],L['jo'],.5),L['jo'],.072,.058),.03); l=smin(l,elip(p,L['jo']+V(.01,0,0),V(.070,.066,.078)),.025)
            l=smin(l,cone(p,L['jo'],L['bol'],.052,.044),.03)
        else:
            l=cone(p,L['omb'],L['cot'],.21,.135,.68); l=smin(l,cone(p,L['cot'],lerp(L['cot'],L['jo'],.6),.135,.068,.72),.06)
            l=smin(l,cone(p,lerp(L['cot'],L['jo'],.5),L['jo'],.080,.060,.85),.04); an=(L['jo']-L['bol'])/np.linalg.norm(L['jo']-L['bol'])
            l=smin(l,cone(p,L['jo'],L['jo']+an*.03+V(-.055,0,.02),.052,.030,.8),.03); l=smin(l,cone(p,L['jo'],L['bol'],.058,.048),.03)
        l=smin(l,elip(p,L['bol'],V(.066,.062,.07)),.02); l=smin(l,cone(p,L['bol'],L['casco'],.052,.058),.02)
        d=smin(d,l,.045)
    return d
def cascos(p,P):
    d=None
    for L in P['patas']:
        c=L['casco']; v=L['voo']; q=p-c; a=-v*1.0; x=q[...,0]*math.cos(a)-q[...,2]*math.sin(a); z=q[...,0]*math.sin(a)+q[...,2]*math.cos(a)
        r=.078-.32*(z+.0)*.35; k=np.sqrt((x-.012+z*.45)**2+q[...,1]**2)-r; k=np.maximum(k,np.maximum(z-.035,-z-.045)); d=k if d is None else np.minimum(d,k)
    return d
def locais(p,P):
    T0=T_inv(p,P); return T0
def T_inv(p,P):
    q=p.copy(); x=q[...,0]; z=q[...,2]-1.3-P['dz']; c,s=math.cos(P['pitch']),math.sin(P['pitch'])
    return np.stack([x*c+z*s,q[...,1],-x*s+z*c+1.3],-1)
def degrau(u,n): f=(u*n)%1; return f
def armadura(p,d,P):
    out=[]; nb,nu,fo=P['nb'],P['nuca'],P['foc']; ax=V(math.cos(P['nan']),0,math.sin(P['nan'])); do=V(-ax[2],0,ax[0])
    q=p-nb; u=(q@ax)/.86; v=q@do
    f=1-degrau(u,6.5); a=np.maximum(d-(.014+.022*f),-(d+.02)); a=np.maximum(a,np.maximum((.16-u)*.86,(u-.95)*.86)); a=np.maximum(a,-(v-(-.055+.10*(1-u)*.2+.018*np.cos(f*3)))); out.append(a)   # crineira
    hx=(fo-nu)/.62; hd=V(-hx[2],0,hx[0]); hd=hd if hd[2]>0 else -hd; q=p-nu; u=q@hx; v=q@hd
    a=np.maximum(d-.017-.008*(np.abs(p[...,1])<.012),-(d+.015)); a=np.maximum(a,np.maximum(.015-u,u-.50)); a=np.maximum(a,-(v-(-.030+.06*np.clip(u-.12,0,1)+.02*np.cos(u*22))))
    for s in (1,-1): a=np.maximum(a,-(np.linalg.norm(p-(nu+hx*.185+V(0,s*.09,0)+hd*.040),axis=-1)-.040))
    e=cone(p,nu+hx*.15+hd*.085,nu+hx*.10+hd*.33,.026,.002); a=smin(a,e,.012); out.append(a)                                                                                                       # testeira
    l=T_inv(p,P); x,z=l[...,0],l[...,2]; f=degrau((1.52-z)/.62,4.); t=.018+.020*f
    a=np.maximum(d-t,-(d+.02)); a=np.maximum(a,-(x-(.44+.10*np.sin((z-.95)*5.)))); a=np.maximum(a,np.maximum(z-1.42,.93-z+1.6*(np.maximum(.86-x,0))**2)); a=np.maximum(a,x-.98); out.append(a)                              # peitoral
    f=degrau((-x)/.85,7.); a=np.maximum(d-(.040+.020*f),-(d-.0)); a=np.maximum(a,np.maximum(x+.34,-.82-x)); a=np.maximum(a,1.36-.10*(x+.55)-z-.03*np.cos(f*math.pi)); out.append(a)               # garupa
    r=out[0]
    for k in out[1:]: r=np.minimum(r,k)
    return r
def sela(p,d,P):
    l=T_inv(p,P); x,z=l[...,0],l[...,2]; t=.035+.10*np.exp(-((x+.27)/.05)**2)+.11*np.exp(-((x-.20)/.045)**2)*np.exp(-(p[...,1]/.13)**2)
    a=np.maximum(d-t,-(d-.012)); a=np.maximum(a,np.maximum(x-.25,-.33-x)); return np.maximum(a,1.18+.5*np.abs(x+.04)-z)
def ruido(p,s,seed=0):
    r=np.random.default_rng(seed); o=0
    for k in range(5):
        w=r.normal(size=(3,))*s*(1.5**k); o=o+np.sin(p@w.astype(np.float32)+r.uniform(0,6)+1.7*np.sin(p@(r.normal(size=3)*s*.7).astype(np.float32)))/(1.35**k)
    return o/2.6

PASSO_G=.011
def malhas(P):
    X=np.arange(-1.15,1.85,PASSO_G,dtype=np.float32); Y=np.arange(-.44,.45,PASSO_G,dtype=np.float32); Z=np.arange(-.02,2.62,PASSO_G,dtype=np.float32)
    p=np.stack(np.meshgrid(X,Y,Z,indexing='ij'),-1); d=corpo(p,P); a=armadura(p,d,P); h=cascos(p,P); se=sela(p,d,P); org=V(X[0],Y[0],Z[0]); R={}
    for n,f in (('corpo',d),('armadura',a),('cascos',h),('sela',se)):
        v,t,_,_=marching_cubes(f,0.); R[n]=(v*PASSO_G+org,t[:,::-1])
    # manto: do dorso até a barriga, do lado de quem vê, por fora do corpo e da pata
    nx,nz=220,90; ombro=P['T']; vs=np.zeros((nx,nz,3),np.float32); g=P['g']; f=P['f']
    ext=np.where(d<.028,-Y[None,:,None],-9.).max(1)                         # maior alcance lateral por (x,z)
    for i in range(nx):
        u=i/(nx-1); xl=lerp(-.90,.30,u); ult=0; top=1.52-.02*math.cos(u*3); fim=lerp(.80,.93,u)+.03*math.sin(u*17)+.025*math.sin(u*41)
        for j in range(nz):
            w=j/(nz-1); z=lerp(top,fim,w); b=ombro((xl,0,z)); onda=max(0,w-.35)
            xx=b[0]-onda*g*.30-onda*onda*.12*g*math.sin(2*math.pi*f+u*5)
            ix=min(max(int((xx-X[0])/PASSO_G),0),len(X)-1); iz=min(max(int((b[2]-Z[0])/PASSO_G),0),len(Z)-1)
            e=max(ext[ix,iz],0.); e=max(e,ult-(.0012 if w>.3 else .02)); ult=e
            dobra=(.016*math.sin(u*46+w*2+2*math.pi*f)+.014*math.sin(u*27-2*math.pi*f))*min(1,w*2.2)
            vs[i,j]=(xx,-(e+.012+dobra+onda*.05),b[2]+onda*onda*.22*g*(1+math.sin(2*math.pi*f+u*4)))
    from scipy.ndimage import gaussian_filter
    vs[...,1]=gaussian_filter(vs[...,1],(1.2,1.6),mode='nearest')
    F=[]; fr=np.random.default_rng(3); cx=np.cumsum(fr.uniform(4,15,60)).astype(int); cy=np.where(np.arange(60)%2==0,fr.uniform(.93,1.01,60),fr.uniform(.60,.88,60)); cort=np.interp(np.arange(nx),cx,cy)
    for i in range(nx-1):
        for j in range(nz-1):
            if j/(nz-1)<min(cort[i],cort[i+1]): F.append((i*nz+j,i*nz+j+1,(i+1)*nz+j+1,(i+1)*nz+j))
    R['manto']=(vs.reshape(-1,3),np.array(F))
    return R
def fios(P):
    g,f=P['g'],P['f']; r=np.random.default_rng(5); S={'cauda':[],'crina':[]}; T=P['T']
    base=T((-.86,0,1.33))
    for k in range(260):
        o=r.normal(size=3)*V(.02,.03,.03); comp=r.uniform(.70,1.18); a0=lerp(2.2,2.85,g)+r.normal()*.10; pts=[]; x=base+o; a=a0; es=r.normal()*.10; fz=r.uniform(-.5,.5)
        for i in range(12):
            u=i/11; pts.append((*x,(.0085*(1-u)**.6+.0008))); alvo=lerp(4.62,3.30,g); a=lerp(a0,alvo,min(1,u*2.6))+math.sin(2*math.pi*f-u*4.2+fz)*(.05+.30*g)*u+es
            x=x+V(math.cos(a),es*.55+r.normal()*.05,math.sin(a))*comp/11
        S['cauda'].append(pts)
    ax=V(math.cos(P['nan']),0,math.sin(P['nan'])); do=V(-ax[2],0,ax[0])
    for k in range(330):
        u=r.uniform(.02,1.0); o=P['nb']+ax*.86*u+do*lerp(.245,.125,u)+V(0,r.normal()*.018,0); comp=r.uniform(.22,.42); a0=P['nan']+1.45+r.normal()*.25; a=a0; pts=[]; x=o.copy(); fz=u*3+r.uniform(-.4,.4); la=-r.uniform(.15,.75) if r.random()<.8 else .4
        for i in range(8):
            w=i/7; pts.append((*x,(.0075*(1-w)**.6+.0008))); a=lerp(a0,lerp(4.45,3.35,g),min(1,w*2.2))+math.sin(2*math.pi*f-w*3+fz)*(.06+.28*g)*w
            x=x+V(math.cos(a)*.9,la*(1-.5*g),math.sin(a))*comp/7
        S['crina'].append(pts)
    for L in P['patas']:                                   # pelos longos sobre os cascos
        ei=(L['bol']-L['jo'])/np.linalg.norm(L['bol']-L['jo']); tr=V(ei[2],0,-ei[0]); tr=tr if tr[0]<0 else -tr
        for k in range(110):
            an=r.uniform(-2.4,2.4); la=V(0,1,0); n=tr*math.cos(an)+la*math.sin(an); x=L['bol']-ei*r.uniform(-.03,.13)+n*.045; comp=r.uniform(.09,.17); pts=[]
            dirf=lerp(ei,(L['casco']-L['bol'])/np.linalg.norm(L['casco']-L['bol']),.45)+n*.40+V(-.35*g,0,.12*g)+r.normal(size=3)*.09
            for i in range(5): w=i/4; pts.append((*x,.0075*(1-w)**.7+.0008)); x=x+(dirf-n*.35*w)*comp/4
            S['crina'].append(pts)
    return S

def render(P,saida,larg=900,amostras=40):
    import bpy, mathutils
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; col=s.collection
    def mat(nome,cor,metal=0,rug=.5,bump=0,esc=30,cor2=None,brilho=0):
        m=bpy.data.materials.new(nome); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']; b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rug
        tc=n.new('ShaderNodeTexCoord'); no=n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=esc; no.inputs['Detail'].default_value=9; no.inputs['Roughness'].default_value=.68; l.new(tc.outputs['Object'],no.inputs['Vector'])
        r=n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.36; r.color_ramp.elements[1].position=.66; r.color_ramp.elements[0].color=(*(cor2 or cor),1); r.color_ramp.elements[1].color=(*cor,1); l.new(no.outputs['Fac'],r.inputs['Fac']); l.new(r.outputs['Color'],b.inputs['Base Color'])
        if bump:
            bp=n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.012; l.new(no.outputs['Fac'],bp.inputs['Height']); l.new(bp.outputs['Normal'],b.inputs['Normal'])
        return m
    M={'corpo':mat('pelo',(.105,.088,.082),0,.36,.6,16,(.030,.025,.027)),'armadura':mat('aco',(.25,.25,.265),.92,.36,1.1,17,(.040,.028,.022)),'cascos':mat('casco',(.05,.04,.04),0,.4,.3),
       'manto':mat('manto',(.20,.017,.016),0,.8,.8,9,(.055,.006,.008)),'sela':mat('sela',(.13,.065,.038),0,.45,.5,20,(.035,.018,.012)),'fio':mat('fio',(.045,.038,.042),0,.36,0,8,(.016,.013,.016))}
    # patas e focinho escuros
    m=M['corpo']; n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']; ramp=[k for k in n if k.type=='VALTORGB'][0]; at=n.new('ShaderNodeAttribute'); at.attribute_name='esc'; mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs['B'].default_value=(.030,.025,.028,1); l.new(at.outputs['Fac'],mx.inputs['Factor']); l.new(ramp.outputs['Color'],mx.inputs['A']); l.new(mx.outputs['Result'],b.inputs['Base Color'])
    G=malhas(P)
    for nome,(v,t) in G.items():
        me=bpy.data.meshes.new(nome); me.from_pydata(v.tolist(),[],t.tolist()); me.update(); o=bpy.data.objects.new(nome,me); col.objects.link(o); me.materials.append(M[nome]); me.shade_smooth()
        if nome=='corpo':
            dj=np.full(len(v),9.); 
            for L in P['patas']:
                for a,bb in ((L['jo'],L['bol']),(L['bol'],L['casco'])): dj=np.minimum(dj,cone(v,a,bb,0,0))
            e=np.clip((.13-dj)/.06,0,1); fo=np.linalg.norm(v-P['foc'],axis=1); e=np.maximum(e,np.clip((.17-fo)/.10,0,1)); A=me.attributes.new('esc','FLOAT','POINT'); A.data.foreach_set('value',e.astype(np.float32))
        if nome in('corpo','armadura'): md=o.modifiers.new('s','SMOOTH'); md.factor=.5; md.iterations=3 if nome=='corpo' else 1
        if nome=='manto': md=o.modifiers.new('g','SOLIDIFY'); md.thickness=.008
    for nome,L in fios(P).items():
        cu=bpy.data.curves.new(nome,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=1.; cu.bevel_resolution=1
        for pts in L:
            sp=cu.splines.new('NURBS'); sp.points.add(len(pts)-1); sp.use_endpoint_u=True
            for q,k in zip(sp.points,pts): q.co=(k[0],k[1],k[2],1); q.radius=k[3]
        o=bpy.data.objects.new(nome,cu); cu.materials.append(M['fio']); col.objects.link(o)
    # olho em brasa e rebites
    hx=(P['foc']-P['nuca'])/.62; hd=V(-hx[2],0,hx[0]); hd=hd if hd[2]>0 else -hd
    em=bpy.data.materials.new('olho'); em.use_nodes=True; em.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(.03,.55,.95,1); em.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=1.0
    for sg in (1,-1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.021,location=tuple(P['nuca']+hx*.185+V(0,sg*.082,0)+hd*.036)); bpy.context.object.data.materials.append(em)
    s.render.engine='CYCLES'; s.cycles.samples=amostras; s.cycles.use_denoising=True; s.render.film_transparent=True; s.view_settings.view_transform='Standard'; s.view_settings.look='None'
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.10,.12,.16,1); w.node_tree.nodes['Background'].inputs[1].default_value=.9
    def luz(pos,alvo,e,cor,tam):
        L=bpy.data.lights.new('l','AREA'); L.energy=e; L.color=cor; L.size=tam; o=bpy.data.objects.new('l',L); col.objects.link(o); o.location=pos; o.rotation_euler=(mathutils.Vector(pos)-mathutils.Vector(alvo)).to_track_quat('Z','Y').to_euler()
    luz((1.6,-4.2,4.6),(0,0,1.2),470,(1,.95,.88),1.3); luz((-3.6,2.2,3.0),(0,0,1.3),520,(.45,.72,1),1.2); luz((3.8,1.8,2.4),(.6,0,1.3),260,(1,.62,.38),1.0)
    yaw=math.radians(YAW); d=mathutils.Vector((math.sin(yaw),-math.cos(yaw),math.sin(math.radians(5)))).normalized()
    c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=ESC; co=bpy.data.objects.new('c',c); col.objects.link(co); s.camera=co; alvo=mathutils.Vector((.0,0,1.36)); co.location=alvo+d*12; co.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    s.render.resolution_x=larg; s.render.resolution_y=int(larg*ASP); s.render.filepath=saida; s.render.image_settings.color_mode='RGBA'
    bpy.ops.render.render(write_still=True)
    from bpy_extras.object_utils import world_to_camera_view as wc
    pj=lambda q:(lambda k:[round(k.x,4),round(1-k.y,4)])(wc(s,co,mathutils.Vector(tuple(map(float,q)))))
    json.dump(dict(sela=pj(P['T']((-.02,0,1.50))),frente=pj(P['T']((.4,0,1.50))),chao=pj((0,0,0)),boca=pj(P['foc']),pitch=P['pitch'],px_m=1/ESC),open(saida[:-4]+'.json','w'))
YAW,ESC,ASP=24,4.0,.75
if __name__=='__main__':
    g,n,i,o=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
    render(pose(g,i/n),o,*(map(int,sys.argv[5:7])))
