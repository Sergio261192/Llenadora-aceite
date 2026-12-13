"""Cambios HMI (KTP400) de la V2.10i sobre el export real (Exportar_Llenadora.ps1 v2).

Uso: python3 aplicar_hmi_v2_10i.py <carpeta_export> <carpeta_salida>
Genera en <salida>:
  05_Ajustes_Esclusa.xml  + 3 parámetros (Precarga, velocidad lenta M2, pulsos en lento), mismo patrón de 4 campos
  00_Principal.xml        + indicadores "LLENADO OFF" y "PARANDO..." (como MODO AJUSTE)
  11_Llenado.xml          pantalla nueva: LLENADO ON / LLENADO OFF / AVANZAR SIN LLENAR (copia de 09_Lote)
  03_Menu.xml             + botón "LLENADO ON/OFF" a la pantalla 11_Llenado
  TL_Alarmas.xml          + textos A09 y A16 para la cabecera
Se para con error si algo del export no coincide (no adivina).
"""
import copy
import os
import re
import sys
from lxml import etree


def load(p):
    return etree.parse(p, etree.XMLParser(remove_blank_text=False))


def renumber(tree):
    k = 0
    for e in tree.getroot().iter():
        if isinstance(e.tag, str) and e.get('ID') is not None:
            e.set('ID', format(k, 'X'))
            k += 1


def write(tree, p):
    renumber(tree)
    tree.write(p, xml_declaration=True, encoding='utf-8')


def items(tree):
    return [e for e in tree.getroot().iter() if isinstance(e.tag, str) and e.tag.startswith('Hmi.Screen.')
            and e.get('CompositionName') == 'ScreenItems']


def by_name(tree, name):
    r = [e for e in items(tree) if e.findtext('AttributeList/ObjectName') == name]
    if len(r) != 1:
        raise LookupError('%s: %d' % (name, len(r)))
    return r[0]


def set_attr(el, k, v):
    a = el.find('AttributeList/' + k)
    if a is None:
        raise LookupError(k)
    a.text = str(v)


def set_text(el, comp, text):
    for mt in el.iter('MultilingualText'):
        if mt.get('CompositionName') == comp:
            t = mt.find('.//Text')
            t.text = None
            for ch in list(t):
                t.remove(ch)
            body = etree.SubElement(t, 'body')
            etree.SubElement(body, 'p').text = text
            return
    raise LookupError(comp)


def replace_name(el, old, new):
    n = 0
    for x in el.iter('Name'):
        if x.text == old:
            x.text = new
            n += 1
    if n == 0:
        raise LookupError('%s no está en %s' % (old, el.findtext('AttributeList/ObjectName')))


def max_tab(tree):
    return max([int(e.findtext('AttributeList/TabIndex') or -1) for e in items(tree)] + [0])


# ------------------------------------------------------------------ 05: parámetros nuevos
def grupo(tree, tag):
    """Grupo Txt_n / Edit_n / EditA_n / Ver_n / VerE_n cuyo valor es la variable HMI tag."""
    for e in items(tree):
        on = e.findtext('AttributeList/ObjectName') or ''
        m = re.match(r'Edit_(\d+)$', on)
        if m and any(x.text == tag for x in e.iter('Name')):
            n = m.group(1)
            return n, [by_name(tree, p + n) for p in ('Txt_', 'Edit_', 'EditA_', 'Ver_', 'VerE_')]
    raise LookupError(tag)


def add_param(dst, src, src_tag, new_tag, new_idx, left_txt, left_io, top, label, bool_tag=False):
    _, els = grupo(src, src_tag)
    layer = items(dst)[0].getparent()
    tab = max_tab(dst)
    for e in els:
        c = copy.deepcopy(e)
        on = c.findtext('AttributeList/ObjectName')
        pref = on.split('_')[0]
        set_attr(c, 'ObjectName', '%s_%d' % (pref, new_idx))
        set_attr(c, 'Top', top)
        set_attr(c, 'Left', left_txt if pref == 'Txt' else left_io)
        if pref == 'Txt':
            set_text(c, 'Text', label)
        else:
            replace_name(c, src_tag, new_tag)
            if bool_tag and c.find('AttributeList/FormatPattern') is not None:
                # variable Bool: TIA no admite el patrón numérico con signo de la plantilla (s999)
                set_attr(c, 'FormatPattern', '9')
                set_attr(c, 'FieldLength', 1)
            if c.find('AttributeList/TabIndex') is not None and pref == 'Edit':
                tab += 1
                set_attr(c, 'TabIndex', tab)
        layer.append(c)


