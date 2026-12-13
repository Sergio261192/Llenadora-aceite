"""Genera trazas CSV y pesadas SINTÉTICAS (modelo ilustrativo) para probar analisis_fase0.py. NO son datos de máquina."""
import csv, math, os, random, sys
MLP = 1000 / 148; A = 7.78e-4
def P_eq(ks, n): S = sum(ks); return 2.1 * n * n / (1 + A * S * S)
def traza(cond, idx, K, dos, tau, out, seed):
    rnd = random.Random(seed); tv = 0.08; dosis = 500.0; N = int(dosis // MLP)
    t = 0.0; vol = [ (N - 9) * MLP, (N - 9) * MLP ]; cnt = [N - 9, N - 9] ; hsc = [100000 + cnt[0], 200000 + cnt[1]]
    cierre = [None, None]; rows = []; Pf = P_eq([K, K if dos else 0], 2)
    tq = [0.55 + rnd.uniform(-0.02, 0.02), 0.58 + rnd.uniform(-0.02, 0.02)]   # espera fija del cierre actual
    arm = [None, None]
    while t < 6.0:
        dt = rnd.uniform(0.003, 0.008); t += dt
        n = 1.0 + (math.exp(-t / tau) if tau else 0.0)
        kk = []
        for i in (0, 1):
            on = (i == 0 or dos)
            if not on: kk.append(0.0); continue
            kk.append(K if cierre[i] is None else K * max(0.0, 1 - (t - cierre[i]) / tv))
        P = P_eq(kk, n); Pf += (P - Pf) * min(1, dt / 0.01)
        for i in (0, 1):
            vol[i] += kk[i] * math.sqrt(P) * dt
            nc = int(vol[i] // MLP)
            if nc > cnt[i]: hsc[i] += nc - cnt[i]; cnt[i] = nc
            if (i == 0 or dos) and cierre[i] is None:
                if arm[i] is None and N - cnt[i] <= 1: arm[i] = t
                if arm[i] is not None and t - arm[i] >= tq[i]: cierre[i] = t
        step = 1 if t > 0.3 else 2
        rows.append([f'{t:.4f}', hsc[0], hsc[1], int(cierre[0] is None), int(dos and cierre[1] is None), step & 1, (step >> 1) & 1, 0, f'{Pf + rnd.gauss(0, 0.005):.4f}', cnt[0], cnt[1]])
        if all(c is not None and t - c > 0.5 for c in cierre[:2 if dos else 1]): break
    with open(os.path.join(out, f'{cond}_{idx:02d}.csv'), 'w', newline='') as f:
        w = csv.writer(f, delimiter=';'); w.writerow(['Time', 'E_HSC_CAUDALIMETRO_1', 'E_HSC_CAUDALIMETRO_2', 'S_EV_GRIFO_1', 'S_EV_GRIFO_2', 'S_M3_VEL_BIT_0', 'S_M3_VEL_BIT_1', 'S_M3_VEL_BIT_2', 'PRESION', 'P1_rel', 'P2_rel']); w.writerows(rows)
    return vol[0], vol[1] if dos else None
if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    pes = [['condicion', 'botella', 'grifo', 'posicion_estrangulador', 'presion_bar', 'peso_neto_g', 'densidad_g_ml', 'volumen_ml', 'traza', 'observaciones']]
    for cond, K, dos in (('C1', 25.4, False), ('C2', 34.2, False), ('C3', 25.4, True), ('C4', 34.2, True)):
        for i in range(1, 11):
            v1, v2 = traza(cond, i, K, dos, 0.35, out, hash((cond, i)) & 0xffff)
            pes.append([cond, i, 1, '', '', f'{v1*0.915:.1f}', '0.915', '', f'{cond}_{i:02d}', 'sintético'])
    with open(os.path.join(out, 'pesadas_sinteticas.csv'), 'w', newline='') as f: csv.writer(f, delimiter=';').writerows(pes)
