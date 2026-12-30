"""Cenário do mapa em 2.5D: modela cada peça no Blender e dá o acabamento pintado do cavaleiro.
uso: python mundo3d.py <pasta> <nome> [nome...]   (sem nomes: lista as peças). 1 unidade = 100 do mapa."""
import sys,math,random,bpy,bmesh,mathutils,numpy as np
from mathutils import Vector as Ve, noise
PX=180; S=None; M={}; R=random.Random(1)
def limpar():
    global S,M,R
    bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; M={}; R=random.Random(4)
# ---------- materiais ----------
def mat(n,cor,cor2,rug=.8,metal=0,bump=.6,esc=5,tijolo=None,brilho=None,neve=False,telha=False):
    if n in M: return M[n]
    m=bpy.data.materials.new(n); m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; b=N['Principled BSDF']; b.inputs['Roughness'].default_value=rug; b.inputs['Metallic'].default_value=metal
    g=N.new('ShaderNodeNewGeometry'); no=N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=esc; no.inputs['Detail'].default_value=10; no.inputs['Roughness'].default_value=.66; L.new(g.outputs['Position'],no.inputs['Vector'])
    r=N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.34; r.color_ramp.elements[1].position=.68; r.color_ramp.elements[0].color=(*cor2,1); r.color_ramp.elements[1].color=(*cor,1); L.new(no.outputs['Fac'],r.inputs['Fac']); sai=r.outputs['Color']; alt=no.outputs['Fac']
    if tijolo or telha:
        sp=N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'],sp.inputs[0]); ad=N.new('ShaderNodeMath'); L.new(sp.outputs['X'],ad.inputs[0]); L.new(sp.outputs['Y'],ad.inputs[1]); cb=N.new('ShaderNodeCombineXYZ'); L.new(ad.outputs[0],cb.inputs['X']); L.new(sp.outputs['Z'],cb.inputs['Y'])
        br=N.new('ShaderNodeTexBrick'); br.inputs['Scale'].default_value=1; w,h=tijolo or telha; br.inputs['Brick Width'].default_value=w; br.inputs['Row Height'].default_value=h; br.inputs['Mortar Size'].default_value=h*.09; br.inputs['Mortar Smooth'].default_value=.6; br.inputs['Color1'].default_value=(1,1,1,1); br.inputs['Color2'].default_value=(.58,.56,.55,1); br.inputs['Mortar'].default_value=(.16,.15,.16,1); L.new(cb.outputs[0],br.inputs['Vector'])
        mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs['Factor'].default_value=1; L.new(sai,mx.inputs['A']); L.new(br.outputs['Color'],mx.inputs['B']); sai=mx.outputs['Result']
        s1=N.new('ShaderNodeMath'); s1.operation='MULTIPLY_ADD'; L.new(br.outputs['Fac'],s1.inputs[0]); s1.inputs[1].default_value=-.9; L.new(no.outputs['Fac'],s1.inputs[2]); alt=s1.outputs[0]
    if neve:
        sp=N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'],sp.inputs[0]); a=N.new('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; L.new(no.outputs['Fac'],a.inputs[0]); a.inputs[1].default_value=.16 if n=='mont' else .5; L.new(sp.outputs['Z'],a.inputs[2]); rr=N.new('ShaderNodeValToRGB'); rr.color_ramp.elements[0].position=.60 if n=='mont' else .50; rr.color_ramp.elements[1].position=.72 if n=='mont' else .62; L.new(a.outputs[0],rr.inputs['Fac'])
        mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; L.new(rr.outputs['Color'],mx.inputs['Factor']); L.new(sai,mx.inputs['A']); mx.inputs['B'].default_value=(.80,.88,.95,1); sai=mx.outputs['Result']
    L.new(sai,b.inputs['Base Color'])
    if bump: bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.03; L.new(alt,bp.inputs['Height']); L.new(bp.outputs['Normal'],b.inputs['Normal'])
    if brilho: b.inputs['Emission Color'].default_value=(*brilho[:3],1); b.inputs['Emission Strength'].default_value=brilho[3]
    M[n]=m; return m
NEVE=False
def pedra(): return mat('pedra',(.33,.31,.32),(.12,.11,.125),.85,0,.9,4,(.34,.15),neve=NEVE)
def laje(): return mat('laje',(.36,.34,.34),(.13,.12,.135),.85,0,.8,5,neve=NEVE)
def negra(): return mat('negra',(.085,.07,.08),(.022,.018,.024),.42,.1,.9,4,(.36,.17))
def obsid(): return mat('obsid',(.075,.06,.075),(.014,.011,.017),.2,.2,.9,3)
def madeira(): return mat('madeira',(.20,.115,.065),(.055,.03,.018),.75,0,1.,9,neve=NEVE)
def telha(): return mat('telha',(.13,.15,.21),(.045,.05,.08),.65,0,.9,6,telha=(.13,.10),neve=NEVE)
def telhaR(): return mat('telhaR',(.26,.085,.06),(.09,.025,.022),.7,0,.9,6,telha=(.13,.10))
def reboco(): return mat('reboco',(.44,.37,.29),(.20,.155,.12),.9,0,.6,6)
def ouro(): return mat('ouro',(.83,.52,.16),(.30,.15,.04),.3,1,.5,8)
def ferro(): return mat('ferro',(.30,.30,.32),(.06,.05,.05),.42,.9,.8,9)
def pano(): return mat('pano',(.42,.03,.035),(.15,.008,.012),.85,0,.5,7)
def panoC(): return mat('panoC',(.70,.62,.48),(.36,.29,.21),.85,0,.5,7)
def azul(): return mat('azul',(.05,.14,.34),(.015,.045,.13),.85,0,.5,7)
def verde(): return mat('verde',(.045,.22,.10),(.012,.075,.035),.85,0,.5,7)
def luzj(): return mat('luzj',(1,.55,.2),(1,.4,.1),.5,0,0,3,brilho=(1,.50,.14,2.1))
def lava(): return mat('lava',(1,.25,.05),(1,.12,.02),.5,0,0,3,brilho=(1,.20,.03,3.))
def casca(): return mat('casca',(.115,.095,.08),(.03,.024,.024),.9,0,1.2,8,neve=NEVE)
def folha(): return mat('folha',(.075,.13,.075),(.014,.03,.022),.9,0,1.2,9,neve=NEVE)
def gelo(): return mat('gelo',(.50,.80,.92),(.16,.42,.60),.12,.0,.5,3,brilho=(.12,.4,.55,.22))
def rocha(): return mat('rocha',(.24,.225,.235),(.075,.068,.08),.9,0,1.3,3,neve=NEVE)
# ---------- formas ----------
def ob(me,m,nome='o'):
    o=bpy.data.objects.new(nome,me); S.collection.objects.link(o); o.data.materials.append(m); return o
def acaba(o,bev=.018,desg=.012,sub=2,esc=.5):
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=2; b.limit_method='ANGLE'
    if desg:
        s=o.modifiers.new('s','SUBSURF'); s.subdivision_type='SIMPLE'; s.levels=s.render_levels=sub
        t=bpy.data.textures.new('t','CLOUDS'); t.noise_scale=esc; t.noise_depth=4; d=o.modifiers.new('d','DISPLACE'); d.texture=t; d.strength=desg*2.2; d.texture_coords='GLOBAL'
    return o
def caixa(x,y,z,w,d,h,m,rz=0,rx=0,ry=0,**k):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=(w,d,h),verts=bm.verts); me=bpy.data.meshes.new('c'); bm.to_mesh(me); o=ob(me,m); o.location=(x,y,z+h/2); o.rotation_euler=(rx,ry,rz); return acaba(o,**k)
def tubo(x,y,z,r1,r2,h,m,n=28,rx=0,ry=0,**k):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=n,radius1=r1,radius2=max(r2,.001),depth=h); me=bpy.data.meshes.new('t'); bm.to_mesh(me); o=ob(me,m); o.location=(x,y,z+h/2); o.rotation_euler=(rx,ry,0); acaba(o,**k); me.shade_smooth() if n>12 and h<r1*1.2 else None; return o
def bola(x,y,z,r,m,e=(1,1,1),desg=0,esc=.4):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=5 if desg else 4,radius=r); bmesh.ops.scale(bm,vec=e,verts=bm.verts); me=bpy.data.meshes.new('b'); bm.to_mesh(me); me.shade_smooth(); o=ob(me,m); o.location=(x,y,z)
    if desg: acaba(o,0,desg,0,esc)
    return o
