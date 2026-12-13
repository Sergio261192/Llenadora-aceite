"""Transliteración en Python de Registro_Fase0.scl para probar la lógica con un llenado sintético (2 grifos)."""
import random
class R:
    def __init__(s):
        s.Ahora=0; s.CicloMax=0; s.Idx=1; s.Num=0; s.Grabando=False; s.ActivoAnt=False; s.TFin=0
        s.W=[None]+[dict(Abierto=False,Cerrado=False,CntAnt=0,NPul=0,Pos=0,T=[0]*13,Paso=[0]*13,P=[0]*13,TCierre=0,PCierre=0,PMaxPost=0,NPost=0,TPost=[0]*5,PrelCierre=0.0) for _ in range(2)]
        s.Reg=[None]+[dict(Num=0) for _ in range(30)]
    def scan(s,d,io):
        s.Ahora+=d
        if s.Grabando and d>s.CicloMax: s.CicloMax=d
        Paso=io['paso']; Pr=io['p']; Activo=io['ev'][1] or io['ev'][2]; Inicio=Activo and not s.ActivoAnt
        if s.Grabando and ((not Activo and s.Ahora-s.TFin>=1500) or Inicio):
            s.Num+=1; R=dict(Num=s.Num,Modo=io['modo'],CicloMax_ms=s.CicloMax,G=[None,{},{}])
            for i in (1,2):
                W=s.W[i]; G=R['G'][i]; G['NPul']=0
                if W['Cerrado']:
                    n=W['NPul']; G['T']=[]; G['P']=[]; G['Paso']=[]
                    for k in range(1,n+1):
                        m=(W['Pos']-n+k+23)%12+1
                        G['T'].append(W['T'][m]-W['TCierre']); G['Paso'].append(W['Paso'][m]); G['P'].append(W['P'][m])
                    G.update(NPul=n,PCierre=W['PCierre'],PMaxPost=W['PMaxPost'],NPost=W['NPost'],TPost=W['TPost'][1:],PrelCierre=W['PrelCierre'],
                             TOtroCierre=(s.W[3-i]['TCierre']-W['TCierre']) if s.W[3-i]['Cerrado'] else 0)
            R['G'][1]['PrelFinal']=io['prel'][1]; R['G'][2]['PrelFinal']=io['prel'][2]
            s.Reg[s.Idx]=R; s.Idx=s.Idx%30+1; s.Grabando=False
        if Inicio:
            for i in (1,2): s.W[i].update(Abierto=False,Cerrado=False,NPul=0,Pos=0,NPost=0,PMaxPost=0,TCierre=0,PCierre=0,PrelCierre=0.0)
            s.W[1]['CntAnt']=io['cnt'][1]; s.W[2]['CntAnt']=io['cnt'][2]; s.CicloMax=0; s.Grabando=True
        s.ActivoAnt=Activo
        if s.Grabando:
            for i in (1,2):
                W=s.W[i]; Cnt=io['cnt'][i]; Ev=io['ev'][i]
                if Ev: W['Abierto']=True
                n=max(0,min(3,Cnt-W['CntAnt'])); W['CntAnt']=Cnt
                for k in range(n):
                    if not W['Cerrado']:
                        W['Pos']=W['Pos']%12+1; W['T'][W['Pos']]=s.Ahora; W['Paso'][W['Pos']]=Paso; W['P'][W['Pos']]=Pr
                        W['NPul']=min(12,W['NPul']+1)
                    elif W['NPost']<4 and s.Ahora-W['TCierre']<=1500:
                        W['NPost']+=1; W['TPost'][W['NPost']]=s.Ahora-W['TCierre']
                if W['Abierto'] and not Ev and not W['Cerrado']:
                    W.update(Cerrado=True,TCierre=s.Ahora,PCierre=Pr,PrelCierre=io['prel'][i]); s.TFin=s.Ahora
                if W['Cerrado'] and s.Ahora-W['TCierre']<=1500 and Pr>W['PMaxPost']: W['PMaxPost']=Pr
# llenado sintético: 2 grifos, 80 pulsos, grifo 1 cierra a 80 pulsos, grifo 2 a 81; 1 pulso de cola
r=R(); rnd=random.Random(1); t=0; cnt={1:1000,2:5000}; base={1:1000,2:5000}; vol={1:0.0,2:0.0}; ev={1:False,2:False}
for fill in range(3):
    for _ in range(50): r.scan(5,dict(paso=0,p=0,ev={1:False,2:False},cnt=cnt,prel={1:0,2:0},modo=0))
    ev={1:True,2:True}; base={1:cnt[1],2:cnt[2]}; vol={1:0.0,2:0.0}; tc={1:None,2:None}; T=0
    while True:
        d=rnd.randint(3,8); T+=d
        for i in (1,2):
            q=30 if T>3000 else 80
            if ev[i] or (tc[i] and T-tc[i]<60): vol[i]+=q*d/1000*(1 if ev[i] else 0.5)
            cnt[i]=base[i]+int(vol[i]//6.757)
            if ev[i] and cnt[i]-base[i]>=79+i: ev[i]=False; tc[i]=T
        r.scan(d,dict(paso=1 if T>3000 else 3,p=1300+(200 if not ev[1] else 0),ev=dict(ev),cnt=dict(cnt),prel={1:cnt[1]-base[1],2:cnt[2]-base[2]},modo=0))
        if not ev[1] and not ev[2] and T-max(tc.values())>2000: break
for k in (1,2,3):
    R_=r.Reg[k]; print('Reg',k,'Num',R_['Num'],'ciclo',R_['CicloMax_ms'])
    for i in (1,2):
        G=R_['G'][i]; print('  G',i,'NPul',G['NPul'],'T',G['T'][-4:],'Paso',G['Paso'][-3:],'P',G['P'][-2:],'PCierre',G['PCierre'],'PMax',G['PMaxPost'],'NPost',G['NPost'],G['TPost'],'Otro',G['TOtroCierre'],'Prel',G['PrelCierre'],G['PrelFinal'])
