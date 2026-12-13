"""Edición mínima de bloques KOP exportados con TIA Openness (SimaticML, FlgNet v5).

Operaciones que necesita la V2.10i, sobre el XML real exportado:
  - localizar redes, partes y bobinas por operando;
  - insertar una expresión (contactos en serie, ramas OR, comparadores) delante de un pin;
  - quitar un elemento de una cadena en serie (bypass);
  - borrar un "rung" (una bobina y lo que solo la alimenta a ella);
  - añadir rungs nuevos (bobinas, Move, Add, TONR) a una red, o crear una red nueva en una posición;
  - añadir miembros de interfaz; renombrar accesos.

Expresiones (tuplas):
  ('C', 'operando')            contacto NA     ('N', 'operando')  contacto NC
  ('AND', [e1, e2, ...])       serie           ('OR', [e1, e2, ...])  paralelo (parte O)
  ('CMP', 'Lt', a, b, 'Int')   comparador con SrcType
Operandos: '"DB".a.b' (global), '"Tag"' (variable PLC), '#a.b' (local), '5' / '5:DInt' (literal), 'T#0MS' (constante tipada).
"""
import copy
import re
from lxml import etree

NS_FLG = 'http://www.siemens.com/automation/Openness/SW/NetworkSource/FlgNet/v5'
NS_IF = 'http://www.siemens.com/automation/Openness/SW/Interface/v5'
F = '{%s}' % NS_FLG
I = '{%s}' % NS_IF


def _local(tag):
    return tag.split('}')[-1]


class Block:
    def __init__(self, path):
        parser = etree.XMLParser(remove_blank_text=False)
        self.tree = etree.parse(path, parser)
        self.root = self.tree.getroot()
        self.blk = next(e for e in self.root if _local(e.tag).startswith('SW.Blocks.'))

    # ------------------------------------------------------------------ redes
    def units(self):
        return [cu for cu in self.blk.iter() if _local(cu.tag) == 'SW.Blocks.CompileUnit']

    def net(self, n):
        """Red n (1..N) como objeto Net."""
        return Net(self.units()[n - 1])

    def net_by_title(self, title_start):
        for cu in self.units():
            if Net(cu).title().startswith(title_start):
                return Net(cu)
        raise KeyError(title_start)

    def index_of_title(self, title_start):
        for i, cu in enumerate(self.units(), 1):
            if Net(cu).title().startswith(title_start):
                return i
        raise KeyError(title_start)

    def insert_net_after(self, n, title, comment):
        """Crea una red KOP vacía detrás de la red n (0 = al principio). Devuelve Net."""
        ref = self.units()[0]
        new = copy.deepcopy(ref)
        flg = new.find('.//' + F + 'FlgNet')
        for ch in list(flg):
            flg.remove(ch)
        etree.SubElement(flg, F + 'Parts')
        etree.SubElement(flg, F + 'Wires')
        net = Net(new)
        net.set_text('Title', title)
        net.set_text('Comment', comment)
        units = self.units()
        if n == 0:
            units[0].addprevious(new)
        else:
            units[n - 1].addnext(new)
        return net

    def renumber_ids(self):
        """IDs (hex) únicos en todo el documento, en orden."""
        k = 0
        for e in self.root.iter():
            if isinstance(e.tag, str) and e.get('ID') is not None:
                e.set('ID', format(k, 'X'))
                k += 1

    # -------------------------------------------------------------- interfaz
    def section(self, name):
        for s in self.blk.iter(I + 'Section'):
            if s.get('Name') == name and _local(s.getparent().tag) == 'Sections' \
                    and _local(s.getparent().getparent().tag) == 'Interface':
                return s
        raise KeyError(name)

    def member(self, name):
        for m in self.blk.iter(I + 'Member'):
            if m.get('Name') == name:
                return m
        return None

    def add_static_bool(self, name, comment, like=None):
        sec = self.section('Static')
        if self.member(name) is not None:
            raise ValueError('ya existe ' + name)
        tpl = None
        for m in sec.findall(I + 'Member'):
            if m.get('Datatype') == 'Bool':
                tpl = m
                break
        new = copy.deepcopy(tpl)
        new.set('Name', name)
        for c in new.findall(I + 'Comment'):
            new.remove(c)
        for c in new.findall(I + 'StartValue'):
            new.remove(c)
        cm = etree.SubElement(new, I + 'Comment')
        t = etree.SubElement(cm, I + 'MultiLanguageText', Lang='en-US')
        t.text = comment
        anchor = self.member(like) if like else None
        if anchor is not None:
            anchor.addnext(new)
        else:
            # detrás del último Bool estático
            bools = [m for m in sec.findall(I + 'Member') if m.get('Datatype') == 'Bool']
            bools[-1].addnext(new)
        new.tail = tpl.tail
        return new

    def add_static_like(self, name, like, comment):
        """Estática nueva copiando la definición de otra (p. ej. un TON_TIME con sus secciones)."""
        tpl = self.member(like)
        new = copy.deepcopy(tpl)
        new.set('Name', name)
        for c in new.findall(I + 'Comment'):
            for t in c:
                t.text = comment
        tpl.addnext(new)
        new.tail = tpl.tail
        return new

    def set_member_comment(self, name, comment):
        m = self.member(name)
        for c in m.findall(I + 'Comment'):
            for t in c:
                t.text = comment

    def add_temp(self, name, datatype, comment):
        sec = self.section('Temp')
        m = etree.SubElement(sec, I + 'Member', Name=name, Datatype=datatype)
        cm = etree.SubElement(m, I + 'Comment')
        t = etree.SubElement(cm, I + 'MultiLanguageText', Lang='en-US')
        t.text = comment
        return m

    def retype_timer(self, old, new, datatype, comment):
        m = self.member(old)
        m.set('Name', new)
        m.set('Datatype', datatype)
        for s in m.findall(I + 'Sections'):
            m.remove(s)
        for c in m.findall(I + 'Comment'):
            for t in c:
                t.text = comment

    def set_block_comment_suffix(self, text):
        pass

    def write(self, path):
        # TIA exige los elementos en el orden del flujo (Parts/Access y destinos del Powerrail):
        # "The elements must be sorted according to the current flow". Validado: sobre los 205
        # networks de los exports reales deja el orden idéntico al de TIA.
        from flujo import normalizar
        for flg in self.root.iter(F + 'FlgNet'):
            normalizar(flg)
        self.renumber_ids()
        self.tree.write(path, xml_declaration=True, encoding='utf-8')


