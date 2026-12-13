"""Modelo del final del llenado: compara cierre con retardo fijo (actual) y cierre calculado (V2.11)."""
import random
MLP = 1000/148          # ml por pulso real
def llenar(dosis, Q, tv, metodo, tfijo=0.0, arme=1, scan=(0.003, 0.008), seed=0):
    rnd = random.Random(seed)
    N = int(dosis // MLP); frac = dosis - N*MLP
    if metodo == 'fijo':   # dosis en pulsos (como ahora): N pulsos redondeados
        N = round(dosis / MLP); frac = 0.0
    t = 0.0; vol = 0.0; cnt = 0; last_edge = None; qp = None; armed = False; tarm = 0; espera = 0
    # fase rápida irrelevante: empieza a step 1 con 10 pulsos por delante
    vol = (N - 10) * MLP; cnt = N - 10; t_edge_prev = 0.0
    abierto = True; tcierre = None
    while True:
        dt = rnd.uniform(*scan); t += dt
        if abierto or (tcierre is not None and t < tcierre + tv): vol += Q * dt
        elif tcierre is not None and t >= tcierre + tv: break
        newcnt = int(vol // MLP + 1e-9)
        if newcnt > cnt:   # pulso visto en este scan
            if last_edge is not None: qp = (newcnt - cnt) * MLP / (t - last_edge)
            last_edge = t; cnt = newcnt
        if abierto and not armed:
            E = N - cnt
            if metodo == 'fijo' and E <= 0: armed = True; tarm = t; espera = tfijo
            if metodo == 'nuevo' and E <= arme:
                armed = True; tarm = t
                espera = max(0.0, (E*MLP + frac) / qp - tv_cal) if qp else 0.0
        if armed and abierto and (t - tarm >= espera or (metodo == 'nuevo' and cnt >= N + 1)):
            abierto = False; tcierre = t
    return vol
dosis = 500.0; tv = 0.08; tv_cal = 0.08
# calibración del retardo fijo a caudal nominal 33 ml/s: retardo que da 500 ml de media
Qn = 33.0
best = min((abs(sum(llenar(dosis, Qn, tv, 'fijo', tf/1000, seed=s) for s in range(20))/20 - dosis), tf) for tf in range(0, 400, 2))[1] / 1000
print(f'retardo fijo calibrado a {Qn} ml/s: {best*1000:.0f} ms (dosis en pulsos: {round(dosis/MLP)} p = {round(dosis/MLP)*MLP:.1f} ml)')
print(' Q(ml/s)   fijo: media  min  max    |  nuevo: media  min  max')
for Q in (25, 28, 30, 33, 36, 40):
    f = [llenar(dosis, Q, tv, 'fijo', best, seed=s) for s in range(50)]
    n = [llenar(dosis, Q, tv, 'nuevo', seed=s) for s in range(50)]
    print(f'  {Q:4}    {sum(f)/50:7.1f} {min(f):6.1f} {max(f):6.1f}   |  {sum(n)/50:7.1f} {min(n):6.1f} {max(n):6.1f}')
