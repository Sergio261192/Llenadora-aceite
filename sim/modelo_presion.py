"""Modelo ILUSTRATIVO (parámetros supuestos, no medidos) del final del llenado con presión variable.

Hidráulica supuesta:
  - Bomba (variador, step s): presión en el colector P = Pmax(s) - a * Qtot^2   (curva tipo centrífuga;
    con bomba volumétrica la conclusión cualitativa se mantiene si Q depende del estrangulador).
  - Cada grifo i: estrangulador + válvula como orificio: Qi = Ki * sqrt(P)  (Ki = apertura del estrangulador).
  - Cierre de válvula: Ki baja linealmente a 0 en t_v (80 ms).
  - Caudalímetro: 1 pulso cada 6,757 ml; PLC con scan de 3-8 ms; sensor de presión filtrado (10 ms).
Métodos de cierre comparados (con la misma calibración, hecha con el estrangulador en la posición 'media'):
  F  = actual: armar a J pulsos del final y esperar un tiempo FIJO.
  Q  = V2.11 corregida: espera = resto / Q medio de los 3 últimos periodos de pulso - t_v.
  PQ = observador: K estimado en cada llenado (Q de pulsos / sqrt(P media)); entre pulsos el volumen se integra
       con K*sqrt(P(t)) en cada scan y se cierra cuando volumen + K*sqrt(P)*t_v/2 alcanza la dosis.
"""
import math, random
MLP = 1000 / 148
def pmax(step): return 2.1 * (step / 1.0) ** 2 if step else 0.0   # bar a caudal 0; step 1 = 2,1 bar (presión estática que ve Sergio tras el cierre)
A = 7.78e-4                                        # bar/(ml/s)^2: ajustado para que K=25,4 dé 1,4 bar y K=34,2 dé 1,1 bar
def presion(ks, step):
    return presion_n(ks, float(step))
def presion_n(ks, n):                             # equilibrio bomba-instalación: P = pmax - A*(sum k sqrt P)^2
    S = sum(ks)
    # resolver x = sqrt(P): x^2 + A*S^2*x^2 = pmax  -> P = pmax / (1 + A*S^2)
    return 2.1 * n * n / (1 + A * S * S)