class Net:
    def __init__(self, cu):
        self.cu = cu
        self.flg = cu.find('.//' + F + 'FlgNet')
        self.parts = self.flg.find(F + 'Parts')
        self.wires = self.flg.find(F + 'Wires')

    # ------------------------------------------------------------- textos
    def _text_el(self, comp):
        for mt in self.cu.iter():
            if _local(mt.tag) == 'MultilingualText' and mt.get('CompositionName') == comp:
                for t in mt.iter():
                    if _local(t.tag) == 'Text':
                        return t
        return None

    def title(self):
        t = self._text_el('Title')
        return (t.text or '') if t is not None else ''

    def set_text(self, comp, text):
        t = self._text_el(comp)
        if t is None:
            raise KeyError(comp)
        t.text = text

    def append_comment(self, text):
        t = self._text_el('Comment')
        t.text = ((t.text or '').rstrip() + ' ' + text).strip()

    # ------------------------------------------------------------ uids
    def _next_uid(self):
        u = [int(e.get('UId')) for e in self.flg.iter() if e.get('UId') is not None and e.getparent() is not None
             and _local(e.tag) in ('Access', 'Part', 'Call', 'Wire', 'Instance', 'OpenCon')]
        return max(u + [20]) + 1

    def _add_part_el(self, el, before=None):
        if before is not None:
            before.addprevious(el)
        else:
            # Accesos antes que las partes
            if _local(el.tag) == 'Access':
                first_part = next((p for p in self.parts if _local(p.tag) in ('Part', 'Call')), None)
                if first_part is not None:
                    first_part.addprevious(el)
                    return
            self.parts.append(el)

    def access(self, operand):
        uid = str(self._next_uid())
        op = operand.strip()
        if op.startswith('#'):
            a = etree.Element(F + 'Access', Scope='LocalVariable', UId=uid)
            sym = etree.SubElement(a, F + 'Symbol')
            for c in op[1:].split('.'):
                etree.SubElement(sym, F + 'Component', Name=c)
        elif op.startswith('"'):
            m = re.match(r'"([^"]+)"(.*)$', op)
            comps = [m.group(1)] + [c for c in m.group(2).split('.') if c]
            a = etree.Element(F + 'Access', Scope='GlobalVariable', UId=uid)
            sym = etree.SubElement(a, F + 'Symbol')
            for c in comps:
                etree.SubElement(sym, F + 'Component', Name=c)
        elif re.match(r'^[A-Za-z]+#', op):
            a = etree.Element(F + 'Access', Scope='TypedConstant', UId=uid)
            c = etree.SubElement(a, F + 'Constant')
            etree.SubElement(c, F + 'ConstantValue').text = op
        else:
            val, _, typ = op.partition(':')
            a = etree.Element(F + 'Access', Scope='LiteralConstant', UId=uid)
            c = etree.SubElement(a, F + 'Constant')
            etree.SubElement(c, F + 'ConstantType').text = typ or 'Int'
            etree.SubElement(c, F + 'ConstantValue').text = val
        self._add_part_el(a)
        return uid

    def part(self, name, negated=False, templates=(), automatic=(), instance=None, version=None):
        uid = str(self._next_uid())
        attrs = {'Name': name}
        if version:
            attrs['Version'] = version
        attrs['UId'] = uid
        p = etree.Element(F + 'Part', **attrs)
        if instance:
            iu = str(int(uid) + 1)
            # reserva un UId para la instancia
            inst = etree.SubElement(p, F + 'Instance', Scope='LocalVariable', UId=iu)
            for c in instance.lstrip('#').split('.'):
                etree.SubElement(inst, F + 'Component', Name=c)
        if negated:
            etree.SubElement(p, F + 'Negated', Name='operand')
        for (tn, tt, tv) in templates:
            etree.SubElement(p, F + 'TemplateValue', Name=tn, Type=tt).text = tv
        for an in automatic:
            etree.SubElement(p, F + 'AutomaticTyped', Name=an)
        self._add_part_el(p)
        return uid

    # ------------------------------------------------------------ cables
    def _wires(self):
        return list(self.wires)

    def source_of(self, uid, pin):
        """('RAIL',) o (uid,pin) que alimenta (uid,pin); None si no hay."""
        for w in self._wires():
            els = list(w)
            if any(_local(e.tag) == 'NameCon' and e.get('UId') == uid and e.get('Name') == pin for e in els):
                first = els[0]
                if _local(first.tag) == 'Powerrail':
                    return ('RAIL',)
                if _local(first.tag) == 'NameCon' and not (first.get('UId') == uid and first.get('Name') == pin):
                    return (first.get('UId'), first.get('Name'))
        return None

    def _wire_from(self, src):
        for w in self._wires():
            first = list(w)[0]
            if src == ('RAIL',) and _local(first.tag) == 'Powerrail':
                return w
            if src != ('RAIL',) and _local(first.tag) == 'NameCon' and \
                    first.get('UId') == src[0] and first.get('Name') == src[1]:
                return w
        return None

    def _new_wire(self, first_el):
        w = etree.SubElement(self.wires, F + 'Wire', UId=str(self._next_uid()))
        w.append(first_el)
        return w

    def connect(self, src, uid, pin, index=None):
        """Cable de src a (uid,pin). index: posición dentro del cable (orden de las ramas)."""
        w = self._wire_from(src)
        if w is None:
            if src == ('RAIL',):
                w = self._new_wire(etree.Element(F + 'Powerrail'))
            else:
                w = self._new_wire(etree.Element(F + 'NameCon', UId=src[0], Name=src[1]))
        nc = etree.Element(F + 'NameCon', UId=uid, Name=pin)
        if index is None:
            w.append(nc)
        else:
            w.insert(index, nc)

    def disconnect(self, uid, pin):
        """Quita (uid,pin) del cable que lo alimenta; borra el cable si queda vacío."""
        for w in self._wires():
            for e in list(w):
                if _local(e.tag) == 'NameCon' and e.get('UId') == uid and e.get('Name') == pin and e is not list(w)[0]:
                    w.remove(e)
                    if len(w) <= 1:
                        self.wires.remove(w)
                    return

    def dests_of(self, uid, pin):
        w = self._wire_from((uid, pin))
        if w is None:
            return []
        return [(e.get('UId'), e.get('Name')) for e in list(w)[1:] if _local(e.tag) == 'NameCon']

    def bind(self, uid, pin, operand):
        au = self.access(operand)
        if _is_out_pin(pin):
            w = self._new_wire(etree.Element(F + 'NameCon', UId=uid, Name=pin))
            w.append(etree.Element(F + 'IdentCon', UId=au))
        else:
            w = self._new_wire(etree.Element(F + 'IdentCon', UId=au))
            w.append(etree.Element(F + 'NameCon', UId=uid, Name=pin))

    # ------------------------------------------------------------ expresiones
    def build(self, expr, src):
        """Construye expr alimentada desde src. Devuelve la salida (uid,'out')."""
        k = expr[0]
        if k in ('C', 'N'):
            u = self.part('Contact', negated=(k == 'N'))
            self.connect(src, u, 'in')
            self.bind(u, 'operand', expr[1])
            return (u, 'out')
        if k == 'AND':
            cur = src
            for e in expr[1]:
                cur = self.build(e, cur)
            return cur
        if k == 'OR':
            n = len(expr[1])
            outs = [self.build(e, src) for e in expr[1]]
            o = self.part('O', templates=[('Card', 'Cardinality', str(n))])
            for i, out in enumerate(outs, 1):
                self.connect(out, o, 'in%d' % i)
            return (o, 'out')
        if k == 'CMP':
            _, op, a, b, t = expr
            u = self.part(op, templates=[('SrcType', 'Type', t)])
            self.connect(src, u, 'pre')
            self.bind(u, 'in1', a)
            self.bind(u, 'in2', b)
            return (u, 'out')
        if k == 'P':  # ('P', expr, 'memoria'): flanco positivo (P_TRIG en caja)
            inner = self.build(expr[1], src)
            u = self.part('PBox')
            self.connect(inner, u, 'in')
            self.bind(u, 'bit', expr[2])
            return (u, 'out')
        raise ValueError(k)

    def insert_before(self, uid, pin, expr):
        """Mete expr en serie delante de (uid,pin), manteniendo la posición de la rama."""
        src = self.source_of(uid, pin)
        w = self._wire_from(src)
        idx = None
        for i, e in enumerate(list(w)):
            if _local(e.tag) == 'NameCon' and e.get('UId') == uid and e.get('Name') == pin:
                idx = i
        w.remove(list(w)[idx])
        # el primer elemento nuevo ocupa la posición de la rama original
        out = self._build_at(expr, src, idx)
        self.connect(out, uid, pin)
        if len(w) <= 1:
            self.wires.remove(w)
        return out

    def _build_at(self, expr, src, idx):
        k = expr[0]
        if k in ('C', 'N'):
            u = self.part('Contact', negated=(k == 'N'))
            self.connect(src, u, 'in', index=idx)
            self.bind(u, 'operand', expr[1])
            return (u, 'out')
        if k == 'AND':
            first = self._build_at(expr[1][0], src, idx)
            cur = first
            for e in expr[1][1:]:
                cur = self.build(e, cur)
            return cur
        if k == 'CMP':
            _, op, a, b, t = expr
            u = self.part(op, templates=[('SrcType', 'Type', t)])
            self.connect(src, u, 'pre', index=idx)
            self.bind(u, 'in1', a)
            self.bind(u, 'in2', b)
            return (u, 'out')
        if k == 'OR':
            outs = [self._build_at(expr[1][0], src, idx)] + [self.build(e, src) for e in expr[1][1:]]
            o = self.part('O', templates=[('Card', 'Cardinality', str(len(outs)))])
            for i, out in enumerate(outs, 1):
                self.connect(out, o, 'in%d' % i)
            return (o, 'out')
        raise ValueError(k)

    def replace_part(self, uid, expr, in_pin='in', out_pin='out'):
        """Sustituye un elemento en serie (p. ej. un contacto) por expr."""
        src = self.source_of(uid, in_pin)
        dests = self.dests_of(uid, out_pin)
        w = self._wire_from(src)
        idx = [i for i, e in enumerate(list(w)) if _local(e.tag) == 'NameCon' and e.get('UId') == uid][0]
        self._remove_part(uid)
        if len(w) <= 1 and w.getparent() is not None:
            self.wires.remove(w)
        out = self._build_at(expr, src, idx)
        for d in dests:
            self.connect(out, d[0], d[1])
        return out

    def bypass(self, uid, in_pin='pre', out_pin='out'):
        """Quita un elemento de una cadena en serie: su fuente pasa a alimentar sus destinos."""
        src = self.source_of(uid, in_pin)
        dests = self.dests_of(uid, out_pin)
        w = self._wire_from(src)
        idx = [i for i, e in enumerate(list(w)) if _local(e.tag) == 'NameCon' and e.get('UId') == uid][0]
        self._remove_part(uid)
        for j, d in enumerate(dests):
            self.connect(src, d[0], d[1], index=idx + j)

    def _remove_part(self, uid):
        """Borra la parte, sus operandos y todos los cables/conexiones que la tocan."""
        acc_to_check = []
        for w in self._wires():
            els = list(w)
            touches = [e for e in els if _local(e.tag) == 'NameCon' and e.get('UId') == uid]
            if not touches:
                continue
            first = els[0]
            if _local(first.tag) == 'NameCon' and first.get('UId') == uid:
                acc_to_check += [e.get('UId') for e in els if _local(e.tag) == 'IdentCon']
                self.wires.remove(w)  # cable que sale de la parte
                continue
            if _local(first.tag) == 'IdentCon':
                acc_to_check.append(first.get('UId'))
                self.wires.remove(w)
                continue
            for e in touches:
                w.remove(e)
            if len(w) <= 1:
                self.wires.remove(w)
        for p in list(self.parts):
            if p.get('UId') == uid:
                self.parts.remove(p)
        for au in acc_to_check:
            used = any(_local(e.tag) == 'IdentCon' and e.get('UId') == au for e in self.wires.iter())
            if not used:
                for p in list(self.parts):
                    if p.get('UId') == au:
                        self.parts.remove(p)

    def delete_rung(self, uid):
        """Borra la parte uid y, hacia atrás, todo lo que solo la alimenta a ella."""
        pins = [e.get('Name') for e in self.wires.iter(F + 'NameCon') if e.get('UId') == uid]
        srcs = []
        for pin in set(pins):
            s = self.source_of(uid, pin)
            if s and s != ('RAIL',):
                srcs.append(s)
        self._remove_part(uid)
        for s in srcs:
            if not self.dests_of(*s):
                self.delete_rung(s[0])

    # ------------------------------------------------------------ salidas
    def coil(self, src, kind, operand):
        u = self.part(kind)
        self.connect(src, u, 'in')
        self.bind(u, 'operand', operand)
        return u

    def move(self, src, value, outs):
        u = self.part('Move', templates=[('Card', 'Cardinality', str(len(outs)))])
        self.connect(src, u, 'en')
        self.bind(u, 'in', value)
        for i, o in enumerate(outs, 1):
            self.bind(u, 'out%d' % i, o)
        return u

    def add(self, src, a, b, out):
        u = self.part('Add', templates=[('Card', 'Cardinality', '2')], automatic=['SrcType'])
        self.connect(src, u, 'en')
        self.bind(u, 'in1', a)
        self.bind(u, 'in2', b)
        self.bind(u, 'out', out)
        return u

    def rung(self, expr, outputs):
        """Rung nuevo desde la barra: expr → lista de salidas ('S'|'R'|'=' , operando) o ('MOVE', valor, [destinos])."""
        out = self.build(expr, ('RAIL',)) if expr is not None else ('RAIL',)
        for o in outputs:
            if o[0] in ('S', 'R', '='):
                self.coil(out, {'S': 'SCoil', 'R': 'RCoil', '=': 'Coil'}[o[0]], o[1])
            elif o[0] == 'MOVE':
                self.move(out, o[1], o[2])
            elif o[0] == 'ADD':
                self.add(out, o[1], o[2], o[3])
            elif o[0] == 'TON':  # ('TON', '#instancia', PT, expr_tras_Q, [salidas])
                u = self.part('TON', version='1.0', instance=o[1], templates=[('time_type', 'Type', 'Time')])
                self.connect(out, u, 'IN')
                self.bind(u, 'PT', o[2])
                # TIA exige el pin ET cableado aunque no se use: NameCon ET -> OpenCon (como en sus exports)
                w = self._new_wire(etree.Element(F + 'NameCon', UId=u, Name='ET'))
                etree.SubElement(w, F + 'OpenCon', UId=str(self._next_uid()))
                q = self.build(o[3], (u, 'Q')) if o[3] is not None else (u, 'Q')
                for oo in o[4]:
                    self.coil(q, {'S': 'SCoil', 'R': 'RCoil', '=': 'Coil'}[oo[0]], oo[1])
            else:
                raise ValueError(o)
        return out

    # ------------------------------------------------------------ búsqueda
    def operand_of(self, uid, pin='operand'):
        for w in self._wires():
            els = list(w)
            idc = [e for e in els if _local(e.tag) == 'IdentCon']
            if idc and any(_local(e.tag) == 'NameCon' and e.get('UId') == uid and e.get('Name') == pin for e in els):
                au = idc[0].get('UId')
                for p in self.parts:
                    if p.get('UId') == au:
                        return _acc_text(p)
        return None

    def find(self, name, operand=None, pin='operand', negated=None):
        """UIds de las partes 'name' cuyo pin tiene ese operando."""
        res = []
        for p in self.parts:
            if _local(p.tag) != 'Part' or p.get('Name') != name:
                continue
            if negated is not None:
                isneg = p.find(F + 'Negated') is not None
                if isneg != negated:
                    continue
            if operand is None or self.operand_of(p.get('UId'), pin) == operand:
                res.append(p.get('UId'))
        return res

    def find_one(self, name, operand=None, pin='operand', negated=None):
        r = self.find(name, operand, pin, negated)
        if len(r) != 1:
            raise LookupError('%s %s %s: %d coincidencias' % (name, pin, operand, len(r)))
        return r[0]

    def rename_access(self, old_first, new_first):
        """Cambia el primer componente de los accesos locales (p. ej. TON_Acum → TONR_Acum)."""
        for e in self.flg.iter(F + 'Component'):
            if e.get('Name') == old_first and _local(e.getparent().getparent().tag) in ('Access', 'Part'):
                e.set('Name', new_first)
        for e in self.flg.iter(F + 'Instance'):
            for c in e.findall(F + 'Component'):
                if c.get('Name') == old_first:
                    c.set('Name', new_first)


