"""Fase 0 (Issue #10): análisis offline de trazas TIA (CSV) + pesadas. Compara, sobre los MISMOS datos, el
modelo B (caudal constante = media de los M periodos previos) y B+P (Q = K·(P−P0)^α, K recalibrado con las M ventanas
previas; α y P0 ajustados SOLO con las trazas de calibración).

Uso:
  python3 -I analisis_fase0.py --trazas DIR --pesadas FASE0_PESADAS.csv [--calib C1,C2] [--mlpp 6.757]
         [--col-t Time] [--col-hsc1 ...] [--col-hsc2 ...] [--col-ev1 ...] [--col-ev2 ...] [--col-p ...]
         [--col-b0 ... --col-b1 ... --col-b2 ...] [--escala-p a,b]  (P_bar = a*valor + b; por defecto valor ya en bar)
Cada CSV de traza se llama <condición>_<nº>.csv (p. ej. C4_07.csv), igual que la columna 'traza' de las pesadas.
Salida: informe en texto (resolución real, periodos, errores de predicción por tramo, ajuste de cola y go/no-go orientativo).
"""
import argparse, csv, glob, math, os, re, statistics as st

def leer_csv(fn):
    raw = open(fn, encoding='utf-8-sig', errors='replace').read().splitlines()
    sep = ';' if raw and raw[0].count(';') >= raw[0].count(',') else ','
    rows = [r for r in csv.reader(raw, delimiter=sep)]
    hi = next(i for i, r in enumerate(rows) if sum(1 for c in r if re.search(r'[A-Za-z]', c)) >= 2)
    hdr = [c.strip() for c in rows[hi]]
    def num(x):
        x = x.strip().replace(' ', '')
        if x.count(',') == 1 and '.' not in x: x = x.replace(',', '.')
        if x.lower() in ('true', 'verdadero'): return 1.0
        if x.lower() in ('false', 'falso'): return 0.0
        return float(x)
    data = {h: [] for h in hdr}
    for r in rows[hi + 1:]:
        if len(r) < len(hdr): continue
        try: vals = [num(c) for c in r[:len(hdr)]]
        except ValueError: continue
        for h, v in zip(hdr, vals): data[h].append(v)
    return data

def col(data, nombre):
    if nombre in data: return data[nombre]
    for h in data:
        if nombre.lower() in h.lower(): return data[h]
    raise KeyError(f'columna {nombre!r} no encontrada; hay: {list(data)}')

def flancos(t, hsc):
    ed = []
    for i in range(1, len(hsc)):
        d = int(round(hsc[i] - hsc[i - 1]))
        if d > 0: ed += [t[i]] * d
    return ed

def caida(t, ev):
    for i in range(1, len(ev)):
        if ev[i - 1] > 0.5 and ev[i] < 0.5: return t[i]
    return None

def integral(t, P, a, b, P0, alpha):
    """∫ (P−P0)^α dt entre a y b (rectángulos con la muestra anterior: causal, como el PLC)."""
    s = 0.0
    for i in range(1, len(t)):
        lo, hi = max(t[i - 1], a), min(t[i], b)
        if hi > lo: s += max(P[i - 1] - P0, 1e-6) ** alpha * (hi - lo)
    return s

def predecir_B(ed, k, M, mlpp):
    per = (ed[k - 1] - ed[k - 1 - M]) / M
    return ed[k - 1] + per

def predecir_BP(ed, k, M, mlpp, t, P, P0, alpha):
    den = integral(t, P, ed[k - 1 - M], ed[k - 1], P0, alpha)
    if den <= 0: return None
    K = M * mlpp / den
    acc = 0.0
    for i in range(1, len(t)):
        if t[i] <= ed[k - 1]: continue
        lo = max(t[i - 1], ed[k - 1]); q = K * max(P[i - 1] - P0, 1e-6) ** alpha
        if acc + q * (t[i] - lo) >= mlpp: return lo + (mlpp - acc) / q
        acc += q * (t[i] - lo)
    return None

def tramo(tk, t, step, ev_otro):
    # 'rampa' si el step cambió en los 1,5 s anteriores; 'E2' si el otro grifo cerró en los 0,6 s anteriores
    if ev_otro is not None and 0 <= tk - ev_otro <= 0.6: return 'E2'
    for i in range(1, len(t)):
        if t[i] > tk: break
        if step[i] != step[i - 1] and tk - t[i] <= 1.5: return 'rampa'
    return 'estable'

