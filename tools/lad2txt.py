"""Convierte un bloque KOP (SimaticML, TIA Openness) a texto legible, red a red.
Uso: python3 lad2txt.py bloque.xml > bloque.txt
"""
import sys, re
import xml.etree.ElementTree as ET

CMP = {'Eq': '==', 'Ne': '<>', 'Gt': '>', 'Ge': '>=', 'Lt': '<', 'Le': '<='}


def strip(tag):
    return tag.split('}')[-1]


def access_text(a):
    sc = a.get('Scope')
    if sc in ('LiteralConstant', 'TypedConstant'):
        v = a.find('.//{*}ConstantValue')
        return v.text if v is not None else '?'
    comps = []
    for c in a.iter():
        if strip(c.tag) == 'Component':
            n = c.get('Name')
            idx = [x for x in c if strip(x.tag) == 'Access']
            if idx:
                n += '[' + ','.join(access_text(x) for x in idx) + ']'
            comps.append(n)
    if not comps:
        addr = a.find('.//{*}Address')
        if addr is not None:
            return '%' + addr.get('Area', '') + addr.get('BitOffset', '')
    s = '.'.join(comps)
    if sc == 'GlobalVariable' and comps:
        s = '"' + comps[0] + '"' + ('.' + '.'.join(comps[1:]) if len(comps) > 1 else '')
    elif sc == 'LocalVariable':
        s = '#' + s
    return s


def texts(el, comp):
    for o in el.iter():
        if strip(o.tag) == 'MultilingualText' and o.get('CompositionName') == comp:
            for t in o.iter():
                if strip(t.tag) == 'Text' and t.text:
                    return t.text.strip()
    return ''


def convert_net(flg):
    acc, parts = {}, {}
    for p in flg.find('{*}Parts'):
        tag = strip(p.tag)
        uid = p.get('UId')
        if tag == 'Access':
            acc[uid] = access_text(p)
        elif tag in ('Part', 'Call'):
            if tag == 'Call':
                ci = p.find('{*}CallInfo')
                name = 'CALL ' + ci.get('Name')
                inst = ci.find('{*}Instance')
                instn = access_text(inst) if inst is not None else ''
                neg = set()
            else:
                name = p.get('Name')
                inst = p.find('{*}Instance')
                instn = access_text(inst) if inst is not None else ''
                neg = {n.get('Name') for n in p if strip(n.tag) == 'Negated'}
            parts[uid] = dict(name=name, inst=instn, neg=neg, ins={}, ops={})
    srcmap = {}  # (uid,pin) -> source ('RAIL') or (uid,pin)
    for w in flg.find('{*}Wires'):
        els = list(w)
        src = None
        for e in els:
            t = strip(e.tag)
            if t == 'Powerrail':
                src = 'RAIL'
        first = els[0]
        if src is None and strip(first.tag) == 'NameCon':
            src = (first.get('UId'), first.get('Name'))
        idc = [e for e in els if strip(e.tag) == 'IdentCon']
        for e in els:
            t = strip(e.tag)
            if t == 'NameCon':
                key = (e.get('UId'), e.get('Name'))
                if idc:
                    parts.get(key[0], {}).get('ops', {})[key[1]] = acc.get(idc[0].get('UId'), '?')
                elif src is not None and key != src:
                    srcmap[key] = src
    memo = {}

    def sig(src):
        if src == 'RAIL':
            return '1'
        if src in memo:
            return memo[src]
        uid, pin = src
        p = parts[uid]
        n = p['name']
        def inp(pin2='in'):
            s = srcmap.get((uid, pin2))
            return sig(s) if s else '0'
        r = None
        if n == 'Contact':
            op = p['ops'].get('operand', '?')
            lit = ('NOT ' + op) if 'operand' in p['neg'] else op
            i = inp()
            r = lit if i == '1' else f'{i} AND {lit}'
        elif n in ('PContact', 'NContact'):
            op = p['ops'].get('operand', '?')
            i = inp()
            e = f"{'P' if n[0]=='P' else 'N'}({op})"
            r = e if i == '1' else f'{i} AND {e}'
        elif n == 'O':
            ins = sorted([k for (u, k) in srcmap if u == uid and k.startswith('in')])
            r = '(' + ' OR '.join(sig(srcmap[(uid, k)]) for k in ins) + ')'
        elif n in CMP or n == 'InRange' or n == 'OutRange':
            i = inp('pre') if (uid, 'pre') in srcmap else inp()
            if n in CMP:
                e = f"({p['ops'].get('in1','?')} {CMP[n]} {p['ops'].get('in2','?')})"
            else:
                e = f"{n}({p['ops'].get('min','?')},{p['ops'].get('val','?')},{p['ops'].get('max','?')})"
            r = e if i == '1' else f'{i} AND {e}'
        elif n == 'PBox' or n == 'NBox':
            r = f"{'P' if n[0]=='P' else 'N'}({inp()} ; mem {p['ops'].get('bit','?')})"
        elif n == 'NOT':
            r = f'NOT({inp()})'
        else:
            label = p['inst'] or f"{n}#{uid}"
            r = f'{label}.{pin}'
        memo[src] = r
        return r

    out = []
    for uid, p in parts.items():
        n = p['name']
        if n in ('Coil', 'SCoil', 'RCoil', 'PCoil', 'NCoil', 'SetCoil', 'ResetCoil'):
            s = srcmap.get((uid, 'in'))
            e = sig(s) if s else '0'
            op = p['ops'].get('operand', '?')
            kind = {'Coil': ':=', 'SCoil': 'S', 'RCoil': 'R', 'PCoil': ':= P', 'NCoil': ':= N'}.get(n, n)
            if 'operand' in p['neg'] and n == 'Coil':
                kind = ':= NOT'
            out.append(f'  {op} {kind} [{e}]' if kind not in (':=', ':= NOT') else f'  {op} {kind} {e}')
        elif n in ('Contact', 'PContact', 'NContact', 'O', 'NOT') or n in CMP or n in ('InRange', 'OutRange'):
            continue
        else:
            pins = {}
            for (u, k), s in srcmap.items():
                if u == uid:
                    pins[k] = sig(s)
            for k, v in p['ops'].items():
                pins[k] = v
            label = p['inst'] or f"{n}#{uid}"
            out.append(f'  {n} {label}: ' + ', '.join(f'{k}={v}' for k, v in pins.items()))
    return out


def main(path):
    root = ET.parse(path).getroot()
    blk = next(e for e in root.iter() if strip(e.tag).startswith('SW.Blocks.'))
    name = blk.find('{*}AttributeList/{*}Name').text
    print(f'##### {name}')
    # interfaz
    iface = blk.find('.//{*}Interface')
    if iface is not None:
        for sec in iface.iter():
            if strip(sec.tag) == 'Section':
                mems = [m for m in sec if strip(m.tag) == 'Member']
                if mems:
                    print(f"[{sec.get('Name')}] " + ', '.join(f"{m.get('Name')}:{m.get('Datatype')}" for m in mems))
    i = 0
    for cu in blk.iter():
        if strip(cu.tag) != 'SW.Blocks.CompileUnit':
            continue
        i += 1
        print(f'\n--- Red {i}: {texts(cu, "Title")}')
        c = texts(cu, 'Comment')
        if c:
            print('    // ' + c.replace('\n', '\n    // '))
        flg = cu.find('.//{*}FlgNet')
        if flg is None:
            continue
        for line in convert_net(flg):
            print(line)


if __name__ == '__main__':
    main(sys.argv[1])
