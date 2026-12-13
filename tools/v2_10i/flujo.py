"""Ordena Parts/Access/Wires de un FlgNet según el flujo (como los exporta TIA).
TIA rechaza la importación si los elementos no siguen el flujo ("must be sorted according to the current flow")."""
import re
from lxml import etree

NS = 'http://www.siemens.com/automation/Openness/SW/NetworkSource/FlgNet/v5'
F = '{%s}' % NS


def _pinkey(p):
    m = re.match(r'([A-Za-z_]*?)(\d*)$', p)
    base, num = m.group(1), m.group(2)
    pri = {'pre': 0, 'en': 1, 'in': 2, 'IN': 2, 'S': 3, 'R': 4, 'R1': 4}.get(base, 5)
    return (pri, base, int(num) if num else 0)


def normalizar(flg):
    parts_el = flg.find(F + 'Parts')
    wires_el = flg.find(F + 'Wires')
    elems = list(parts_el)
    acc = [e for e in elems if e.tag == F + 'Access']
    prt = [e for e in elems if e.tag != F + 'Access']
    if not prt:
        return
    idx = {e.get('UId'): i for i, e in enumerate(elems)}
    isacc = {e.get('UId') for e in acc}
    wires = list(wires_el)
    preds = {e.get('UId'): [] for e in prt}      # part -> [(pin, src_part)]
    opnd = {e.get('UId'): [] for e in prt}       # part -> [(pin, access)]
    succ = {e.get('UId'): set() for e in prt}
    for w in wires:
        cons = list(w)
        nc = [c for c in cons if c.tag == F + 'NameCon']
        ic = [c for c in cons if c.tag == F + 'IdentCon']
        if cons and cons[0].tag == F + 'Powerrail':
            continue
        if ic and nc:
            for c in nc:
                for a in ic:
                    opnd[c.get('UId')].append((c.get('Name'), a.get('UId')))
            continue
        if len(nc) >= 2:
            src = nc[0]
            for d in nc[1:]:
                preds[d.get('UId')].append((d.get('Name'), src.get('UId')))
                succ[src.get('UId')].add(d.get('UId'))
    # orden de rungs: por el índice mínimo de sus antecesores
    memo = {}

    def anc_min(u, seen=None):
        if u in memo:
            return memo[u]
        r = idx[u]
        for _, s in preds[u]:
            r = min(r, anc_min(s))
        memo[u] = r
        return r

    sinks = [e.get('UId') for e in prt if not succ[e.get('UId')]]
    sinks.sort(key=lambda u: (anc_min(u), idx[u]))
    order, done = [], set()

    def visit(u):
        if u in done:
            return
        done.add(u)
        for _, s in sorted(preds[u], key=lambda x: _pinkey(x[0])):
            visit(s)
        order.append(u)

    for s in sinks:
        visit(s)
    for e in prt:  # por si acaso
        visit(e.get('UId'))
    pos = {u: i for i, u in enumerate(order)}
    # Access: por primer uso según el orden de las partes (pin)
    aord, aseen = [], set()
    for u in order:
        for _, a in opnd[u]:  # en el orden de los Wires (como exporta TIA)
            if a not in aseen:
                aseen.add(a); aord.append(a)
    for e in acc:
        if e.get('UId') not in aseen:
            aseen.add(e.get('UId')); aord.append(e.get('UId'))
    byid = {e.get('UId'): e for e in elems}
    tail = parts_el.text
    for e in elems:
        parts_el.remove(e)
    for u in aord + order:
        parts_el.append(byid[u])
    # Wires: se conserva su orden (TIA no lo exige; ver validación en el export real)
    ws = list(wires)
    # Powerrail: destinos en el orden de las partes
    for w in ws:
        cons = list(w)
        if cons and cons[0].tag == F + 'Powerrail':
            ncs = cons[1:]
            for c in ncs:
                w.remove(c)
            for c in sorted(ncs, key=lambda c: pos.get(c.get('UId'), 10**6)):
                w.append(c)


def firma(flg):
    p = [e.get('UId') for e in flg.find(F + 'Parts')]
    w = [e.get('UId') for e in flg.find(F + 'Wires')]
    pr = [[c.get('UId') for c in ww] for ww in flg.find(F + 'Wires') if len(ww) and ww[0].tag == F + 'Powerrail']
    return p, w, pr


def renumerar_uid(flg):
    """UIds consecutivos en orden de documento (como los exporta TIA) y referencias actualizadas."""
    defs = [e for e in flg.iter() if isinstance(e.tag, str) and e.get('UId') is not None
            and e.tag not in (F + 'NameCon', F + 'IdentCon')]
    if not defs:
        return
    start = min(int(e.get('UId')) for e in defs)
    mapa = {}
    for k, e in enumerate(defs):
        mapa[e.get('UId')] = str(start + k)
    for e in defs:
        e.set('UId', mapa[e.get('UId')])
    for c in flg.iter(F + 'NameCon', F + 'IdentCon'):
        c.set('UId', mapa[c.get('UId')])