def analizar(trazas, a, M, mlpp, P0=0.0, alpha=0.5, modelo='B'):
    errs = []
    for nombre, d in trazas.items():
        for g in (0, 1):
            ed = d['ed'][g]; cierre = d['cierre'][g]
            if cierre is None: continue
            for k in range(M + 1, len(ed)):
                if ed[k] > cierre: break
                if d['stepf'](ed[k - 1 - M]) != 1: continue        # ventanas completas en step 1
                tp = predecir_B(ed, k, M, mlpp) if modelo == 'B' else predecir_BP(ed, k, M, mlpp, d['t'], d['P'], P0, alpha)
                if tp is None: continue
                q = mlpp / (ed[k] - ed[k - 1])
                errs.append(((tp - ed[k]) * q, tramo(ed[k], d['t'], d['step'], d['cierre'][1 - g]), nombre, g + 1))
    return errs

def resumen(errs, etiqueta):
    out = []
    for tr in ('estable', 'rampa', 'E2', 'todo'):
        e = [x[0] for x in errs if tr == 'todo' or x[1] == tr]
        if len(e) < 3: out.append(f'  {etiqueta:4} {tr:8} n={len(e):3}  (sin datos suficientes)'); continue
        ab = sorted(abs(x) for x in e)
        out.append(f'  {etiqueta:4} {tr:8} n={len(e):3}  sesgo={st.mean(e):+.2f} ml  desv={st.pstdev(e):.2f}  p50={ab[len(ab)//2]:.2f}  p95={ab[int(0.95*(len(ab)-1))]:.2f}  peor={ab[-1]:.2f}')
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--trazas', required=True); ap.add_argument('--pesadas'); ap.add_argument('--calib', default='C1,C2')
    ap.add_argument('--mlpp', type=float, default=1000 / 148); ap.add_argument('--M', type=int, default=3)
    ap.add_argument('--densidad', type=float, default=None)
    for c, dflt in (('t', 'Time'), ('hsc1', 'E_HSC_CAUDALIMETRO_1'), ('hsc2', 'E_HSC_CAUDALIMETRO_2'), ('ev1', 'S_EV_GRIFO_1'),
                    ('ev2', 'S_EV_GRIFO_2'), ('p', 'PRESION'), ('prel1', 'P1_rel'), ('prel2', 'P2_rel'), ('b0', 'S_M3_VEL_BIT_0'), ('b1', 'S_M3_VEL_BIT_1'), ('b2', 'S_M3_VEL_BIT_2')):
        ap.add_argument(f'--col-{c}', default=dflt)
    ap.add_argument('--escala-p', default='1,0'); ap.add_argument('--t-ms', action='store_true', help='la columna de tiempo está en ms')
    a = ap.parse_args()
    ka, kb = (float(x) for x in a.escala_p.split(','))
    trazas = {}
    for fn in sorted(glob.glob(os.path.join(a.trazas, '*.csv'))):
        d = leer_csv(fn); t = col(d, a.col_t); t = [x / 1000 for x in t] if a.t_ms else t
        step = [int(round(x)) + 2 * int(round(y)) + 4 * int(round(z)) for x, y, z in zip(col(d, a.col_b0), col(d, a.col_b1), col(d, a.col_b2))]
        P = [ka * x + kb for x in col(d, a.col_p)]
        h1, h2 = col(d, a.col_hsc1), col(d, a.col_hsc2)
        e1, e2 = col(d, a.col_ev1), col(d, a.col_ev2)
        def stepf(tt, t=t, step=step):
            i = max(0, min(len(t) - 1, next((j for j, x in enumerate(t) if x >= tt), len(t) - 1)))
            return step[i]
        trazas[os.path.splitext(os.path.basename(fn))[0]] = dict(t=t, P=P, step=step, stepf=stepf,
            ed=[flancos(t, h1), flancos(t, h2)], cierre=[caida(t, e1), caida(t, e2)], hsc=[h1, h2])
        try: trazas[os.path.splitext(os.path.basename(fn))[0]]['prel'] = [col(d, a.col_prel1), col(d, a.col_prel2)]
        except KeyError: pass
    if not trazas: raise SystemExit('No hay CSV en ' + a.trazas)
    print(f'Trazas: {len(trazas)}')
    dts = [st.mean([d["t"][i] - d["t"][i - 1] for i in range(1, len(d["t"]))]) for d in trazas.values()]
    print(f'Resolución real (separación media entre muestras): {1000*st.mean(dts):.1f} ms (mín {1000*min(dts):.1f}, máx {1000*max(dts):.1f})')
    # periodos en step 1 antes del cierre
    for nombre, d in list(trazas.items())[:50]:
        for g in (0, 1):
            ed, c = d['ed'][g], d['cierre'][g]
            if c is None or len(ed) < 4: continue
            per = [ed[i] - ed[i - 1] for i in range(1, len(ed)) if ed[i] <= c and d['stepf'](ed[i - 1]) == 1]
            post = sum(1 for x in ed if x > c)
            if per: print(f'  {nombre} grifo {g+1}: {len(per)} periodos en step 1, Q último {a.mlpp/per[-1]:.1f} ml/s, máx/mín={max(per)/min(per):.3f}, pulsos tras cerrar={post}, P al cerrar={d["P"][next(i for i,x in enumerate(d["t"]) if x>=c)]:.3f} bar')
    cal = {n: d for n, d in trazas.items() if n.split('_')[0] in a.calib.split(',')}
    ev = {n: d for n, d in trazas.items() if n not in cal}
    print(f'\nCalibración α, P0 con {len(cal)} trazas ({a.calib}); evaluación con {len(ev)} trazas distintas.')
    best = None
    for alpha in [0.3 + 0.05 * i for i in range(19)]:
        for P0 in [-0.2 + 0.1 * j for j in range(10)]:
            e = [x[0] for x in analizar(cal, a, a.M, a.mlpp, P0, alpha, 'BP')]
            if len(e) >= 3:
                sc = st.mean([x * x for x in e])
                if best is None or sc < best[0]: best = (sc, alpha, P0)
    if best is None: raise SystemExit('Sin ventanas de calibración suficientes')
    _, alpha, P0 = best
    print(f'  ajuste: α={alpha:.2f}  P0={P0:+.2f} bar')
    print('\nError de predicción del siguiente pulso (fuera de muestra), en ml equivalentes:')
    eB = analizar(ev, a, a.M, a.mlpp, modelo='B'); eP = analizar(ev, a, a.M, a.mlpp, P0, alpha, 'BP')
    for l in resumen(eB, 'B') + resumen(eP, 'B+P'): print(l)
    if a.pesadas:
        filas = list(csv.DictReader(open(a.pesadas, encoding='utf-8-sig'), delimiter=';'))
        print('\nPesadas con traza (volumen = peso/densidad):')
        dat = []
        for f in filas:
            tr = (f.get('traza') or '').strip()
            if not tr or tr not in trazas or not (f.get('peso_neto_g') or '').strip(): continue
            dens = a.densidad or float((f.get('densidad_g_ml') or '0.915').replace(',', '.'))
            vol = float(f['peso_neto_g'].replace(',', '.')) / dens
            g = int(f.get('grifo') or 1) - 1; d = trazas[tr]; c = d['cierre'][g]
            if c is None: continue
            if 'prel' not in d: print('  (sin P1_rel/P2_rel en la traza: no se puede calcular la cola; añadir "Dosificado_DB".P1_rel y P2_rel al Trace)'); break
            ic = next(i for i, x in enumerate(d['t']) if x >= c); n_c = d['prel'][g][ic]
            ed = [x for x in d['ed'][g] if x <= c]
            q = a.mlpp * a.M / (ed[-1] - ed[-1 - a.M]) if len(ed) > a.M else None
            if q: dat.append((f['condicion'], vol, n_c * a.mlpp + q * (c - ed[-1]), q, tr))
        for cond in sorted({x[0] for x in dat}):
            v = [x[1] for x in dat if x[0] == cond]; print(f'  {cond}: n={len(v)} media={st.mean(v):.1f} ml desv={st.pstdev(v):.2f}')
        calp = [x for x in dat if x[0] in a.calib.split(',')]
        if calp:
            Tc = st.mean([(x[1] - x[2]) / x[3] for x in calp])
            print(f'  T_cola único (ajustado con {a.calib}): {1000*Tc:.0f} ms')
            for cond in sorted({x[0] for x in dat if x[0] not in a.calib.split(',')}):
                r = [x[1] - (x[2] + x[3] * Tc) for x in dat if x[0] == cond]
                print(f'    {cond}: residuo con T_cola único = media {st.mean(r):+.2f} ml, desv {st.pstdev(r):.2f}  (≈0 → H1 explica; sesgo → H4/H5)')
    print('\nGo/no-go orientativo: comparar p95 y peor de B y B+P en «rampa» y «E2»; B+P solo si mejora claramente sin empeorar «estable».')

if __name__ == '__main__': main()