def patch_05(hmi, s04, s06, out):
    dst = load(os.path.join(hmi, 'Pantallas', '05_Ajustes_Esclusa.xml'))
    for x in items(dst):
        on = x.findtext('AttributeList/ObjectName') or ''
        if re.match(r'(Txt|Edit|EditA|Ver|VerE)_1[0-2]$', on):
            raise ValueError('05 ya tiene ' + on)
    add_param(dst, s06, 'V2_P_Vel_M2', 'V2_P_Precarga_On', 10, 242, 390, 130, 'Precarga (0/1)', bool_tag=True)
    add_param(dst, s06, 'V2_P_Vel_M2', 'V2_P_Vel_Aprox_M2', 11, 242, 390, 160, 'Vel. M2 lenta (1-7)')
    add_param(dst, s04, 'V2_P_Tolerancia_Hueco', 'V2_P_Pulsos_Aprox_M2', 12, 242, 390, 190, 'Pulsos M2 en lento')
    # V2.10j (Sergio 06/11): tiempos redundantes fuera de la pantalla (siguen en el DB, sin uso en la lógica)
    for tag in ('V2_P_T_Retardo_Apertura', 'V2_P_T_Retencion_FC1', 'V2_P_T_Anticipo_Cola',
                'V2_P_T_Separacion_Cola', 'V2_P_T_Espera_Botella_2'):
        _, els = grupo(dst, tag)
        for e in els:
            if e is not None:
                e.getparent().remove(e)
    _, els = grupo(dst, 'V2_P_T_Acum_Arranque')
    set_text(els[0], 'Text', 'Arranque cola M1 (ms)')
    write(dst, os.path.join(out, '05_Ajustes_Esclusa.xml'))


# ------------------------------------------------------------------ 00: indicadores
def patch_00(hmi, out):
    t = load(os.path.join(hmi, 'Pantallas', '00_Principal.xml'))
    base = by_name(t, 'Txt_Ajuste')
    for name, tag, top, text in [('Txt_LlenadoOff', 'V2_Sel_Llenado_Off', 132, 'LLENADO OFF'),
                                 ('Txt_Parando', 'V2_ParoPedido', 150, 'PARANDO...')]:
        c = copy.deepcopy(base)
        set_attr(c, 'ObjectName', name)
        set_attr(c, 'Top', top)
        replace_name(c, 'V2_ModoAjuste', tag)
        set_text(c, 'Text', text)
        base.getparent().append(c)
    write(t, os.path.join(out, '00_Principal.xml'))


# ------------------------------------------------------------------ 11: pantalla nueva
def patch_11(hmi, out):
    t = load(os.path.join(hmi, 'Pantallas', '09_Lote.xml'))
    scr = t.getroot().find('.//Hmi.Screen.Screen')
    scr.find('AttributeList/Name').text = '11_Llenado'
    scr.find('AttributeList/Number').text = '12'
    keep = {'Txt_Titulo', 'Btn_LoteOn', 'Btn_LoteOff', 'Led_LoteOn', 'Txt_LoteOn', 'Btn_ResetLote', 'Txt_Nota',
            'Txt_Nota2', 'Txt_Nota3'}
    for e in items(t):
        if e.findtext('AttributeList/ObjectName') not in keep:
            e.getparent().remove(e)
    e = by_name(t, 'Txt_Titulo')
    set_text(e, 'Text', 'LLENADO (AJUSTE DE POSICIÓN)')
    # LLENADO ON = ResetBit(Sel_Llenado_Off); LLENADO OFF = SetBit(Sel_Llenado_Off)
    on = by_name(t, 'Btn_LoteOn')
    set_attr(on, 'ObjectName', 'Btn_LlenadoOn')
    replace_name(on, 'SetBit', 'ResetBit')
    replace_name(on, 'V2_Sel_Lote', 'V2_Sel_Llenado_Off')
    set_text(on, 'TextOff', 'LLENADO ON')
    set_text(on, 'TextOn', 'LLENADO ON')
    off = by_name(t, 'Btn_LoteOff')
    set_attr(off, 'ObjectName', 'Btn_LlenadoOff')
    replace_name(off, 'ResetBit', 'SetBit')
    replace_name(off, 'V2_Sel_Lote', 'V2_Sel_Llenado_Off')
    set_text(off, 'TextOff', 'LLENADO OFF')
    set_text(off, 'TextOn', 'LLENADO OFF')
    led = by_name(t, 'Led_LoteOn')
    set_attr(led, 'ObjectName', 'Led_LlenadoOff')
    replace_name(led, 'V2_Sel_Lote', 'V2_Sel_Llenado_Off')
    txt = by_name(t, 'Txt_LoteOn')
    set_attr(txt, 'ObjectName', 'Txt_LlenadoOff')
    set_text(txt, 'Text', 'LLENADO OFF activo (A09)')
    av = by_name(t, 'Btn_ResetLote')
    set_attr(av, 'ObjectName', 'Btn_AvanzarSinLlenar')
    replace_name(av, 'V2_P_Reset_Lote', 'V2_P_Avance_Sin_Llenar')
    set_text(av, 'TextOff', 'AVANZAR SIN LLENAR')
    set_text(av, 'TextOn', 'AVANZAR SIN LLENAR')
    set_attr(av, 'Top', 108)
    set_attr(av, 'Left', 6)
    set_attr(av, 'Width', 186)
    n1 = by_name(t, 'Txt_Nota')
    set_attr(n1, 'Left', 200)
    set_attr(n1, 'Top', 108)
    set_attr(n1, 'Width', 274)
    set_attr(n1, 'Height', 50)
    set_text(n1, 'Text', 'Con LLENADO OFF y la tanda parada bajo los grifos: la da por terminada sin llenar y avanza.')
    set_text(by_name(t, 'Txt_Nota2'), 'Text',
             'LLENADO OFF: la tanda se para bajo los grifos (M1 y palas paradas) para ver la posición.')
    set_text(by_name(t, 'Txt_Nota3'), 'Text',
             'Se puede cambiar en producción. Tras un corte de tensión vuelve a LLENADO ON.')
    write(t, os.path.join(out, '11_Llenado.xml'))