def llenar(metodo, K, dos_grifos=False, dosis=500.0, tv=0.08, cal=None, seed=0, J=1, tau=0.0):
    # tau > 0: el variador todavía está bajando de step 2 a step 1 en los últimos pulsos (rampa exponencial)
    rnd = random.Random(seed)
    N = int(dosis // MLP); frac = dosis - N * MLP
    k = [K, K if dos_grifos else 0.0]
    vol = [0.0, 0.0]; cnt = [0, 0]; t = 0.0; Pf = presion(k, 1)
    edges = [[], []]; Psum = [[], []]
    abierto = [True, dos_grifos]; t_cierre = [None, None]; armado = [False, False]; espera = [0, 0]; tarm = [0, 0]
    Vest = [0.0, 0.0]; Kest = [None, None]
    # empieza a step 1 con 8 pulsos por delante (el FB fuerza step 1 en los últimos 6..10)
    for i in (0, 1): vol[i] = (N - 8) * MLP; cnt[i] = N - 8
    while True:
        dt = rnd.uniform(0.003, 0.008); t += dt
        kk = []
        for i in (0, 1):
            if t_cierre[i] is None: kk.append(k[i] if (i == 0 or dos_grifos) else 0.0)
            else: kk.append(k[i] * max(0.0, 1 - (t - t_cierre[i]) / tv))
        n = 1.0 + (math.exp(-t / tau) if tau > 0 else 0.0)
        P = presion_n(kk, n)
        Pf += (P - Pf) * min(1.0, dt / 0.010) + rnd.gauss(0, 0.005)
        for i in (0, 1):
            vol[i] += kk[i] * math.sqrt(P) * dt
            nc = int(vol[i] // MLP + 1e-9)
            if nc > cnt[i]: edges[i].append(t); cnt[i] = nc; Vest[i] = cnt[i] * MLP
            Psum[i].append((t, Pf))
        fin = True
        for i in (0, 1):
            if not (i == 0 or dos_grifos): continue
            if t_cierre[i] is None:
                fin = False
                E = N - cnt[i]
                if metodo == 'F':
                    if not armado[i] and E <= J: armado[i] = True; tarm[i] = t; espera[i] = cal
                    if armado[i] and t - tarm[i] >= espera[i]: t_cierre[i] = t
                elif metodo == 'Q':
                    if not armado[i] and E <= 1 and len(edges[i]) >= 4:
                        per = (edges[i][-1] - edges[i][-4]) / 3; q = MLP / per
                        armado[i] = True; tarm[i] = t; espera[i] = max(0.0, (E * MLP + frac) / q - cal)
                    if armado[i] and t - tarm[i] >= espera[i]: t_cierre[i] = t
                elif metodo == 'PQ':
                    if Kest[i] is None and len(edges[i]) >= 4:
                        t0, t1 = edges[i][-4], edges[i][-1]
                        ps = [p for (tt, p) in Psum[i] if t0 <= tt <= t1]
                        Kest[i] = (3 * MLP / (t1 - t0)) / math.sqrt(sum(ps) / len(ps))
                    if Kest[i] is not None:
                        Vest[i] = max(Vest[i], cnt[i] * MLP)
                        Vest[i] += Kest[i] * math.sqrt(max(Pf, 0)) * dt
                        if Vest[i] + Kest[i] * math.sqrt(max(Pf, 0)) * cal >= dosis: t_cierre[i] = t
            elif t - t_cierre[i] < tv: fin = False
        if fin: break
    return vol[0], (vol[1] if dos_grifos else None), presion([K, K if dos_grifos else 0], 1), K * math.sqrt(presion([K, K if dos_grifos else 0], 1))
if __name__ == '__main__':
    Ks = [22.0, 25.4, 28.5, 31.5, 34.2, 37.0]   # apertura del estrangulador: 25,4 ≈ 1,4 bar y 34,2 ≈ 1,1 bar (un grifo)
    Kc = 25.4
    # calibración de cada método con el estrangulador en Kc (como haría Sergio con una pesada)
    def media(m, K, cal, dos=False):
        r = [llenar(m, K, dos, cal=cal, seed=s)[0] for s in range(15)]; return sum(r) / len(r)
    calF = min(((abs(media('F', Kc, c / 1000) - 500), c / 1000) for c in range(0, 1500, 5)))[1]
    calQ = min(((abs(media('Q', Kc, c / 1000) - 500), c / 1000) for c in range(0, 200, 5)))[1]
    calP = min(((abs(media('PQ', Kc, c / 1000) - 500), c / 1000) for c in range(0, 200, 5)))[1]
    print(f'Calibración con K={Kc}: F espera fija {calF*1000:.0f} ms | Q t_v {calQ*1000:.0f} ms | PQ t_v {calP*1000:.0f} ms')
    rows = []
    for dos in (False, True):
        print('\n' + ('DOS GRIFOS' if dos else 'UN GRIFO') + '   K   P(bar)  Qfin(ml/s) | dosis media grifo 1 (min..max) con F / Q / PQ' + ('   | grifo 2 F / Q / PQ' if dos else ''))
        for K in Ks:
            out = {}
            for m, c in (('F', calF), ('Q', calQ), ('PQ', calP)):
                r = [llenar(m, K, dos, cal=c, seed=s) for s in range(30)]
                g1 = [x[0] for x in r]; g2 = [x[1] for x in r] if dos else None
                out[m] = (g1, g2); P, Q = r[0][2], r[0][3]
            line = f'          {K:3.1f}  {P:5.2f}   {Q:6.1f}    | ' + ' / '.join(f'{sum(out[m][0])/30:6.1f}({min(out[m][0]):5.1f}..{max(out[m][0]):5.1f})' for m in ('F', 'Q', 'PQ'))
            if dos: line += '  | ' + ' / '.join(f'{sum(out[m][1])/30:6.1f}' for m in ('F', 'Q', 'PQ'))
            print(line); rows.append((dos, K, P, Q, {m: (sum(out[m][0]) / 30, min(out[m][0]), max(out[m][0]), (sum(out[m][1]) / 30 if dos else None)) for m in out}))
    print('\nRAMPA DEL VARIADOR (step 2 -> 1, tau 0,4 s) EN LOS ÚLTIMOS PULSOS, un grifo  | F / Q / PQ')
    for K in Ks:
        res = {m: [llenar(m, K, cal=c, seed=s, tau=0.4)[0] for s in range(30)] for m, c in (('F', calF), ('Q', calQ), ('PQ', calP))}
        print(f'          {K:4.1f}   ' + ' / '.join(f'{sum(v)/30:6.1f}({min(v):5.1f}..{max(v):5.1f})' for v in res.values()))
        rows.append(('rampa', K, None, None, {m: (sum(v)/30, min(v), max(v), None) for m, v in res.items()}))
    import json; json.dump(rows, open('modelo_presion_datos.json', 'w'))
