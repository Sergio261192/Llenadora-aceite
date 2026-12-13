"""Compara por nombre los valores iniciales (instantánea) de los DB entregados frente al export real."""
import sys, os
from lxml import etree
NS = '{http://www.siemens.com/automation/Openness/SW/Interface/v5}'


def valores(p):
    t = etree.parse(p)
    out = {}
    def walk(m, pref):
        name = pref + m.get('Name')
        sv = m.find(NS + 'StartValue')
        if sv is not None:
            out[name] = sv.text
        for se in m.findall(NS + 'Subelement'):
            s2 = se.find(NS + 'StartValue')
            if s2 is not None:
                out['%s[%s]' % (name, se.get('Path'))] = s2.text
        for sec in m.findall(NS + 'Sections/' + NS + 'Section'):
            for mm in sec.findall(NS + 'Member'):
                walk(mm, name + '.')
    for sec in t.getroot().iter(NS + 'Section'):
        if sec.getparent().getparent().tag.endswith('Interface'):
            for m in sec.findall(NS + 'Member'):
                walk(m, '')
    return out


def main(base, out):
    bl = os.path.join(base, 'PLC_PLC_1', 'Bloques', 'LlenadoraV2')
    print('| DB | Variable | Instantánea | Entrega | |')
    print('|---|---|---|---|---|')
    for db in ('DB_Parametros', 'DB_Parametros_Copia', 'DB_Selectores'):
        a = valores(os.path.join(bl, db + '.xml'))
        b = valores(os.path.join(out, db + '.xml'))
        same = 0
        for k in sorted(set(a) | set(b)):
            if a.get(k) == b.get(k):
                same += 1
                continue
            tipo = 'NUEVO' if k not in a else ('QUITADO' if k not in b else 'CAMBIA')
            print('| %s | %s | %s | %s | %s |' % (db, k, a.get(k, '—'), b.get(k, '— (valor por defecto)'), tipo))
        print('| %s | (resto) | %d variables iguales | | |' % (db, same))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
