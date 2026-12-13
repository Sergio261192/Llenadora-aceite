"""Fase 0: convierte el export de DB_Registro_Fase0 (instantánea aplicada como valores iniciales + Exportar_Proyecto_Referencia)
en trazas CSV compatibles con analisis_fase0.py (carpeta <salida>/trazas), una por registro: <condición>_<Num>.csv.

Uso: python3 -I extraer_registro.py <DB_Registro_Fase0.xml> <FASE0_PESADAS.csv> <carpeta_salida>
En FASE0_PESADAS.csv la columna 'registro' lleva el Num del llenado de cada botella (con 2 grifos, dos filas con el mismo Num).
Escribe también <carpeta_salida>/pesadas_con_traza.csv (columna 'traza' rellenada) y registros.csv (tabla plana).
"""
import csv, os, sys, xml.etree.ElementTree as ET
st = lambda x: x.split('}')[-1]
def leer(fn):
    vals = {}
    def rec(el, path):
        for m in el:
            if st(m.tag) != 'Member': rec(m, path); continue
            p = path + [m.get('Name')]
            for c in m:
                if st(c.tag) == 'StartValue': vals[('.'.join(p), ())] = c.text
                if st(c.tag) == 'Subelement':
                    sv = [x for x in c if st(x.tag) == 'StartValue']
                    if sv: vals[('.'.join(p), tuple(int(i) for i in c.get('Path').split(',')))] = sv[0].text
            rec(m, p)
    rec(ET.parse(fn).getroot(), [])
    return vals
def num(v, d=0.0):
    if v is None: return d
    v = v.strip().replace('TRUE', '1').replace('FALSE', '0').replace('true', '1').replace('false', '0')
    try: return float(v)
    except ValueError: return d
def main():
    xmlf, pesf, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    V = leer(xmlf)
    g = lambda name, *idx: num(V.get((name, tuple(idx))))
    regs = []
    for r in range(1, 31):
        N = int(g('Reg.Num', r))
        if N <= 0: continue
        R = dict(Num=N, Formato=int(g('Reg.Formato', r)), Modo=int(g('Reg.Modo', r)), J=g('Reg.J', r), Ciclo=int(g('Reg.CicloMax_ms', r)), G={})
        for gi in (1, 2):
            n = int(g('Reg.G.NPul', r, gi))
            R['G'][gi] = dict(n=n, T=[g('Reg.G.T', r, gi, k) for k in range(1, n + 1)], Paso=[int(g('Reg.G.Paso', r, gi, k)) for k in range(1, n + 1)],
                              P=[g('Reg.G.P', r, gi, k) for k in range(1, n + 1)], PCierre=g('Reg.G.PCierre', r, gi), PMax=g('Reg.G.PMaxPost', r, gi),
                              Otro=g('Reg.G.TOtroCierre', r, gi), NPost=int(g('Reg.G.NPost', r, gi)),
                              TPost=[g('Reg.G.TPost', r, gi, k) for k in range(1, 5)][:int(g('Reg.G.NPost', r, gi))],
                              PrelC=g('Reg.G.PrelCierre', r, gi), PrelF=g('Reg.G.PrelFinal', r, gi))
        regs.append(R)
    regs.sort(key=lambda x: x['Num'])
    with open(os.path.join(out, 'registros.csv'), 'w', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(['Num', 'Formato', 'Modo', 'J', 'CicloMax_ms', 'grifo', 'NPul', 'T_ms', 'Paso', 'P_bruto', 'PCierre', 'PMaxPost', 'TOtroCierre_ms', 'NPost', 'TPost_ms', 'Prel_cierre', 'Prel_final'])
        for R in regs:
            for gi in (1, 2):
                G = R['G'][gi]
                if G['n'] == 0: continue
                w.writerow([R['Num'], R['Formato'], R['Modo'], R['J'], R['Ciclo'], gi, G['n'], ' '.join(f'{x:.0f}' for x in G['T']), ' '.join(map(str, G['Paso'])),
                            ' '.join(f'{x:.0f}' for x in G['P']), G['PCierre'], G['PMax'], G['Otro'], G['NPost'], ' '.join(f'{x:.0f}' for x in G['TPost']), G['PrelC'], G['PrelF']])
    filas = list(csv.DictReader(open(pesf, encoding='utf-8-sig'), delimiter=';'))
    cond_de = {}
    for f in filas:
        if (f.get('registro') or '').strip(): cond_de[int(float(f['registro']))] = f['condicion']
    for R in regs:
        cond = cond_de.get(R['Num'], 'X')
        ev = []   # (t_s, tipo, grifo) sobre el eje del cierre del grifo 1 (o del 2 si solo hay 2)
        ref = 1 if R['G'][1]['n'] else 2
        off = {ref: 0.0, 3 - ref: R['G'][ref]['Otro'] if R['G'][3 - ref]['n'] else None}
        filas_t = []
        for gi in (1, 2):
            G = R['G'][gi]
            if not G['n'] or off[gi] is None: continue
            for k, (t, pa, p) in enumerate(zip(G['T'], G['Paso'], G['P'])):
                filas_t.append(((t + off[gi]) / 1000, 'pulso', gi, pa, p, G['PrelC'] - (G['n'] - 1 - k)))
            filas_t.append(((0 + off[gi]) / 1000, 'cierre', gi, None, G['PCierre'], G['PrelC']))
            for j, t in enumerate(G['TPost']): filas_t.append(((t + off[gi]) / 1000, 'post', gi, None, None, G['PrelC'] + j + 1))
        filas_t.sort()
        cnt = {1: 0, 2: 0}; evs = {1: int(R['G'][1]['n'] > 0), 2: int(R['G'][2]['n'] > 0)}; prel = {1: 0.0, 2: 0.0}; paso = 1; p = 0
        os.makedirs(os.path.join(out, 'trazas'), exist_ok=True)
        with open(os.path.join(out, 'trazas', f'{cond}_{R["Num"]}.csv'), 'w', newline='') as f:
            w = csv.writer(f, delimiter=';')
            w.writerow(['Time', 'E_HSC_CAUDALIMETRO_1', 'E_HSC_CAUDALIMETRO_2', 'S_EV_GRIFO_1', 'S_EV_GRIFO_2', 'S_M3_VEL_BIT_0', 'S_M3_VEL_BIT_1', 'S_M3_VEL_BIT_2', 'PRESION', 'P1_rel', 'P2_rel'])
            for t, tipo, gi, pa, pp, pr in filas_t:
                if tipo in ('pulso', 'post'): cnt[gi] += 1
                if tipo == 'cierre': evs[gi] = 0
                if pa is not None: paso = pa
                if pp is not None: p = pp
                prel[gi] = pr
                w.writerow([f'{t:.3f}', cnt[1], cnt[2], evs[1], evs[2], paso & 1, (paso >> 1) & 1, (paso >> 2) & 1, p, prel[1], prel[2]])
    for f in filas:
        if (f.get('registro') or '').strip(): f['traza'] = f"{f['condicion']}_{int(float(f['registro']))}"
    with open(os.path.join(out, 'pesadas_con_traza.csv'), 'w', newline='') as fo:
        w = csv.DictWriter(fo, fieldnames=list(filas[0].keys()), delimiter=';'); w.writeheader(); w.writerows(filas)
    print(f'{len(regs)} registros → {out}')
if __name__ == '__main__': main()