def prisma(pts,y,d,m,**k):
    bm=bmesh.new(); f=bm.faces.new([bm.verts.new((p[0],y,p[1])) for p in pts]); e=bmesh.ops.extrude_face_region(bm,geom=[f]); bmesh.ops.translate(bm,vec=(0,d,0),verts=[v for v in e['geom'] if isinstance(v,bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new('p'); bm.to_mesh(me); return acaba(ob(me,m),**{'sub':0,'desg':0,**k})
def curva(pts,m,res=3):
    cu=bpy.data.curves.new('k','CURVE'); cu.dimensions='3D'; cu.bevel_depth=1; cu.bevel_resolution=res; cu.use_fill_caps=True; sp=cu.splines.new('POLY'); sp.points.add(len(pts)-1)
    for q,p in zip(sp.points,pts): q.co=(*p[:3],1); q.radius=p[3]
    return ob(cu,m)
def torno(x,z,perfil,m,y=0,n=48):
    bm=bmesh.new(); V=[[bm.verts.new((r*math.cos(a*2*math.pi/n),r*math.sin(a*2*math.pi/n),h)) for a in range(n)] for r,h in perfil]
    for i in range(len(V)-1):
        for a in range(n): bm.faces.new((V[i][a],V[i][(a+1)%n],V[i+1][(a+1)%n],V[i+1][a]))
    me=bpy.data.meshes.new('l'); bm.to_mesh(me); me.shade_smooth(); o=ob(me,m); o.location=(x,y,z); return o
def arco(x,w,h,e,m,y=0,d=.34,quebra=None,z=0):
    P=[(-w/2,0),(-w/2,h*.3),(-w/2,h*.58)]; n=12
    for i in range(1,n+1): a=i/n; P.append((-w/2*math.cos(a*math.pi/2)**.85,h*.58+h*.42*math.sin(a*math.pi/2)**1.0*(.86+.14*a)))
    def fora(p,i):
        q=P[min(i+1,len(P)-1)]; o=P[max(i-1,0)]; dx,dz=q[0]-o[0],q[1]-o[1]; l=math.hypot(dx,dz) or 1; return (p[0]-dz/l*e,p[1]+dx/l*e) if i<len(P)-1 else (0,p[1]+e*1.35)
    O=[fora(p,i) for i,p in enumerate(P)]; lado=lambda T,s:[(x+s*a,z+b) for a,b in T]
    for s in (1,-1):
        for i in range(len(P)-1):
            if quebra and s==quebra[0] and i>=quebra[1]: continue
            a,b=lado(P[i:i+2],s); c,dd=lado(O[i:i+2],s); prisma([a,b,dd,c],y-d/2,d,m,bev=.012,desg=.006,sub=2)
    for s in (1,-1): caixa(x+s*(w/2+e/2),y,z,e*1.5,d*1.25,.13,m); caixa(x+s*(w/2+e/2),y,z+h*.56,e*1.35,d*1.2,.08,m)
def ameias(x,y,z,w,d,m,n):
    p=w/(2*n-1)
    for i in range(n):
        for yy in ((-d/2+.06,d/2-.06)): caixa(x-w/2+p/2+i*2*p,y+yy,z,p,.12,p*1.1,m,bev=.012)
    k=max(2,round(d/(2*p)))
    for i in range(k):
        for s in(-1,1): caixa(x+s*(w/2-.06),y-d/2+d*(i+.5)/k,z,.12,p,p*1.1,m,bev=.012)
def janela(x,y,z,w,h,m=None,mold=None):
    P=[(x-w/2,z),(x+w/2,z),(x+w/2,z+h*.62),(x+w*.3,z+h*.86),(x,z+h),(x-w*.3,z+h*.86),(x-w/2,z+h*.62)]; prisma(P,y-.02,.05,m or luzj(),bev=0)
    if mold:
        c=(x,z+h*.45); Q=[(c[0]+(a-c[0])*1.38,c[1]+(b-c[1])*1.25) for a,b in P]; prisma(Q,y,.05,mold,bev=.008)
        caixa(x,y-.03,z,.018,.02,h*.95,mold,desg=0,bev=0)
def flamula(x,y,z,w,h,m,vento=0):
    bm=bmesh.new(); nx,nz=14,26; V=[]
    for j in range(nz+1):
        v=j/nz; l=[]
        for i in range(nx+1):
            u=i/nx; hh=h*(1-.20*(1-abs(2*u-1))); l.append(bm.verts.new((x-w/2+w*u+vento*v*v,y-.03*math.sin(u*11+v*3)*v-.04*v,z-hh*v)))
        V.append(l)
    for j in range(nz):
        for i in range(nx): bm.faces.new((V[j][i],V[j][i+1],V[j+1][i+1],V[j+1][i]))
    me=bpy.data.meshes.new('f'); bm.to_mesh(me); me.shade_smooth(); o=ob(me,m); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.012; caixa(x,y,z-.02,w*1.2,.035,.04,madeira(),desg=0,bev=.006); return o
def bandeira(x,y,z,h,m):
    tubo(x,y,z,.022,.014,h,madeira(),10,desg=0,bev=0); bola(x,y,z+h,.035,ouro()); bm=bmesh.new(); V=[]
    for j in range(9):
        l=[]
        for i in range(19): u=i/18; l.append(bm.verts.new((x+.02+.62*u,y+.06*math.sin(u*8)*u,z+h-.04-(.34*(1-.55*u))*j/8-.05*u+.03*math.sin(u*7))))
        V.append(l)
    for j in range(8):
        for i in range(18): bm.faces.new((V[j][i],V[j][i+1],V[j+1][i+1],V[j+1][i]))
    me=bpy.data.meshes.new('f'); bm.to_mesh(me); me.shade_smooth(); ob(me,m)
def torreR(x,y,r,h,m,tet=None,ht=1.2,jan=2,mj=None):
    tubo(x,y,0,r*1.12,r,h,m,32); tubo(x,y,h-.02,r*1.05,r*1.26,.2,m,32)
    if tet: torno(x,h+.16,[(r*1.42,0),(r*1.02,ht*.2),(r*.55,ht*.56),(r*.2,ht*.86),(.01,ht)],tet,y); bola(x,y,h+.2+ht,.035,ouro())
    else:
        for i in range(10): a=i*math.pi/5; caixa(x+math.cos(a)*r*1.12,y+math.sin(a)*r*1.12,h+.16,.16,.13,.2,m,rz=a+math.pi/2,bev=.012)
    for i in range(jan): janela(x+(-.12 if i%2 else .1)*r*2,y-r*1.06,h*(.36+.3*i),.12,.27,mj,laje())
def escudo(x,y,z,s):
    f=lambda k:[(x-s*k,z+s*.95*k),(x-s*.5*k,z+s*1.0*k),(x,z+s*1.18*k),(x+s*.5*k,z+s*1.0*k),(x+s*k,z+s*.95*k),(x+s*.98*k,z-s*.1*k),(x+s*.72*k,z-s*.72*k),(x+s*.35*k,z-s*1.08*k),(x,z-s*1.3*k),(x-s*.35*k,z-s*1.08*k),(x-s*.72*k,z-s*.72*k),(x-s*.98*k,z-s*.1*k)]
    prisma(f(1),y,.10*s+.03,ouro(),bev=.03*s+.005); prisma(f(.84),y-.03*s-.01,.06,pano(),bev=.01)
    for q in(1,-1): espada(x-q*s*.44,y-.10*s-.02,z-s*.50,s*1.35,q*.72)
def espada(x,y,z,l,a):
    ca,sa=math.cos(a),math.sin(a); T=lambda p:(x+p[0]*ca+p[1]*sa,z-p[0]*sa+p[1]*ca); e=l*.055
    prisma([T(p) for p in((-e,0),(e,0),(e,l*.84),(0,l),(-e,l*.84))],y-e*.25,e*.5,mat('lam',(.72,.76,.82),(.36,.40,.46),.22,1,.2,9),bev=e*.4)
    prisma([T(p) for p in((-l*.17,-.0),(l*.17,-.0),(l*.17,l*.05),(-l*.17,l*.05))],y-e*.6,e*1.2,ouro(),bev=.006); a0=T((0,0)); a1=T((0,-l*.22)); curva([(a0[0],y,a0[1],e*.6),(a1[0],y,a1[1],e*.6)],madeira()); bola(a1[0],y,a1[1],e*1.1,ouro())
def coroa(x,y,z,r,m):
    torno(x,z,[(r*.92,0),(r,0),(r*1.02,r*.32),(r*.94,r*.32),(r*.92,0)],m,y)
    for i in range(8): a=i*math.pi/4+.2; tubo(x+math.cos(a)*r*.97,y+math.sin(a)*r*.97,z+r*.28,r*.2,.004,r*.75,m,8,desg=0,bev=0); bola(x+math.cos(a)*r*.99,y+math.sin(a)*r*.99,z+r*1.03,r*.085,m)
def arvore(x,y,h,r,sem,inc=0,neve=False):
    q=random.Random(sem); L=[]
    def ramo(p,d,l,r,n):
        pts=[(*p,r)]; k=7
        for i in range(k):
            d=(d+Ve((q.gauss(0,.16),q.gauss(0,.12),q.gauss(.03,.11)))).normalized(); p=p+d*l/k; pts.append((*p,r*(1-.45*(i+1)/k)))
            if n and i>=2 and q.random()<.52: s=q.choice((-1,1)); ramo(p.copy(),(d+Ve((s*q.uniform(.6,1.2),q.uniform(-.5,.5),q.uniform(-.1,.5)))).normalized(),l*q.uniform(.45,.68),r*(1-.45*i/k)*.58,n-1)
        if n: 
            for s in(1,-1): ramo(p.copy(),(d+Ve((s*q.uniform(.4,.9),q.uniform(-.4,.4),q.uniform(-.05,.4)))).normalized(),l*q.uniform(.55,.75),r*.52,n-1)
        curva(pts,casca(),2)
    ramo(Ve((x,y,-.05)),Ve((inc,0,1)).normalized(),h*.52,r,3)
    for i in range(6): a=i*1.05+q.random(); curva([(x+math.cos(a)*r*.3,y+math.sin(a)*r*.3,r*1.5,r*.55),(x+math.cos(a)*r*1.4,y+math.sin(a)*r*1.4,r*.4,r*.42),(x+math.cos(a)*r*3,y+math.sin(a)*r*3,-.03,r*.1)],casca(),2)
def pinheiro(x,y,h,r,sem=0):
    tubo(x,y,0,.07,.04,h*.4,casca(),10,desg=0); n=8; q=random.Random(sem)
    for i in range(n):
        u=i/n; rr=r*(1-u*.88); z=h*(.13+.82*u); o=torno(x+q.gauss(0,.015),z,[(rr*.15,-.02),(rr*1.0,-rr*.42),(rr*.62,.02),(rr*.28,h*.10),(.012,h*.22)],folha(),y,64)
        me=o.data
        for v in me.vertices: a=math.atan2(v.co.y,v.co.x); k=1+.20*math.sin(a*9+i*2)+.10*math.sin(a*23+i); v.co.x*=k; v.co.y*=k; v.co.z-=abs(math.sin(a*4.5+i))*.05
        acaba(o,0,.035,1,.12)
def cipreste(x,y,h,r):
    o=torno(x,0,[(r*.3,.05),(r*.85,h*.12),(r,h*.3),(r*.86,h*.55),(r*.5,h*.8),(.02,h)],folha(),y,64); acaba(o,0,.10,2,.14); tubo(x,y,-.02,.05,.05,.15,casca(),8,desg=0)
def rochedo(x,y,r,m=None,e=(1.3,1,.8)): bola(x,y,r*e[2]*.45,r,m or rocha(),e,r*.34,r*1.3)
def casa(x,y,w,d,h,ht,tet=None,jan=((-.25,.3),(.25,.3),(0,.75)),porta=True):
    caixa(x,y,0,w*1.03,d*1.03,.16,pedra()); caixa(x,y,.12,w,d,h-.12,reboco()); t=tet or telha(); b=w*.62
    prisma([(x-w/2,h),(x+w/2,h),(x,h+ht*.95)],y-d/2,d,reboco(),bev=0)
    for s in(1,-1):
        A=Ve((x+s*b,0,h-.12*ht/w*2)); B=Ve((x,0,h+ht)); n=(B-A); prisma([(A.x,A.z),(B.x,B.z),(B.x,B.z+.09),(A.x+s*.04,A.z+.09)],y-d/2-.10,d+.20,t,bev=.01,desg=.006,sub=3)
    q=y-d/2-.02
    for xx in(-w/2+.03,w/2-.03,0): caixa(x+xx,q,.14,.06,.05,h-.14,madeira(),desg=.004)
    for zz in(.14,h*.55,h-.05): caixa(x,q,zz,w,.05,.06,madeira(),desg=.004)
    for s in(1,-1): L=math.hypot(w/2,h*.4); caixa(x+s*w*.25,q-.005,h*.75-L/2,.05,.04,L,madeira(),ry=s*math.atan2(w/2,h*.4),desg=.004)
    for a,b2 in jan: janela(x+a*w,q-.03,b2*h,.15,.26,None,madeira())
def casaT(x,y,w,d,h,ht,**k): casa(x,y,w,d,h,ht,**k)
# ---------- peças ----------
P={}
def peca(nome,w,h,neve=False,yaw=16):
    def dec(f): P[nome]=(f,w,h,neve,yaw); return f
    return dec
@peca('cidadela0',2.0,4.6)
def _(): torreR(0,0,.52,2.6,pedra(),telha(),1.5,3); torreR(.68,.35,.27,1.7,pedra(),telha(),.8,1)
@peca('cidadela1',2.4,3.4)
def _(): caixa(0,0,0,1.15,1.0,2.4,pedra()); caixa(0,0,2.36,1.35,1.2,.16,laje()); ameias(0,0,2.5,1.35,1.2,pedra(),4); janela(-.2,-.51,1.5,.14,.32,None,laje()); janela(.25,-.51,.8,.14,.32,None,laje()); flamula(0,-.56,2.2,.36,1.0,pano())
@peca('cidadela2',4.2,2.6)
def _():
    caixa(0,0,0,3.7,.5,1.45,pedra()); ameias(0,0,1.44,3.7,.5,pedra(),9); caixa(0,-.3,0,1.05,.3,1.75,pedra()); prisma([(-.3,0),(.3,0),(.3,.75),(.16,1.02),(0,1.14),(-.16,1.02),(-.3,.75)],-.50,.1,madeira(),bev=.01); ameias(0,-.3,1.74,1.05,.35,pedra(),3)
    for s in(1,-1): flamula(s*1.15,-.28,1.3,.3,.75,pano())
@peca('cidadela3',1.9,2.6)
def _(): cipreste(-.5,0,2.0,.25); cipreste(.05,.2,2.4,.28); cipreste(.55,-.05,1.6,.22)
@peca('portao0',1.9,2.6)
def _(): arco(0,.95,2.05,.24,pedra()); rochedo(.7,-.2,.14); rochedo(-.75,-.1,.1)
@peca('portao1',2.6,2.5)
def _(): arco(-.45,.85,1.9,.22,pedra(),quebra=(1,8)); caixa(.85,0,0,.9,.36,.75,pedra()); caixa(.7,0,.74,.4,.34,.3,pedra()); [rochedo(R.uniform(-.2,1.1),-.35,R.uniform(.07,.16)) for _ in range(6)]
@peca('portao2',2.3,2.4)
def _():
    for x,h in((-.75,1.9),(0,1.1),(.72,2.1)): caixa(x,0,0,.5,.5,.16,laje()); tubo(x,0,.15,.19,.16,h-.3,laje(),20); (h>1.5) and caixa(x,0,h-.15,.46,.46,.14,laje())
    caixa(.72,0,2.1,.6,.5,.16,laje(),ry=.05); tubo(.1,-.35,.02,.15,.15,.7,laje(),20,ry=1.5)
@peca('portao3',2.4,2.2)
def _(): caixa(0,0,0,1.9,.55,1.2,pedra()); ameias(0,0,1.19,1.9,.55,pedra(),5); janela(-.45,-.29,.45,.13,.36,None,laje()); janela(.45,-.29,.45,.13,.36,None,laje()); rochedo(-.9,-.35,.18)
@peca('selvagens0',3.2,3.2)
def _(): arvore(0,0,2.7,.17,5)
@peca('selvagens1',3.2,3.0)
def _(): arvore(.2,0,2.4,.20,11,-.35); rochedo(-.6,-.1,.2)
@peca('selvagens2',2.8,2.6)
def _(): arvore(-.3,0,1.9,.12,23,.2); arvore(.6,.2,1.5,.09,31)
@peca('selvagens3',2.4,1.7)
def _():
    rochedo(-.2,.1,.5); rochedo(.5,0,.3)
    c=mat('cog',(.10,.36,.30),(.03,.12,.12),.5,0,.3,6,brilho=(.08,.55,.42,.5))
    for x,h,r in((-.75,.9,.32),(.1,.62,.2),(.85,.75,.26)): tubo(x,-.3,0,.05,.035,h,panoC(),12,desg=0); torno(x,h-.05,[(.03,0),(r,-.04),(r*.92,.06),(r*.55,.17),(.01,.22)],c,-.3)
@peca('cidade0',2.2,3.0)
def _(): casa(0,0,1.25,1.1,1.45,1.05); caixa(.32,.2,1.6,.2,.2,.85,pedra())
@peca('cidade1',2.4,3.4)
def _(): casa(-.25,0,1.0,1.0,1.95,.95,telhaR(),((-.25,.28),(.25,.62),(-.25,.62))); casa(.62,.25,.8,.9,1.15,.7,None,((0,.4),))
@peca('cidade2',1.9,4.8)
def _(): caixa(0,0,0,.85,.85,2.5,pedra()); caixa(0,0,2.45,1.0,1.0,.14,laje()); torno(0,2.56,[(.68,0),(.42,.45),(.2,1.1),(.01,1.9)],telha(),0,4).rotation_euler=(0,0,math.pi/4); bola(0,0,4.48,.05,ouro()); [janela(0,-.44,z,.2,.42,None,laje()) for z in(.9,1.75)]
@peca('cidade3',2.6,2.6)
def _(): casa(0,0,1.7,1.1,1.05,.95,telhaR(),((-.32,.35),(.32,.35),(0,.98))); caixa(-.5,.2,1.2,.22,.22,.9,pedra())
@peca('obsidiana0',2.2,3.8)
def _():
    torreR(0,0,.46,2.7,negra(),None,1,3,lava())
    for i in range(7): a=i*.9; tubo(math.cos(a)*.6,math.sin(a)*.6,2.75,.09,.003,.62,obsid(),6,rx=-math.sin(a)*.3,ry=math.cos(a)*.3,desg=0)
@peca('obsidiana1',2.8,3.0)
def _():
    for x,h,r,i in((-.7,1.5,.3,-.12),(-.2,2.5,.4,.05),(.45,1.9,.34,.16),(.95,1.0,.24,.3),(-1.05,.8,.2,-.3)): tubo(x,R.uniform(-.2,.2),-.1,r,.004,h,obsid(),6,ry=i,bev=.01,desg=.03)
    for k in range(5): x=R.uniform(-.8,.8); curva([(x+.05*math.sin(j*.7+k)+.025*math.sin(j*2.3+k),-.46+.012*j,.0+j*.055,.017-.0012*j) for j in range(14)],lava())
@peca('obsidiana2',2.8,2.2)
def _(): caixa(0,0,0,2.2,.6,1.2,negra()); [tubo(-1+i*.33,-.1,1.15,.10,.003,.55,obsid(),6,desg=0) for i in range(7)]; [janela(x,-.31,.35,.17,.5,lava(),obsid()) for x in(-.6,0,.6)]
@peca('obsidiana3',2.6,1.6)
def _():
    m=mat('rlav',(.09,.06,.065),(.02,.014,.018),.7,0,1.4,3); rochedo(-.4,0,.6,m,(1.2,1,.95)); rochedo(.55,-.1,.42,m)
    for k in range(7): x=R.uniform(-.9,.7); curva([(x+.07*math.sin(j*1.7+k),-.62,.02+j*.09,.02-.003*j) for j in range(5)],lava())
@peca('picos0',2.2,3.4,True)
def _(): pinheiro(0,0,2.9,.72,1)
@peca('picos1',2.6,2.6,True)
def _(): pinheiro(-.5,0,2.0,.52,2); pinheiro(.5,.2,1.5,.42,3)
@peca('picos2',2.4,2.5)
def _():
    for x,h,r,i in((-.55,1.2,.2,-.2),(-.1,2.1,.26,.02),(.35,1.5,.22,.18),(.75,.8,.16,.35),(-.85,.7,.14,-.38)): o=torno(x,-.1,[(r*.7,0),(r,h*.35),(r*.86,h*.74),(.005,h)],gelo(),R.uniform(-.15,.15),6); o.rotation_euler=(0,i,.3+x); o.data.shade_flat(); acaba(o,.012,0)
@peca('picos3',2.8,2.0,True)
def _(): rochedo(-.3,0,.75,None,(1.2,1,1.05)); rochedo(.7,-.1,.45)
# portal entre as terras e pira
@peca('fronteira',3.8,3.9)
def _():
    for s in(1,-1): caixa(s*1.24,0,0,.62,.62,3.0,pedra()); caixa(s*1.24,0,0,.78,.78,.2,laje()); caixa(s*1.24,0,2.96,.76,.76,.14,laje()); ameias(s*1.24,0,3.08,.74,.74,pedra(),3); flamula(s*1.24,-.36,2.55,.36,1.15,pano())
    prisma([(-.94,2.95),(-.94,2.15),(-.75,2.45),(-.4,2.68),(0,2.8),(.4,2.68),(.75,2.45),(.94,2.15),(.94,2.95)],-.2,.4,pedra(),bev=.01); caixa(0,0,2.9,1.95,.5,.12,laje())
@peca('pira',.7,1.05)
def _(): tubo(0,0,0,.2,.12,.08,laje(),12); tubo(0,0,.06,.045,.035,.5,ferro(),10,desg=0); torno(0,.54,[(.04,0),(.15,.06),(.21,.20),(.18,.20),(.12,.08),(0,.05)],ferro())
@peca('fogueira',.9,.6)
def _(): [rochedo(math.cos(a)*.27,math.sin(a)*.2,.065) for a in[i*.785 for i in range(8)]]; [curva([(math.cos(a)*.2,math.sin(a)*.15,.04,.035),(-math.cos(a)*.05,0,.26,.028)],madeira()) for a in(.4,1.7,2.9,4.1,5.4)]; bola(0,0,.05,.12,lava(),(1.2,1,.5))
@peca('andaime',2.9,2.4)
def _():
    m=madeira()
    for x in(-1.14,1.14):
        for y in(-.2,.35): tubo(x,y,0,.04,.035,2.05,m,8,desg=0)
        for z in(.8,1.6): caixa(x,.07,z,.62,.68,.05,m,desg=.004)
        curva([(x-.0,-.22,.05,.024),(x+.28*(1 if x<0 else -1),-.22,.8,.024)],m); curva([(x+.25,-.22,.85,.024),(x-.25,-.22,1.6,.024)],m)
# ---------- marcos ----------
@peca('arena',3.8,2.6)
def _():
    for i in range(-2,3): arco(i*.6,.36,.95,.13,pedra(),d=.4)
    caixa(0,0,1.06,3.1,.5,.13,laje())
    for i in range(-2,3): 
        if i<2: arco(i*.6+.06,.30,.62,.12,pedra(),d=.36,z=1.18)
    caixa(-.24,0,1.88,2.5,.44,.11,laje()); espada(-.34,-.42,.12,1.0,.55); espada(.34,-.42,.12,1.0,-.55)
@peca('podio',2.8,1.2)
def _(): caixa(-.64,0,0,.68,.62,.46,laje()); caixa(.64,0,0,.68,.62,.32,laje()); caixa(0,0,0,.66,.7,.78,laje()); caixa(0,0,.76,.74,.78,.07,ouro(),desg=0); escudo(0,-.40,.38,.17)
@peca('mercado',3.0,2.4)
def _():
    m=madeira(); [tubo(x,y,0,.045,.04,1.45,m,8,desg=0) for x in(-.9,.9) for y in(-.3,.45)]
    caixa(0,-.3,.0,1.75,.4,.5,m); caixa(0,-.33,.5,1.95,.5,.05,m)
    for i in range(9):
        a=-1.08+i*.24; prisma([(0,0),(1,0),(1,1)],0,.01,m).hide_render=True; bm=bmesh.new(); k=pano() if i%2==0 else panoC(); V=[]
        for j in range(9): u=j/8; V.append([bm.verts.new((( a+.24*q)*(1-.22*(1-u)),.5-1.15*u-.02*math.sin(q*math.pi),1.86-.52*u-.10*math.sin(u*math.pi)-(.12*math.sin(q*math.pi) if j==8 else 0))) for q in(0,.25,.5,.75,1)])
        for j in range(8):
            for q in range(4): bm.faces.new((V[j][q],V[j][q+1],V[j+1][q+1],V[j+1][q]))
        me=bpy.data.meshes.new('t'); bm.to_mesh(me); me.shade_smooth(); s=ob(me,k).modifiers.new('s','SOLIDIFY'); s.thickness=.015
    for x,c in((-.6,(.6,.03,.03)),(-.3,(.03,.15,.6)),(0,(.03,.45,.12))): v=mat('v%s'%x,c,c,.1,0,0,3,brilho=(*c,.8)); bola(x,-.42,.67,.11,v); tubo(x,-.42,.75,.035,.035,.1,v,10,desg=0); tubo(x,-.42,.84,.045,.04,.05,m,10,desg=0)
    [tubo(.35+R.uniform(0,.42),-.42+R.uniform(-.1,.1),.55+.02*i,.055,.055,.018,ouro(),14,desg=0,bev=0) for i in range(12)]; tubo(1.05,-.45,0,.19,.19,.42,m,14); caixa(-1.1,-.4,0,.35,.35,.33,m); luzj(); bola(-.72,-.45,1.2,.07,luzj())
@peca('bau',2.6,2.1)
def _():
    caixa(0,0,0,2.1,1.0,.18,laje()); caixa(0,0,.17,1.65,.85,.17,laje()); m=madeira(); o=ouro(); caixa(0,0,.34,1.15,.62,.5,m)
    for x in(-.5,-.17,.17,.5): caixa(x,0,.33,.075,.65,.52,o,desg=0)
    caixa(0,0,.80,1.2,.66,.055,o,desg=0); caixa(0,-.34,.62,.2,.05,.22,o,desg=0)
    torn=[(math.cos(a)*.31,math.sin(a)*.31) for a in [i*math.pi/10 for i in range(11)]]
    for i in range(10):
        a,b=torn[i],torn[i+1]; bm=bmesh.new(); 
        q=[bm.verts.new((sx*.575,.32+(-.0)+p[1]*.95,.86+(.31+p[0]*1.0))) for sx,p in((-1,a),(1,a),(1,b),(-1,b))]; bm.faces.new(q); me=bpy.data.meshes.new('t'); bm.to_mesh(me); s=ob(me,m).modifiers.new('s','SOLIDIFY'); s.thickness=.05
    for x in(-.5,.5): curva([(x,.32+p[1]*.98+.02,1.17+p[0]*1.03,.03) for p in torn],o)
    r=random.Random(3)
    for i in range(170): x=r.uniform(-.5,.5); y=r.uniform(-.25,.25); h=.86+.22*(1-(x/.55)**2)*(1-(y/.35)**2)*r.uniform(.5,1); tubo(x,y,h,.05,.05,.014,o,12,rx=r.gauss(0,.5),ry=r.gauss(0,.5),desg=0,bev=0)
    for i in range(14): tubo(r.uniform(-.9,.9),-.38-r.random()*.15,.19,.05,.05,.014,o,12,desg=0,bev=0)
    bola(.2,-.2,1.12,.06,mat('rubi',(.7,.02,.05),(.4,.01,.02),.05,0,0,3,brilho=(.7,.02,.05,.6))); bola(-.22,-.15,1.1,.05,mat('saf',(.03,.2,.8),(.01,.1,.4),.05,0,0,3,brilho=(.03,.2,.8,.6)))
@peca('armario',2.9,2.6)
def _():
    m=madeira(); o=ouro(); caixa(0,0,0,2.3,.95,.14,laje()); caixa(0,.27,.13,1.3,.06,1.9,m); [caixa(x,0,.13,.08,.6,1.9,m) for x in(-.65,.65)]; caixa(0,0,.13,1.3,.6,.08,m); caixa(0,0,1.98,1.5,.72,.1,m); caixa(0,-.02,2.06,1.36,.6,.05,o,desg=0)
    caixa(0,.02,.13,.05,.5,1.86,m); [caixa(x,.02,z,.6,.5,.045,m) for x in(-.32,.32) for z in(.72,1.36)]
    for s in(1,-1): caixa(s*.88,-.42,.13,.07,.52,1.86,m,rz=s*.62); [caixa(s*.88,-.42,z,.085,.54,.05,o,rz=s*.62,desg=0) for z in(.35,1.7)]
    escudo(-.32,-.16,1.06,.2); espada(.22,-.18,1.52,.42,.75+math.pi/2-.75); coroa(-.32,-.1,1.44,.15,o); bola(.32,-.1,.93,.13,ferro(),(1,1,1.1)); tubo(.32,-.1,.76,.09,.11,.1,ferro(),14); espada(-.44,-.18,.28,.42,.35); espada(-.2,-.18,.28,.42,-.35)
    bola(.2,-.12,.33,.09,mat('pv',(.6,.03,.03),(.6,.03,.03),.1,0,0,3,brilho=(.6,.03,.03,.7))); bola(.45,-.12,.33,.09,mat('pa',(.03,.2,.65),(.03,.2,.65),.1,0,0,3,brilho=(.03,.2,.65,.7))); [tubo(x,-.12,.4,.03,.03,.08,madeira(),10,desg=0) for x in(.2,.45)]
@peca('ampulheta',2.3,2.7)
def _():
    o=ouro(); m=madeira(); caixa(0,0,0,1.7,.9,.18,laje()); caixa(0,0,.16,1.25,.75,.14,pedra()); torno(0,.29,[(.50,0),(.54,.04),(.50,.12),(0,.12)],o); torno(0,2.15,[(0,0),(.50,0),(.54,.08),(.50,.12),(.2,.2),(0,.22)],o)
    [torno(math.cos(a)*.44,.40,[(.05,0),(.03,.2),(.055,.85),(.03,1.5),(.05,1.76)],m,math.sin(a)*.44,16) for a in(.5,2.07,3.64,5.2)]
    v=mat('vidro',(.42,.60,.72),(.30,.46,.58),.06,0,0,3,brilho=(.25,.42,.55,.25)); torno(0,.41,[(.30,0),(.36,.14),(.35,.38),(.20,.68),(.045,.86),(.20,1.04),(.35,1.34),(.36,1.58),(.30,1.74)],v)
    a=mat('areia',(1,.62,.22),(.9,.5,.15),.8,0,0,3,brilho=(1,.5,.12,.6)); torno(0,.41,[(.365,.02),(.372,.14),(.30,.30),(.12,.42),(0,.46)],a); torno(0,.41,[(.052,.86),(.21,1.03),(.33,1.24),(0,1.26)],a)
@peca('brasao',2.4,2.9)
def _(): caixa(0,0,0,1.6,.9,.2,laje()); caixa(0,0,.18,1.2,.7,.2,laje()); caixa(0,0,.36,.6,.42,.42,pedra()); escudo(0,0,1.62,.72)
@peca('pergaminho',2.3,2.6)
def _():
    m=madeira(); [caixa(x,0,0,.12,.12,1.95,m) for x in(-.76,.76)]; caixa(0,.02,.35,1.5,.07,1.5,m)
    for s in(1,-1): prisma([(s*1.02,1.85),(0,2.3),(0,2.4),(s*1.04,1.94)],-.28,.6,telha(),bev=.01,desg=.005,sub=3)
    g=mat('perg',(.72,.56,.34),(.44,.30,.15),.9,0,.3,7); caixa(0,-.06,.52,1.16,.02,1.2,g,desg=.012); [tubo(0,-.08,z-.62,.055,.055,1.28,g,16,ry=math.pi/2,desg=0) for z in(.52,1.72)]
    for i,c in enumerate(((.42,.45,.5),(.08,.42,.14),(.07,.2,.62),(.30,.08,.55),(.75,.38,.05),(.65,.05,.2))): w=.92-i*.13; caixa(-.46+w/2,-.09,1.48-i*.165,w,.015,.075,mat('b%d'%i,c,tuple(q*.6 for q in c),.8,0,.2,8),desg=0,bev=.004)
@peca('corvos',1.8,3.0)
def _(): torreR(0,0,.38,1.6,pedra(),telha(),.95,3); caixa(.42,-.1,1.05,.35,.3,.05,madeira()); curva([(.25,-.3,1.7,.02),(.75,-.35,1.72,.02)],madeira())
@peca('degraus',2.6,2.3)
def _():
    for i,h in enumerate((.62,1.12,1.66)): x=-.66+i*.66; caixa(x,0,0,.6,.6,h,pedra()); caixa(x,0,h-.02,.68,.68,.08,laje()); caixa(x,-.31,h-.52,.42,.04,.36,laje())
@peca('portais',3.6,2.6)
def _():
    for i,h in enumerate((1.5,1.95,1.5)): arco((i-1)*1.08,.72,h,.16,pedra(),d=.36); caixa((i-1)*1.08,-.1,0,1.2,.6,.07,laje())
@peca('ninho',2.6,2.7)
def _():
    q=random.Random(8); curva([(-.05,0,-.05,.26),(.02,0,.35,.17),(-.1,0,.8,.14),(0,0,1.3,.17)],casca()); [curva([(0,0,.2,.1),(math.cos(a)*.35,math.sin(a)*.3,.03,.07),(math.cos(a)*.6,math.sin(a)*.5,-.03,.01)],casca()) for a in(0,1.2,2.4,3.6,4.9)]
    curva([(0,0,.9,.1),(.45,0,1.1,.07),(.78,0,1.5,.05),(.86,0,1.95,.03)],casca()); curva([(-.05,0,1.0,.09),(-.45,.1,1.2,.06),(-.7,.1,1.7,.03)],casca())
    for i in range(170): a=q.uniform(0,6.28); r=q.uniform(.40,.60); z=1.28+q.uniform(0,.26)*(r/.5)**2; b=a+q.uniform(.5,1.1); curva([(math.cos(a)*r,math.sin(a)*r*.8,z,.014),(math.cos((a+b)/2)*r*1.06,math.sin((a+b)/2)*r*.85,z+q.uniform(-.03,.05),.016),(math.cos(b)*r,math.sin(b)*r*.8,z+q.uniform(-.03,.05),.008)],madeira(),1)
    for x,c in((-.24,(.55,.75,.62)),(.03,(.30,.55,.75)),(.29,(.75,.42,.36))): bola(x,-.05,1.60,.155,mat('ovo%s'%x,c,tuple(k*.45 for k in c),.35,0,.2,14),(1,1,1.35))
    p=mat('pena',(.03,.03,.045),(.008,.008,.014),.35,0,.6,20); bola(.86,-.05,2.12,.13,p,(.85,.8,1.35)); bola(.78,-.07,2.34,.085,p); tubo(.66,-.07,2.31,.03,.002,.13,ferro(),8,ry=-1.5,desg=0); caixa(.98,-.03,1.82,.09,.05,.28,p,ry=-.45); bola(.74,-.145,2.36,.014,lava())
def fundir(partes,m,desg=.008,voxel=.012):   # junta elipsoides e cápsulas numa pele só
    bm=bmesh.new()
    for a,b,r1,r2 in partes:
        a,b=Ve(a),Ve(b); n=max(2,int((b-a).length/.02)+1)
        for i in range(n): u=i/(n-1); bmesh.ops.create_icosphere(bm,subdivisions=3,radius=r1+(r2-r1)*u,matrix=mathutils.Matrix.Translation(a.lerp(b,u)))
    me=bpy.data.meshes.new('f'); bm.to_mesh(me); o=ob(me,m); r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=voxel; r.use_smooth_shade=True; s=o.modifiers.new('s','SMOOTH'); s.factor=.6; s.iterations=9
    if desg: t=bpy.data.textures.new('t','CLOUDS'); t.noise_scale=.05; d=o.modifiers.new('d','DISPLACE'); d.texture=t; d.strength=desg*2; d.texture_coords='GLOBAL'
    return o
@peca('raposa',1.3,1.05)
def _():   # sentada, olhando para a esquerda
    l=mat('pelo',(.62,.20,.035),(.30,.075,.015),.85,0,.9,16); b=mat('peloB',(.80,.72,.60),(.50,.42,.33),.9,0,.8,16); p=mat('peloP',(.05,.035,.035),(.015,.01,.012),.6,0,.6,16)
    fundir([((.14,0,.17),(.05,0,.30),.165,.15),((.05,0,.30),(-.06,0,.50),.15,.095),((-.06,0,.50),(-.11,0,.66),.09,.10),((-.12,-.05,.67),(-.12,.05,.67),.105,.105),((-.20,0,.64),(-.33,0,.60),.065,.026),((.15,-.12,.15),(.03,-.15,.08),.12,.06),((.15,.12,.15),(.03,.15,.08),.12,.06),((-.07,-.06,.40),(-.13,-.075,.16),.06,.036),((-.07,.06,.40),(-.13,.075,.16),.06,.036)],l)
    fundir([((-.10,-.01,.50),(-.09,0,.32),.075,.055),((-.22,-.01,.605),(-.30,0,.58),.045,.022),((-.15,-.075,.625),(-.17,-.04,.60),.05,.05)],b)
    fundir([((-.13,-.075,.17),(-.145,-.075,.03),.037,.034),((-.145,-.075,.025),(-.19,-.075,.02),.034,.028),((-.13,.075,.17),(-.145,.075,.03),.037,.034),((-.145,.075,.025),(-.19,.075,.02),.034,.028),((.03,-.17,.035),(-.05,-.17,.022),.04,.028)],p,.003)
    fundir([((.24,-.02,.08),(.40,-.10,.09),.05,.10),((.40,-.10,.09),(.52,-.13,.24),.10,.115),((.52,-.13,.24),(.52,-.11,.42),.115,.08)],l,.014); fundir([((.52,-.11,.42),(.45,-.10,.56),.082,.012)],b,.012)
    for y in(-.075,.075): tubo(-.085,y,.735,.055,.006,.17,l,12,rx=-y*2.2,desg=0,bev=0); tubo(-.105,y-.012,.755,.034,.004,.11,p,12,rx=-y*2.2,desg=0,bev=0)
    bola(-.352,-.005,.607,.021,p); bola(-.205,-.072,.692,.017,mat('olho',(1,.6,.1),(1,.5,.1),.1,0,0,3,brilho=(1,.55,.1,.8))); bola(-.216,-.083,.692,.009,p)
@peca('sino',2.3,2.8)
def _(): caixa(0,0,0,1.9,.8,.12,laje()); arco(0,1.05,2.1,.2,pedra(),d=.5,z=.1); caixa(0,0,1.86,.95,.1,.1,madeira())
@peca('sinoso',1.0,1.1)
def _(): torno(0,.10,[(.40,0),(.42,.03),(.35,.16),(.26,.45),(.22,.62),(.12,.72),(.01,.74)],ouro()); bola(0,0,.12,.085,ferro()); torno(0,.80,[(.05,0),(.06,.05),(.02,.1)],ferro()); [torno(0,.10+z,[(r,0),(r+.02,.02),(r,.04)],ouro()) for z,r in((.12,.37),(.5,.255))]
@peca('chefes',3.8,.8)
def _(): caixa(-1.08,0,0,1.08,.66,.26,laje()); caixa(0,0,0,1.04,.7,.40,laje()); caixa(1.14,0,0,1.12,.66,.26,laje())
@peca('taverna',3.0,2.7)
def _():
    casa(-.1,0,1.75,1.1,1.0,1.0,telhaR(),((-.30,.32),(.30,.32),(0,1.12))); caixa(-.62,.2,1.1,.24,.24,1.05,pedra()); prisma([(-.27,.1),(.07,.1),(.07,.58),(-.1,.72),(-.27,.58)],-.62,.06,madeira(),bev=.01); m=madeira(); curva([(.8,-.5,1.0,.025),(1.3,-.5,1.0,.025)],m); caixa(1.14,-.5,.60,.32,.05,.32,m); torno(1.14,.66,[(.0,0),(.075,0),(.08,.15),(.07,.15),(0,.02)],ouro(),-.55); tubo(-1.15,-.45,0,.17,.17,.42,m,14); tubo(-1.0,-.7,0,.14,.14,.34,m,14); bola(.55,-.62,.88,.05,luzj())
@peca('encruzilhada',2.7,2.6)
def _():
    m=madeira(); caixa(0,0,0,.15,.15,2.0,m)
    for z,d,w,a in((1.62,1,.95,.05),(1.22,-1,.9,-.05),(.84,1,.72,-.04)): prisma([(-d*.18,z),(d*w,z+a*w),(d*(w+.2),z+.15+a*w),(d*w,z+.30+a*w),(-d*.18,z+.30)],-.14,.07,m,bev=.012,desg=.006,sub=2)
    torno(0,1.98,[(.04,0),(.12,.05),(.17,.15),(.14,.15),(0,.04)],ferro()); rochedo(.2,-.2,.13); rochedo(-.22,-.12,.1)
@peca('grupo',3.8,2.7)
def _(): caixa(0,0,0,3.3,.8,.14,laje()); caixa(-.75,0,.12,1.5,.65,.12,laje()); bandeira(-1.55,.25,.1,2.1,pano()); bandeira(-.1,.35,.2,2.2,azul()); escudo(-1.45,-.36,.42,.2); [rochedo(x,-.2,r) for x,r in((1.45,.17),(1.25,.1))]; [espada(x,.2,1.0,.8,math.pi+a) for x,a in((1.5,.2),(.45,-.15))]
@peca('espelho',2.0,2.7)
def _():
    caixa(0,0,0,1.5,.7,.18,laje()); caixa(0,0,.16,.9,.5,.12,laje()); n=48; curva([(math.cos(a)*.68,0,1.32+math.sin(a)*1.0,.085) for a in [i*2*math.pi/n for i in range(n+1)]],ouro()); escudo(0,-.05,2.36,.15)
    for a in range(4): b=a*math.pi/2+.78; bola(math.cos(b)*.7,-.05,1.32+math.sin(b)*1.02,.07,gelo())
@peca('salao',3.5,3.1)
def _():
    for s in(1,-1): caixa(s*1.17,0,0,.5,.6,2.0,pedra()); caixa(s*1.17,0,1.98,.6,.7,.1,laje()); ameias(s*1.17,0,2.06,.6,.7,pedra(),3)
    caixa(0,.1,0,1.9,.7,1.45,pedra())
    for s in(1,-1): prisma([(s*1.08,1.38),(0,2.2),(0,2.31),(s*1.1,1.48)],-.36,.95,telha(),bev=.01,desg=.006,sub=3)
    prisma([(-.95,1.45),(.95,1.45),(0,2.18)],-.25,.7,pedra(),bev=0); prisma([(-.27,0),(.27,0),(.27,.55),(.15,.76),(0,.86),(-.15,.76),(-.27,.55)],-.30,.06,luzj(),bev=0); arco(0,.52,.86,.09,laje(),y=-.3,d=.14)
    flamula(-.62,-.32,1.35,.3,.82,pano()); flamula(.62,-.32,1.35,.3,.82,verde()); escudo(0,-.33,1.45,.2)
@peca('monolito',2.2,2.7)
def _(): caixa(0,0,0,1.7,.8,.18,laje()); caixa(0,0,.16,1.12,.2,2.15,obsid(),bev=.09); caixa(0,-.1,.35,.96,.03,1.8,mat('tela',(.30,.05,.07),(.10,.012,.03),.3,0,0,2,brilho=(.55,.10,.07,.55)),bev=.03,desg=0); escudo(0,-.16,1.42,.27); caixa(0,-.13,.62,.62,.04,.19,ouro(),bev=.05,desg=0)
@peca('forja',2.6,1.8)
def _(): caixa(0,0,0,1.8,.9,.2,negra()); caixa(0,0,.18,1.1,.7,.24,negra()); torno(0,.40,[(.30,0),(.46,.12),(.70,.52),(.80,.66),(.70,.66),(.5,.45),(0,.40)],ferro()); [tubo(math.cos(a)*.72,math.sin(a)*.72,1.0,.05,.003,.32,obsid(),6,desg=0) for a in[i*math.pi/4 for i in range(8)]]; bola(0,0,.92,.52,lava(),(1,1,.16))
@peca('duelo',3.3,2.6)
def _(): caixa(0,0,0,2.6,.9,.2,laje()); caixa(0,0,.18,2.1,.7,.13,laje()); bandeira(-1.2,.2,.1,1.95,pano()); bandeira(.92,.35,.1,1.95,azul()); [espada(s*1.1,-.35,.42,.6,s*.05+math.pi) for s in(1,-1)]
@peca('trofeu',2.2,2.6)
def _():
    caixa(0,0,0,1.6,.8,.2,laje()); caixa(0,0,.18,1.1,.65,.26,pedra()); torno(0,.44,[(.32,0),(.32,.05),(.16,.12),(.08,.22),(.075,.38),(.13,.42),(.08,.47),(.30,.62),(.46,.95),(.52,1.42),(.55,1.46),(.50,1.46),(.42,.98),(0,.7)],ouro())
    for s in(1,-1): curva([(s*(.47+.27*math.sin(a)),0,1.50+.30*math.cos(a)-(.0),.04) for a in[i*math.pi/14 for i in range(15)]],ouro())
    escudo(0,-.50,1.45,.16)
@peca('placares',3.0,2.8)
def _():
    for x,h,m in((-.64,2.1,ouro()),(.64,1.7,gelo())):
        caixa(x,0,0,1.12,.6,.12,laje()); caixa(x,0,.1,.95,.3,h-.1,pedra()); caixa(x,0,h-.02,1.05,.4,.07,m,desg=0); coroa(x,0,h+.05,.2,m)
        for n in range(5): w=.52-n*.07; bola(x-.31,-.17,h-.28-n*.26,.055,m); caixa(x-.18+w/2,-.17,h-.33-n*.26,w,.05,.10,m,desg=0,bev=.01)
@peca('degrau',.95,.35)
def _(): caixa(0,0,.12,.74,.5,.1,laje()); caixa(0,0,.21,.78,.54,.03,ouro(),desg=0); [tubo(R.uniform(-.25,.25),R.uniform(-.1,.1),-.02,.02,.09,.16,rocha(),6) for _ in range(4)]
@peca('estatuas',2.8,.75)
def _(): [ (caixa(x,0,0,1.05,.7,.12,laje()),caixa(x,0,.1,.85,.56,.26,pedra())) for x in(-.72,.72)]
@peca('farol',3.0,1.2,True)
def _(): rochedo(0,.1,.8,None,(1.5,1,.45)); [curva([(math.cos(a)*.55,-.15+math.sin(a)*.35,.32,.075),(math.cos(a)*.04,-.15,.98,.05)],madeira()) for a in[i*.785 for i in range(8)]]; [bola(R.uniform(-.25,.25),-.3,.40,.09,lava(),(1.3,1,.6)) for _ in range(5)]
# ---------- chão e serras, que se repetem na horizontal ----------
def peri(x,y,esc,L,z=0): a=2*math.pi*x/L; r=L/(2*math.pi); return noise.fractal(Ve((math.cos(a)*r*esc,math.sin(a)*r*esc+31.7*z,y*esc)),.9,2.1,7)
def repete(f,L):
    for k in(-1,0,1): f(k*L)
def chao(neve):
    L=10.24; q=random.Random(2)
    bm=bmesh.new(); nx,ny=700,110; V=[]
    for j in range(ny+1):
        y=-5.2+j/ny*5.5; V.append([bm.verts.new((-L+i/nx*L*2,y,(.05+peri(-L+i/nx*L*2,y,1.1,L)*.09)*(1 if y<.15 else max(0,1-(y-.15)*5)))) for i in range(nx+1)])
    for j in range(ny):
        for i in range(nx): bm.faces.new((V[j][i],V[j][i+1],V[j+1][i+1],V[j+1][i]))
    me=bpy.data.meshes.new('ch'); bm.to_mesh(me); me.shade_smooth(); ob(me,mat('solo',(.80,.86,.92),(.48,.60,.72),.8,0,.5,2) if neve else mat('solo',(.17,.14,.12),(.05,.04,.04),.95,0,1.2,5))
    pd=[(q.uniform(-L/2,L/2),-q.random()**1.0*4.6-.25,q.uniform(.10,.30)) for _ in range(90 if neve else 330)]; m=mat('seixo',(.62,.68,.74),(.30,.36,.44),.8,0,.8,6) if neve else mat('seixo',(.34,.31,.29),(.12,.105,.10),.85,0,.9,6)
    for x,y,r in pd: 
        e=(q.uniform(1,1.5),q.uniform(.8,1.1),.34); repete(lambda k:bola(x+k,y,.05,r,m,e,r*.10,r*1.2),L) if abs(x)>L/2-1 else bola(x,y,.05,r,m,e,r*.10,r*1.2)
    if not neve:
        g=mat('capim',(.17,.18,.08),(.05,.06,.03),.9,0,0,5)
        for _ in range(230):
            x=q.uniform(-L/2,L/2); y=q.choice((q.uniform(-.1,.2),q.uniform(-4.4,.1))); h=q.uniform(.08,.22)
            T=[(q.gauss(0,.05),q.gauss(0,.07),q.uniform(.6,1)) for _ in range(6)]
            for k in((-L,0,L) if abs(x)>L/2-.5 else (0,)): [curva([(x+k+a,y,.03,.010),(x+k+a+b*.4,y,.03+h*c*.6,.007),(x+k+a+b*1.3,y,.03+h*c,.001)],g,0) for a,b,c in T]
@peca('chao',10.24,1.75,yaw=0)
def _(): chao(False)
@peca('chaoneve',10.24,1.75,yaw=0)
def _(): chao(True)
def serra(sem,alt,qtd,neve):
    L=16; nx,ny=820,190; q=random.Random(sem); bm=bmesh.new(); V=[]
    pk=[((i+q.uniform(-.3,.3))*L/qtd-L/2,1.4+q.random()*2.6,alt*q.uniform(.55,1),q.uniform(1.5,2.6)*(alt/3.)**.5,q.random()*9) for i in range(qtd)]
    pk+=[(q.uniform(-L/2,L/2),q.uniform(.5,1.4),alt*q.uniform(.18,.38),q.uniform(.9,1.6),q.random()*9) for _ in range(qtd)]
    for j in range(ny+1):
        y=j/ny*5.; l=[]; fr=min(1,(j+2)/22)
        for i in range(nx+1):
            x=-L*.6+i/nx*L*1.2; h=0; wx=x+.28*peri(x,y,.9,L,1); wy=y+.28*peri(x,y,.9,L,2)
            for px,py,ph,pr,pf in pk:
                dx=(wx-px+L/2)%L-L/2; dy=wy-py; d=math.hypot(dx,dy)
                if d<pr*1.4: a=math.atan2(dy,dx); k=d/pr*(1+.20*math.sin(a*5+pf)+.10*math.sin(a*11+pf*2)); h=max(h,ph*max(0,1-k)**1.12)
            n=1-abs(peri(x,y,1.5,L,5)); n2=peri(x,y,4.5,L,6); h*=fr; l.append(bm.verts.new((x,y,h+(n-.55)*.34*min(1,h*.8)+n2*.05*min(1,h+.2) if j else -1)))
        V.append(l)
    for j in range(ny):
        for i in range(nx): bm.faces.new((V[j][i],V[j][i+1],V[j+1][i+1],V[j+1][i]))
    me=bpy.data.meshes.new('s'); bm.to_mesh(me); ob(me,mat('mont',(.36,.34,.37),(.15,.14,.17),.95,0,.9,2.2,neve=neve))
@peca('serra0',16,4.2,yaw=0)
def _(): serra(1,3.7,6,True)
@peca('serra1',16,3.0,yaw=0)
def _(): serra(5,2.3,9,False)

def render(nome,pasta):
    global NEVE
    f,w,h,NEVE_,yaw=P[nome]; limpar(); NEVE=NEVE_; f()
    faixa=yaw==0; pit=math.radians(17 if nome.startswith('chao') else 4 if faixa else 7); ya=math.radians(yaw)
    d=Ve((math.sin(ya)*math.cos(pit),-math.cos(ya)*math.cos(pit),math.sin(pit))); base=.06*h if not faixa else .12
    if nome.startswith('chao'): base=h-.32
    c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=max(w,h); c.clip_end=200; co=bpy.data.objects.new('c',c); S.collection.objects.link(co); S.camera=co; rot=d.to_track_quat('Z','Y'); co.rotation_euler=rot.to_euler(); cima=rot@Ve((0,1,0)); co.location=cima*(h/2-base)+d*40
    def luz(rx,rz,e,cor,ang):
        L=bpy.data.lights.new('l','SUN'); L.energy=e; L.color=cor; L.angle=ang; o=bpy.data.objects.new('l',L); S.collection.objects.link(o); o.rotation_euler=(rx,0,rz)
    luz(math.radians(52),math.radians(48),3.6,(1,.93,.82),.05); luz(math.radians(70),math.radians(-130),1.6,(.55,.72,1),.3); luz(math.radians(65),math.radians(-55),.7,(.6,.72,1),.5)
    wd=bpy.data.worlds.new('w'); S.world=wd; wd.use_nodes=True; wd.node_tree.nodes['Background'].inputs[0].default_value=(.22,.25,.33,1); wd.node_tree.nodes['Background'].inputs[1].default_value=.75
    S.render.engine='CYCLES'; S.cycles.samples=16 if faixa else 28; S.cycles.use_denoising=True; S.render.film_transparent=True; S.view_settings.view_transform='Standard'; S.render.threads_mode='FIXED'; S.render.threads=1 if not faixa else 2; k=PX if not faixa else (200 if nome.startswith('chao') else 128); S.render.resolution_x=int(w*k); S.render.resolution_y=int(h*k); S.render.filepath=f'{pasta}/{nome}.png'; S.render.image_settings.color_mode='RGBA'
    bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    if len(sys.argv)<3: print(' '.join(P)); sys.exit()
    for n in sys.argv[2:]:
        try: render(n,sys.argv[1])
        except Exception as e: import traceback; print('FALHOU',n); traceback.print_exc()
