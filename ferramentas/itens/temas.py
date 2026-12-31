"""Cores de cada família de itens e a lista de modelos. Nome do modelo: <subtipo>_<família>."""
TEMAS={
 # sem conjunto: um visual por raridade
 'comum':     dict(motivo='rude',  metal='#6d655e',ferrugem='#4a2a18',rug=.55,friso='#6d5a40',couro='#5a402b',pano='#4b4236',gema='#7d8a86',brilho=.1,pelo='#9a8468'),
 'incomum':   dict(motivo='sobrio',metal='#98a09f',friso='#a87b46',couro='#5b3b22',pano='#2f4a33',gema='#2fae5c',brilho=.7,pelo='#8b8272'),
 'raro':      dict(motivo='runico',metal='#7e93ad',friso='#b9c2cc',couro='#33394b',pano='#1f3768',gema='#3b8cff',brilho=1.3,runas=1),
 'epico':     dict(motivo='asa',   metal='#6e6a80',friso='#b08a4a',couro='#35233f',pano='#43206b',gema='#a24bff',brilho=1.4,runas=1),
 'lendario':  dict(motivo='solar', metal='#a89c86',friso='#c08a30',couro='#5e3416',pano='#6b2a14',gema='#ffab2e',brilho=1.8,runas=1),
 'mitico':    dict(motivo='vazio', metal='#5d5068',friso='#a03c74',couro='#2a1a2c',pano='#2b1236',gema='#ff3d8f',brilho=2.2,runas=1),
 # conjuntos
 'ash':       dict(motivo='brasa', metal='#6b6460',friso='#a8703c',couro='#33221a',pano='#3a1d16',gema='#ff5a14',brilho=2.4,runas=1.3),
 'bastion':   dict(motivo='torre', metal='#5d7480',friso='#8f8a68',couro='#2b3436',pano='#17383f',gema='#1fd6c4',brilho=1.5,runas=1),
 'astral':    dict(motivo='lua',   metal='#6f6a92',friso='#c3bdd8',couro='#2c2444',pano='#241a4a',pano2='#4a4460',gema='#a05cff',brilho=2.0,runas=1.1),
 'frost':     dict(motivo='gelo',  metal='#a3bccb',friso='#d5e2ea',couro='#3b5266',pano='#24405c',pano2='#8b9aa5',gema='#6fd3ff',brilho=.9,runas=.9),
 'crimson':   dict(motivo='espinho',metal='#6b3a3a',friso='#6b4034',couro='#40151a',pano='#560f18',gema='#ff1f3a',brilho=1.6,runas=1,pelo='#5a4540',osso='#cdb795'),
 'venom':     dict(motivo='cobra', metal='#93a184',friso='#9c8a45',couro='#2c3d1e',pano='#1b3017',pano2='#2f3a22',gema='#8cff1a',brilho=1.9,runas=1.1,escama='#4f7a24',osso='#d8cda6'),
 'gilded':    dict(motivo='asa',   metal='#b0905a',friso='#c4923a',couro='#4a3217',pano='#14523c',gema='#22d07a',brilho=1.2,runas=.8),
}
SUBTIPOS=['sword','axe','staff','dagger','scythe','plate','robe','leather','helm','crown','hood','greaves','treads','signet','pendant']
CONJUNTOS={
 'ash':['sword','staff','dagger','plate','helm','greaves','signet','pendant'],
 'bastion':['axe','staff','dagger','plate','helm','greaves','signet','pendant'],
 'astral':['sword','scythe','dagger','robe','hood','treads','signet','pendant'],
 'frost':['axe','staff','dagger','robe','crown','greaves','signet','pendant'],
 'crimson':['axe','scythe','dagger','leather','hood','treads','signet','pendant'],
 'venom':['sword','staff','dagger','leather','hood','treads','signet','pendant'],
 'gilded':['sword','staff','dagger','plate','crown','treads','signet','pendant'],
}
MODELOS={f'{s}_{t}':t for t in('comum','incomum','raro','epico','lendario','mitico') for s in SUBTIPOS}
MODELOS|={f'{s}_{c}':c for c,ss in CONJUNTOS.items() for s in ss}