# ------------------------------------------------------------------ 03: menú
def patch_03(hmi, out):
    t = load(os.path.join(hmi, 'Pantallas', '03_Menu.xml'))
    for e in items(t):
        if e.findtext('AttributeList/Left') == '322' and e.findtext('AttributeList/Top') == '188':
            raise ValueError('el hueco del menú ya está ocupado')
    b = by_name(t, 'Btn_Lote')
    c = copy.deepcopy(b)
    set_attr(c, 'ObjectName', 'Btn_Llenado')
    set_attr(c, 'Left', 322)
    replace_name(c, '09_Lote', '11_Llenado')
    set_text(c, 'TextOff', 'LLENADO ON/OFF')
    set_text(c, 'TextOn', 'LLENADO ON/OFF')
    set_attr(c, 'TabIndex', max_tab(t) + 1)
    b.getparent().append(c)
    write(t, os.path.join(out, '03_Menu.xml'))


# ------------------------------------------------------------------ TL_Alarmas
def patch_tl(hmi, out):
    t = load(os.path.join(hmi, 'ListasTextos', 'TL_Alarmas.xml'))
    ents = list(t.getroot().iter('Hmi.TextGraphicList.TextListEntry'))
    vals = {e.findtext('AttributeList/From'): e for e in ents}
    for v, text in [('9', 'A09 Llenado deshabilitado (LLENADO OFF)'), ('16', 'A16 Entrada interrumpida: hacer VACIADO')]:
        if v in vals:
            raise ValueError('TL_Alarmas ya tiene ' + v)
        c = copy.deepcopy(ents[-1])
        c.find('AttributeList/From').text = v
        c.find('AttributeList/To').text = v
        set_text(c, 'Text', text)
        ents[-1].addnext(c)
        c.tail = ents[-1].tail
    write(t, os.path.join(out, 'TL_Alarmas.xml'))


def main(src, out):
    hmi = os.path.join(src, [d for d in os.listdir(src) if d.startswith('HMI_')][0])
    os.makedirs(out, exist_ok=True)
    s04 = load(os.path.join(hmi, 'Pantallas', '04_Ajustes_Palas.xml'))
    s06 = load(os.path.join(hmi, 'Pantallas', '06_Ajustes_Homing.xml'))
    patch_05(hmi, s04, s06, out)
    print('OK   05_Ajustes_Esclusa')
    patch_00(hmi, out)
    print('OK   00_Principal')
    patch_11(hmi, out)
    print('OK   11_Llenado (nueva)')
    patch_03(hmi, out)
    print('OK   03_Menu')
    patch_tl(hmi, out)
    print('OK   TL_Alarmas')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