def _is_out_pin(pin):
    return bool(re.match(r'^(out\d*|Q|ET|eno|ENO|Ret_Val|CV|CQ)$', pin))


def _acc_text(a):
    sc = a.get('Scope')
    if sc in ('LiteralConstant', 'TypedConstant'):
        return a.find('.//' + F + 'ConstantValue').text
    comps = [c.get('Name') for c in a.iter(F + 'Component')]
    if sc == 'LocalVariable':
        return '#' + '.'.join(comps)
    return '"%s"' % comps[0] + ''.join('.' + c for c in comps[1:])


def check(block):
    """Comprobaciones estructurales: UIds únicos por red, cada pin con una sola fuente, NameCon a partes existentes."""
    errs = []
    for i, cu in enumerate(block.units(), 1):
        n = Net(cu)
        uids = [e.get('UId') for e in n.flg.iter() if _local(e.tag) in ('Access', 'Part', 'Call', 'Wire')
                and e.get('UId') is not None]
        inst = [e.get('UId') for e in n.flg.iter() if _local(e.tag) == 'Instance' and e.get('UId')]
        allu = uids + inst
        if len(allu) != len(set(allu)):
            errs.append('red %d: UId duplicado' % i)
        parts = {p.get('UId') for p in n.parts}
        seen = {}
        for w in n.wires:
            els = list(w)
            for e in els:
                if _local(e.tag) in ('NameCon', 'IdentCon') and e.get('UId') not in parts:
                    errs.append('red %d: cable %s a UId inexistente %s' % (i, w.get('UId'), e.get('UId')))
            for e in els[1:]:
                if _local(e.tag) == 'NameCon' and not _is_out_pin(e.get('Name')):
                    k = (e.get('UId'), e.get('Name'))
                    if k in seen:
                        errs.append('red %d: pin %s con dos fuentes' % (i, k))
                    seen[k] = 1
            if len(els) < 2:
                errs.append('red %d: cable %s sin destino' % (i, w.get('UId')))
        for p in n.parts:
            if _local(p.tag) == 'Access':
                used = any(_local(e.tag) == 'IdentCon' and e.get('UId') == p.get('UId') for e in n.wires.iter())
                if not used:
                    errs.append('red %d: acceso %s sin usar' % (i, p.get('UId')))
    return errs
