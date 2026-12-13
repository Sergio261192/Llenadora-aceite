"""Genera los bloques de la V2.10i a partir de un export de la V2.10h (Exportar_Llenadora.ps1).

Uso:  python3 aplicar_v2_10i.py <carpeta_export> <carpeta_salida>
  <carpeta_export> = la carpeta <proyecto>_<fecha> creada por Exportar_Llenadora.ps1
Se puede volver a ejecutar sobre el export real: localiza cada red por su título y cada
elemento por su operando; si algo no coincide, se para con error (no adivina).
Referencia: changes/V2.10i_PLAN_IMPLEMENTACION.md y V2.10i_ENTRADA_PALAS.md (rev. 5 + §3.B final).
"""
import copy
import os
import sys
from lxml import etree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from simatic_lad import Block, Net, check, F, I, _local  # noqa: E402

V = 'V2.10i'
P = '"DB_Parametros".P.'
ENT = '"DB_Entrada_Botellas".'
PAL = '"DB_Palas".'
LLE = '"DB_Llenado".'
MAR = '"DB_Marcha_Maquina".'
HOM = '"DB_Homing_Encoder".'


def C(x):
    return ('C', x)


def N(x):
    return ('N', x)


def AND(*a):
    return ('AND', list(a))


def OR(*a):
    return ('OR', list(a))


def CMP(op, a, b, t):
    return ('CMP', op, a, b, t)


def upstream_head(net, uid):
    """Primer elemento del rung (el que cuelga de la barra) subiendo por in/pre/en."""
    cur = uid
    while True:
        for pin in ('in', 'pre', 'en', 'IN'):
            s = net.source_of(cur, pin)
            if s is not None:
                break
        if s is None:
            raise LookupError('sin fuente: ' + cur)
        if s == ('RAIL',):
            return cur, pin
        cur = s[0]


def upstream_operands(net, uid, acc=None):
    acc = set() if acc is None else acc
    for pin in ('in', 'pre', 'en', 'IN') + tuple('in%d' % i for i in range(1, 10)):
        s = net.source_of(uid, pin)
        if s and s != ('RAIL',):
            op = net.operand_of(s[0])
            if op:
                acc.add(op)
            for p2 in ('in1', 'in2'):
                o2 = net.operand_of(s[0], p2)
                if o2:
                    acc.add(o2)
            upstream_operands(net, s[0], acc)
    return acc


SEL = '"DB_Selectores".'


def add_or_branch(net, coil_operand, expr):
    """Añade una rama en paralelo a la parte O que alimenta (directamente o tras un contacto) la bobina."""
    coil = net.find_one('Coil', coil_operand)
    cur = net.source_of(coil, 'in')[0]
    while [p for p in net.parts if p.get('UId') == cur][0].get('Name') != 'O':
        cur = net.source_of(cur, 'in')[0]
    op = [p for p in net.parts if p.get('UId') == cur][0]
    tv = op.find(F + 'TemplateValue')
    k = int(tv.text) + 1
    tv.text = str(k)
    out = net.build(expr, ('RAIL',))
    net.connect(out, cur, 'in%d' % k)


def insert_move_after(net, after_value, out_operand, cond, value):
    """Move value → out_operand con cond, colocado justo detrás del Move after_value → out_operand (orden 'el último manda')."""
    m0 = [u for u in net.find('Move', after_value, pin='in') if net.operand_of(u, 'out1') == out_operand]
    assert len(m0) == 1, (after_value, out_operand)
    m0el = [p for p in net.parts if p.get('UId') == m0[0]][0]
    src = net.source_of(m0[0], 'en')
    head = upstream_head(net, m0[0]) if src != ('RAIL',) else (m0[0], 'en')
    rail = net._wire_from(('RAIL',))
    idx = [i for i, e in enumerate(list(rail)) if e.get('UId') == head[0]][0]
    out = net._build_at(cond, ('RAIL',), idx + 1)
    mv = net.move(out, value, [out_operand])
    for u in (mv, out[0]):
        el = [p for p in net.parts if p.get('UId') == u][0]
        m0el.addnext(el)


# ============================================================ 20.Entrada_Botellas
def patch_20(b):
    for name, com in [
        ('Precarga', 'V2.10i: apertura de Q8.5 de precarga en curso (botella de la tanda siguiente)'),
        ('PrecargaOK', 'V2.10i: botella precargada confirmada en el hueco de entrada (cierre normal de Q8.5)'),
        ('AvPrecarga', 'V2.10i: avance de palas tras consumir la precarga, en curso (Paso = 3)'),
        ('PalasMovido', 'V2.10i: acuse de que palas ha arrancado en el avance de precarga'),
        ('TransferenciaDudosa', 'V2.10i: Q8.5 cerrado por PARO/alarma/reset/sin referencia: MARCHA bloqueada hasta completar VACIADO (A16)'),
    ]:
        b.add_static_bool(name, com)

    # --- red APERTURAS DE Q8.5
    n6 = b.index_of_title('APERTURAS DE Q8.5')
    net = b.net(n6)
    permiso = net.find_one('Coil', '#Permiso')
    lt = [u for u in net.find('Lt', '#nHuecos', pin='in1') if u in upstream_ids(net, permiso)]
    assert len(lt) == 1, 'nHuecos<2 en Permiso'
    net.bypass(lt[0], 'pre', 'out')
    net.insert_before(permiso, 'in', N('#TransferenciaDudosa'))  # auditoría código #1: sin aperturas nuevas
    heads_e2, heads_e1 = set(), set()
    for u in net.find('SCoil'):
        ops = upstream_operands(net, u)
        op = net.operand_of(u)
        if op in ('#Tope', '#Entra2') and '#TON_Intro.Q' in ops:
            heads_e2.add(upstream_head(net, u))
        elif op in ('#Tope', '#Entra1') and PAL + 'PermisoEntrada' in ops:
            heads_e1.add(upstream_head(net, u))
    assert heads_e2 and heads_e1, 'ramas Entra2/Entra1'
    for h in heads_e2:
        net.insert_before(h[0], h[1], AND(CMP('Lt', '#nHuecos', '2', 'Int'), N('#Precarga')))
    for h in heads_e1:
        net.insert_before(h[0], h[1], AND(CMP('Lt', '#nHuecos', '2', 'Int'),
                                           OR(N('#AvPrecarga'), C('#PalasMovido'))))
    net.append_comment('V2.10i: Permiso exige NOT TransferenciaDudosa; nHuecos < 2 pasa de Permiso a las dos ramas; la 2ª apertura no hereda una precarga; '
                       'durante el avance de precarga la 1ª apertura exige palas ya en marcha (PalasMovido).')

    # --- red nueva: PRECARGA (detrás de APERTURAS)
    nn = b.insert_net_after(n6, 'V2.10i PRECARGA: 1ª BOTELLA DE LA TANDA SIGUIENTE',
                            'Con Precarga_On, la 2ª botella ya cerrada (nHuecos >= 2) y el avance final de palas en marcha '
                            '(TransitoP ya borró Entra1), Q8.5 abre en el anticipo para dejar la botella de la tanda '
                            'siguiente en el hueco de entrada. Si palas ya ha llegado no se precarga.')
    nn.rung(AND(C('#Permiso'), C(P + 'Precarga_On'), CMP('Ge', '#nHuecos', '2', 'Int'), N('#Entra1'), N('#Entra2'),
                N('#Tope'), N('#Precarga'), N('#PrecargaOK'), N('#AvPrecarga'), C(PAL + 'M2_Mover'),
                C(PAL + 'PermisoEntrada')),
            [('S', '#Tope'), ('S', '#Entra1'), ('S', '#Precarga')])

    # --- red nueva: TRANSFERENCIA INTERRUMPIDA (antes de CIERRE DE Q8.5)
    n7 = b.index_of_title('CIERRE DE Q8.5')
    nd = b.insert_net_after(n7 - 1, 'V2.10i TRANSFERENCIA INTERRUMPIDA (A16)',
                            'Antes del cierre: si Q8.5 está abierto y se va a cerrar por PARO/alarma (sin producción), sin '
                            'referencia o con RESET, no se sabe si la botella ha pasado: se bloquea MARCHA (10.Marcha_Maquina) '
                            'hasta completar un VACIADO (fin de TON_Vaciado).')
    nd.rung(AND(C('#Tope'), OR(N(MAR + 'Produccion'), N(HOM + 'HomeOK'), C(MAR + 'ResetP'))),
            [('S', '#TransferenciaDudosa')])
    nd.rung(C(MAR + 'TON_Vaciado.Q'), [('R', '#TransferenciaDudosa')])

    # --- red nueva: PRECARGA CONFIRMADA (detrás de CIERRE DE Q8.5)
    n7 = b.index_of_title('CIERRE DE Q8.5')
    nc = b.insert_net_after(n7, 'V2.10i PRECARGA CONFIRMADA O ANULADA',
                            'Cierre normal de la apertura de precarga (misma condición que el contador de lote) → PrecargaOK. '
                            'Cierre no normal → se anula la precarga sin confirmarla (ver A16).')
    nc.rung(AND(C('#TopeBaja'), C('#Precarga'), C(MAR + 'Produccion'), C(HOM + 'HomeOK'), N(MAR + 'ResetP')),
            [('S', '#PrecargaOK')])
    nc.rung(AND(C('#TopeBaja'), C('#Precarga'), OR(N(MAR + 'Produccion'), N(HOM + 'HomeOK'), C(MAR + 'ResetP'))),
            [('R', '#Precarga')])

    # --- red TRÁNSITO: AVANCE DE PALAS
    n9 = b.index_of_title('TRÁNSITO: AVANCE DE PALAS')
    net = b.net(n9)
    moves = [u for u in net.find('Move', '#AvanceHuecos', pin='out1') if '#TransitoP' in upstream_operands(net, u)]
    assert len(moves) == 2, 'moves de TransitoP'
    for u in moves:
        net.insert_before(u, 'en', AND(N('#Precarga'), N('#TransferenciaDudosa')))
    ton = [p.get('UId') for p in net.parts if p.get('Name') == 'TON' and
           p.find(F + 'Instance/' + F + 'Component').get('Name') == 'TON_Vacio']
    assert len(ton) == 1
    net.insert_before(ton[0], 'IN', AND(N('#AvPrecarga'), N('#TransferenciaDudosa')))
    net.append_comment('V2.10i: la apertura de precarga no pide avance; el avance en vacío del lote no actúa durante el avance de precarga; con TransferenciaDudosa no hay avances de entrada.')

    nt = b.insert_net_after(n9, 'V2.10i FIN DE LA APERTURA DE PRECARGA',
                            'Detrás de los Move de AvanceHuecos (que ya han visto Precarga = 1): el tránsito de la precarga termina sin avance.')
    nt.rung(C('#TransitoP'), [('R', '#Precarga')])

    # --- detrás de BOTELLAS CARGADAS A CERO
    n10 = b.index_of_title('BOTELLAS CARGADAS A CERO')
    ncons = b.insert_net_after(n10, 'V2.10i CONSUMO DE LA PRECARGA',
                               'Detrás del nHuecos := 0: con la botella precargada en el hueco de entrada, fin de llenado (o tanda '
                               'descartada) → la precarga cuenta como 1ª botella de la tanda nueva y palas avanza 1 hueco. '
                               'Un solo pulso: PrecargaOK se borra en el mismo rung.')
    ncons.rung(AND(OR(C('#TON_EsperaGrifos.Q'), C(LLE + 'FinPulso')), C('#PrecargaOK'), N('#TransferenciaDudosa')),
               [('MOVE', '1', ['#nHuecos']), ('MOVE', '1', ['#AvanceHuecos']), ('S', '#AvPrecarga'),
                ('R', '#PalasMovido'), ('R', '#PrecargaOK')])
    nac = b.insert_net_after(n10 + 1, 'V2.10i ACUSE DEL AVANCE DE PRECARGA',
                             'PalasMovido: palas ha arrancado en automático. Llegada (EnPosicion) después de arrancar → fin '
                             'del avance. Sin referencia se anula todo (como nHuecos). Un PARO no borra nada.')
    nac.rung(AND(C('#AvPrecarga'), C(PAL + 'M2_Mover'), C('"DB_IO".S.M2_Marcha')), [('S', '#PalasMovido')])
    nac.rung(AND(C('#AvPrecarga'), C('#PalasMovido'), C(PAL + 'EnPosicion')),
             [('R', '#AvPrecarga'), ('R', '#PalasMovido')])
    nac.rung(N(HOM + 'HomeOK'), [('R', '#Precarga'), ('R', '#PrecargaOK'), ('R', '#AvPrecarga'), ('R', '#PalasMovido')])

    # --- detrás de ESTADO Y DIAGNÓSTICO
    n11 = b.index_of_title('ESTADO Y DIAGNÓSTICO PARA EL HMI')
    np_ = b.insert_net_after(n11, 'V2.10i PASO 3 DURANTE EL AVANCE DE PRECARGA',
                             'Detrás de los Move de Paso: durante el avance de precarga Paso = 3, así Palas.Cargadas cae y no '
                             'se puede volver a llenar la misma tanda.')
    np_.rung(C('#AvPrecarga'), [('MOVE', '3', ['#Paso'])])


def upstream_ids(net, uid, acc=None):
    acc = set() if acc is None else acc
    for pin in ('in', 'pre', 'en', 'IN') + tuple('in%d' % i for i in range(1, 10)):
        s = net.source_of(uid, pin)
        if s and s != ('RAIL',):
            acc.add(s[0])
            upstream_ids(net, s[0], acc)
    return acc


# ============================================================ 25.Palas
def patch_25(b):
    n3 = b.index_of_title('LISTO PARA LLENAR Y MARCHA DE M2')
    nv = b.insert_net_after(n3, 'V2.10i APROXIMACIÓN LENTA DE M2',
                            'Detrás del Move de Vel_M2: en los últimos Pulsos_Aprox_M2 antes del objetivo, M2 va a Vel_Aprox_M2. '
                            'Pulsos_Aprox_M2 = 0 → una sola velocidad (modo antiguo). La validez la garantiza A10 (01.Alarmas).')
    nv.rung(AND(CMP('Gt', P + 'Pulsos_Aprox_M2', '0:DInt', 'DInt'), CMP('Le', '#Resto', P + 'Pulsos_Aprox_M2', 'DInt')),
            [('MOVE', P + 'Vel_Aprox_M2', ['#M2_Vel'])])


# ============================================================ 30.Llenado
def patch_30(b):
    b.add_static_bool('Llenadas', 'V2.10i: las botellas bajo los grifos ya se han llenado; no se puede volver a llenar hasta que palas indexe en automático')
    b.add_static_bool('LiberarM1', 'V2.10i: M1 libre al cerrar los grifos con la dosis terminada (50.Salidas); M2 sigue bloqueada hasta FinPulso')
    b.add_temp('PuedeLlenar', 'Bool', 'V2.10i: condición de producción para empezar a llenar (y para BloquearTransportes)')
    b.add_temp('SaltoP', 'Bool', 'V2.10i: pulso AVANZAR SIN LLENAR (llenado deshabilitado): la tanda bajo los grifos se da por terminada sin dosis')
    b.add_static_bool('MemSalto', 'V2.10i: memoria de flanco del botón AVANZAR SIN LLENAR')
    # Requisito de Sergio en campo (31/10): seguridad de salida FC4 solo durante el avance de palas, con comprobación
    b.add_static_bool('VerifFC4', 'V2.10i: FC4 ocupada más de T_Acumulacion_Max durante el avance: palas retenido y M1 en marcha para comprobar si la salida se despeja')
    b.add_static_bool('MemAvanceFC4', 'V2.10i: memoria de flanco del inicio de avance de palas (M2_Mover) para la comprobación de FC4')
    b.add_static_like('TON_VerifFC4', 'TON_Acum', 'V2.10i: tiempo de comprobación con M1 en marcha (T_Acumulacion_Max)')
    b.set_member_comment('TON_Acum', 'V2.10i: FC4 ocupada de forma continua DURANTE EL AVANCE DE PALAS (no durante el llenado)')

    n1 = b.index_of_title('PASO AL EMPEZAR EL CICLO Y TIEMPOS')
    net = b.net(n1)
    ton = [p for p in net.parts if p.get('Name') == 'TON' and
           p.find(F + 'Instance/' + F + 'Component').get('Name') == 'TON_Acum']
    assert len(ton) == 1
    # TON_Acum: FC4 ocupada durante el avance de palas (antes: con M1 en marcha)
    cm1 = [u for u in net.find('Contact', '"DB_IO".S.M1_Marcha') if ton[0].get('UId') in
           [d[0] for d in net.dests_of(u, 'out')]]
    assert len(cm1) == 1, cm1
    net.replace_part(cm1[0], AND(C(PAL + 'M2_Mover'), C(MAR + 'Produccion'), N('#VerifFC4'), N('#PausaAcum')))
    # PausaAcum ya no la pone TON_Acum (la pone la comprobación, red nueva)
    pa = [u for u in net.find('SCoil', '#PausaAcum')]
    assert len(pa) == 1
    net.delete_rung(pa[0])
    net.rung(AND(C(PAL + 'M2_Mover'), C('"DB_IO".S.M2_Marcha')), [('R', '#Llenadas')])
    net.append_comment('V2.10i: seguridad de salida FC4 solo durante el AVANCE DE PALAS: TON_Acum = FC4 ocupada con palas '
                       'moviéndose (no durante el llenado). La pausa A12 la decide la comprobación con M1 (red V2.10i '
                       'COMPROBACIÓN DE SALIDA FC4). Llenadas se borra cuando palas indexa en automático (M2_Mover con M2 en marcha).')
    nv1 = b.insert_net_after(n1, 'V2.10i COMPROBACIÓN DE SALIDA FC4 (1): CONFIRMAR ACUMULACIÓN',
                             'Durante la comprobación (VerifFC4) palas queda retenido y M1 en marcha (LiberarM1). Si después de '
                             'T_Acumulacion_Max seguidos con la orden de M1 activa (S.M1_Marcha: si una seguridad la quita, el tiempo vuelve a empezar) FC4 sigue ocupada, la salida está acumulada: PausaAcum (A12), '
                             'M1 y palas parados (BloquearTransportes) hasta que FC4 se libere; entonces el avance sigue solo.')
    nv1.rung(AND(C('#VerifFC4'), C('"DB_IO".S.M1_Marcha')), [('TON', '#TON_VerifFC4', P + 'T_Acumulacion_Max', C('#FC4_Ocupada'), [('S', '#PausaAcum')])])
    nv2 = b.insert_net_after(n1 + 1, 'V2.10i COMPROBACIÓN DE SALIDA FC4 (2): EMPEZAR / TERMINAR',
                             'Empieza la comprobación: (a) al INICIO de cada avance de palas (flanco de M2_Mover) si FC4 está '
                             'ocupada: palas no arranca y M1 corre para despejar la salida; (b) si FC4 sigue ocupada '
                             'T_Acumulacion_Max con el avance en curso. Termina si FC4 se '
                             'libera (era casualidad: el avance sigue), si se confirma la acumulación o al salir de PRODUCCIÓN '
                             '(PARO, alarma, emergencia). Orden de redes: S PausaAcum (red anterior) antes de R VerifFC4, para '
                             'no mantener las dos órdenes cuando vence la comprobación. FalloIndexado (25, TON_Indexado con M2 en '
                             'marcha) supervisa cada tramo continuo de marcha de M2: la retención lo reinicia, no lo congela.')
    nv2.rung(C('#TON_Acum.Q'), [('S', '#VerifFC4')])
    # Sergio 06/11: comprobar ANTES de cada avance (un avance dura menos de T_Acumulacion_Max)
    nv2.rung(AND(('P', C(PAL + 'M2_Mover'), '#MemAvanceFC4'), C('#FC4_Ocupada'), C(MAR + 'Produccion'),
                 N('#PausaAcum')), [('S', '#VerifFC4')])
    nv2.rung(OR(N('#FC4_Ocupada'), C('#PausaAcum'), N(MAR + 'Produccion')), [('R', '#VerifFC4')])

    np_ = b.insert_net_after(n1, 'V2.10i PUEDE LLENAR',
                             'Producción: botellas asentadas (ListoLlenar), sin pausa por acumulación, sin haberlas llenado ya, '
                             'y con la evacuación hecha o con botella en la entrada (FC1). Sin FC1 se sigue esperando '
                             'T_Acumulacion_Max de M1 para evacuar.')
    np_.rung(AND(C(PAL + 'ListoLlenar'), C(MAR + 'Produccion'), N('#PausaAcum'), N('#Llenadas'),
                 N(SEL + 'Sel_Llenado_Off'), OR(C('#EvacuarHecho'), C(ENT + 'FC1'))), [('=', '#PuedeLlenar')])
    ns = b.insert_net_after(n1 + 1, 'V2.10i LLENADO DESHABILITADO: AVANZAR SIN LLENAR',
                            'Con LLENADO OFF (Sel_Llenado_Off) la máquina posiciona la tanda bajo los grifos y se queda ahí '
                            '(PuedeLlenar = 0) con M1 y M2 paradas como en un llenado (BloquearTransportes, red ESTADO), para '
                            'medir la posición de llenado. El botón AVANZAR SIN LLENAR da la tanda por '
                            'terminada sin dosis (SaltoP → FinPulso en la red ESTADO): palas avanza a la tanda siguiente. '
                            'No cuenta producidas. Con LLENADO ON todo sigue como siempre.')
    ns.rung(AND(('P', C(SEL + 'P_Avance_Sin_Llenar'), '#MemSalto'), C(SEL + 'Sel_Llenado_Off'), C(MAR + 'Produccion'),
                C(PAL + 'ListoLlenar'), CMP('Eq', '#PasoIni', '0', 'Int'), N('#Llenadas')), [('=', '#SaltoP')])

    n2 = b.index_of_title('0 → 10 Y SELECCIÓN DE GRIFOS')
    net = b.net(n2)
    cl = net.find_one('Contact', PAL + 'ListoLlenar')
    net.replace_part(cl, C('#PuedeLlenar'))
    for op, neg in [(MAR + 'Produccion', False), ('#PausaAcum', True), ('#EvacuarHecho', False)]:
        u = net.find_one('Contact', op, negated=neg)
        net.bypass(u, 'in', 'out')
    net.append_comment('V2.10i: la rama de producción usa PuedeLlenar.')

    n9 = b.index_of_title('ESTADO PARA OTROS BLOQUES')
    net = b.net(n9)
    bt = net.find_one('Coil', '#BloquearTransportes')
    net.delete_rung(bt)
    net.rung(OR(CMP('Ne', '#Paso', '0', 'Int'), AND(C('#PuedeLlenar'), CMP('Ne', '#PasoIni', '30', 'Int')),
                AND(C(PAL + 'ListoLlenar'), C(MAR + 'Produccion'), C(SEL + 'Sel_Llenado_Off'), N('#Llenadas'),
                    N('#SaltoP')),
                C('#VerifFC4'), C('#PausaAcum')),
             [('=', '#BloquearTransportes')])
    fp = net.find_one('Coil', '#FinPulso')
    net.delete_rung(fp)
    net.rung(OR(CMP('Eq', '#PasoIni', '30', 'Int'), C('#SaltoP')), [('=', '#FinPulso')])
    net.rung(OR(CMP('Eq', '#PasoIni', '30', 'Int'), C('#SaltoP')), [('S', '#Llenadas')])
    net.rung(None, [('R', SEL + 'P_Avance_Sin_Llenar')])
    net.rung(OR(AND(CMP('Eq', '#Paso', '20', 'Int'), C('#DosifFin'), N('#DosifAlarma'), N('#EV1'), N('#EV2'), N('#Corte')),
                CMP('Eq', '#Paso', '30', 'Int'), CMP('Eq', '#PasoIni', '30', 'Int'), C('#VerifFC4')), [('=', '#LiberarM1')])
    net.append_comment('V2.10i: BloquearTransportes = Paso <> 0 OR PuedeLlenar AND PasoIni <> 30 (en el scan de FinPulso no se '
                       'bloquea: equivale a NOT Llenadas evaluado tras su S, sin depender del orden de los rungs). '
                       'Seguridad de salida FC4: durante la comprobación (VerifFC4) palas retenido y M1 en marcha (LiberarM1); con '
                       'acumulación confirmada (PausaAcum) M1 y palas parados. '
                       'Con LLENADO OFF y la tanda asentada (ListoLlenar) M1 y M2 quedan bloqueadas como durante un llenado, '
                       'hasta AVANZAR SIN LLENAR (SaltoP; después Llenadas). FinPulso también con SaltoP (avanzar sin llenar). S Llenadas con el fin (PasoIni = 30 o SaltoP, el mismo '
                       'scan que FinPulso). El botón AVANZAR SIN LLENAR se borra tras leerlo. LiberarM1 tras la llamada a '
                       'Dosificado_FB: desde el scan en que se cierran los dos grifos con la dosis terminada, también en el '
                       'scan de FinPulso (PasoIni = 30), hasta que Evacuando toma el relevo.')


# ============================================================ 50.Salidas
def patch_50(b):
    n4 = b.index_of_title('TOPES Y CINTA DE ENTRADA M1')
    net = b.net(n4)
    # Las tres ramas existentes de M1 no cambian. Rama propia de fin de dosis (auditoría código #2), aunque
    # EsperaBotellas esté memorizado; hace innecesario tocar el contacto NOT BloquearTransportes (auditoría LOW).
    cs = net.find('Contact', LLE + 'BloquearTransportes', negated=True)
    assert len(cs) == 1, len(cs)
    coil = net.find_one('Coil', '"DB_IO".S.M1_Marcha')
    perm = net.source_of(coil, 'in')[0]
    o = net.source_of(perm, 'in')[0]
    op = [p for p in net.parts if p.get('UId') == o][0]
    assert op.get('Name') == 'O'
    tv = op.find(F + 'TemplateValue')
    k = int(tv.text) + 1
    tv.text = str(k)
    out = net.build(AND(C(MAR + 'M1_Marcha'), C(LLE + 'LiberarM1')), ('RAIL',))
    net.connect(out, o, 'in%d' % k)
    net.append_comment('V2.10i: rama propia de M1 con LiberarM1 (fin de dosis con los grifos cerrados), que no depende de '
                       'BloquearTransportes ni de EsperaBotellas; sigue bajo #Permitido. M2 sin cambios.')


# ============================================================ 10.Marcha_Maquina
def patch_10(b):
    n3 = b.index_of_title('DESDE PARADA (0)')
    net = b.net(n3)
    targets = []
    for val in ('10', '20'):
        us = net.find('Move', val, pin='in')
        us = [u for u in us if '#MarchaPulso' in upstream_operands(net, u)]
        assert len(us) == 1, val
        targets.append((us[0], 'en'))
    for u in net.find('SCoil', '#VolverAParada'):
        if '#MarchaPulso' in upstream_operands(net, u):
            targets.append((u, 'in'))
    assert len(targets) == 3, targets
    for u, pin in targets:
        net.insert_before(u, pin, N(ENT + 'TransferenciaDudosa'))
    # auditoría delta #2: con PedirHome (formato recién cargado) MARCHA trata la referencia como no disponible → homing
    hpos = net.find('Contact', HOM + 'HomeOK', negated=False)
    hneg = net.find('Contact', HOM + 'HomeOK', negated=True)
    assert len(hpos) == 1 and len(hneg) == 2, (hpos, hneg)
    net.replace_part(hpos[0], AND(C(HOM + 'HomeOK'), N('"DB_Ajuste_Formatos".PedirHome')))
    for u in hneg:
        net.replace_part(u, OR(N(HOM + 'HomeOK'), C('"DB_Ajuste_Formatos".PedirHome')))
    net.append_comment('V2.10i: con TransferenciaDudosa (A16) MARCHA no arranca; solo VACIADO. Con un formato recién cargado '
                       '(DB_Ajuste_Formatos.PedirHome) MARCHA va siempre a HOMING aunque HomeOK no se haya borrado todavía.')

    # home al cargar formato: BorrarHome con la petición de 40.Ajuste_Formatos
    n8 = b.index_of_title('SEÑALES DE ESTADO PARA EL RESTO DE BLOQUES')
    net8 = b.net(n8)
    add_or_branch(net8, '#BorrarHome', C('"DB_Ajuste_Formatos".PedirHome'))
    net8.append_comment('V2.10i: también al cargar un formato (DB_Ajuste_Formatos.PedirHome).')

    # auditoría código #1: en PRODUCCIÓN, TransferenciaDudosa actúa como PARO (30 → 0 sin llenado, 30 → 40 con llenado)
    n5 = b.index_of_title('DESDE PRODUCCIÓN (30)')
    net = b.net(n5)
    tgt = []
    for val in ('0', '40'):
        for mv in net.find('Move', val, pin='in'):
            ups = upstream_ids(net, mv)
            for c in net.find('Contact', '#ParoP', negated=False):
                if c in ups and '#ParoP' in upstream_operands(net, mv) and c not in tgt:
                    tgt.append(c)
    assert len(tgt) == 2, tgt
    for c in tgt:
        net.replace_part(c, C(ENT + 'TransferenciaDudosa'))
    net.append_comment('V2.10i: PARO en producción ya no para al momento: es una PARADA CONTROLADA (red V2.10i PARADA '
                       'CONTROLADA). Estas dos transiciones quedan para una entrada interrumpida (TransferenciaDudosa, por '
                       'RESET con Q8.5 abierto): sin llenado a PARADA, con llenado termina la dosis (40) y para; después '
                       'solo VACIADO. ALARMA/EMERGENCIA (red 7) siguen siendo parada inmediata con rearme.')

    # Seguridad FC4 (Sergio 31/10): la acumulación es una pausa con palas retenido que se reanuda sola; la parada por
    # acumulación (ParoAcum) ya no se arma durante un avance retenido
    net6 = b.net(b.index_of_title('DESDE PRODUCCIÓN (30)'))
    pac = net6.find_one('SCoil', '#ParoAcum')
    net6.insert_before(pac, 'in', N(PAL + 'M2_Mover'))

    # Requisito de Sergio (31/10): PARO = parada controlada en el fin del llenado (o en una espera sin proceso)
    b.add_static_bool('ParoPedido', 'V2.10i: PARO pulsado en PRODUCCIÓN; la máquina sigue el ciclo y para en el fin del llenado (o en una espera sin proceso). MARCHA para reanudar')
    b.add_temp('PuntoParada', 'Bool', 'V2.10i: punto de parada controlada: fin de llenado, espera sin proceso (sin botellas o LLENADO OFF bajo los grifos) con palas quieto, o avance retenido por A12; siempre con Q8.5 cerrado')
    npc = b.insert_net_after(n5 - 1, 'V2.10i PARADA CONTROLADA (PARO)',
                             'PARO en PRODUCCIÓN se memoriza y la máquina NO se para al momento: sigue el ciclo (incluida una '
                             'entrada con Q8.5 abierto) y para en un punto de parada, siempre con Q8.5 cerrado: (1) fin del llenado '
                             '(FinPulso), o (2) una espera sin proceso: llenado en reposo, palas quieto, entrada en reposo (Paso = 0: sin '
                             'Entra1/Entra2 ni avance de precarga pendientes) y sin botellas en la entrada '
                             '(EsperaBotellas) o parada bajo los grifos con LLENADO OFF, o (3) avance de palas retenido por salida '
                             'acumulada confirmada (PausaAcum, A12), sin botella entrando ni en tránsito (NOT Entra1 AND NOT Entra2; un avance de '
                             'precarga pendiente se conserva con su objetivo y AvPrecarga para MARCHA) ni transferencia dudosa. MARCHA para reanudar. ALARMA y EMERGENCIA '
                             'siguen siendo parada inmediata con rearme (red 7).')
    npc.rung(AND(CMP('Eq', '#PasoIni', '30', 'Int'), C('#ParoP')), [('S', '#ParoPedido')])
    npc.rung(CMP('Ne', '#PasoIni', '30', 'Int'), [('R', '#ParoPedido')])
    npc.rung(AND(N(ENT + 'Tope'),
                 OR(C(LLE + 'FinPulso'),
                    AND(C(LLE + 'Reposo'), N(PAL + 'M2_Mover'), CMP('Eq', ENT + 'Paso', '0', 'Int'),
                        OR(C(ENT + 'EsperaBotellas'),
                           AND(C(PAL + 'ListoLlenar'), C(SEL + 'Sel_Llenado_Off'), N(LLE + 'Llenadas')))),
                    AND(C(LLE + 'Reposo'), C(LLE + 'PausaAcum'), N(ENT + 'TransferenciaDudosa'),
                        N(ENT + 'Entra1'), N(ENT + 'Entra2')))),
             [('=', '#PuntoParada')])
    n5 = b.index_of_title('DESDE PRODUCCIÓN (30)')
    nps = b.insert_net_after(n5, 'V2.10i PARADA CONTROLADA: PARAR EN EL PUNTO',
                             'Detrás de las transiciones de PRODUCCIÓN y antes de VACIADO/ALARMA (que mandan después): con PARO '
                             'pedido y en un punto de parada → PARADA (0). Con PARO pedido se anula el rearme automático de la '
                             'acumulación (RearmeAcum): para reanudar hace falta MARCHA.')
    nps.rung(AND(CMP('Eq', '#PasoIni', '30', 'Int'), C('#ParoPedido'), C('#PuntoParada')),
             [('MOVE', '0', ['#Estado'])])
    nps.rung(C('#ParoPedido'), [('R', '#RearmeAcum')])
    # auditoría PARO #1: con PARO pedido no se memoriza el rearme automático de la acumulación
    net6 = b.net(b.index_of_title('DESDE PRODUCCIÓN (30)'))
    ra = net6.find_one('SCoil', '#RearmeAcum')
    net6.insert_before(ra, 'in', N('#ParoPedido'))
    net6.append_comment('V2.10i: con PARO pedido (ParoPedido) no se memoriza RearmeAcum: tras una parada por acumulación hace '
                        'falta MARCHA. ParoAcum solo se arma con palas sin avance pendiente (NOT M2_Mover): una acumulación '
                        'en el avance es una pausa con palas retenido que sigue sola al liberarse FC4 (30.Llenado).')


# ============================================================ 40.Ajuste_Formatos
def patch_40(b):
    b.add_static_bool('PedirHome', 'V2.10i: formato cargado: se borra la referencia (10.Marcha_Maquina BorrarHome) y el próximo MARCHA hace homing')
    n5 = b.index_of_title('CARGAR, GUARDAR, CREAR Y BORRAR FORMATOS')
    nh = b.insert_net_after(n5, 'V2.10i HOME AL CARGAR UN FORMATO',
                            'CARGAR (solo en PARADA) pide borrar la referencia de palas: 10.Marcha_Maquina la borra en el ciclo '
                            'siguiente y MARCHA hace primero el homing con el formato nuevo. La petición se quita al perderse la '
                            'referencia.')
    nh.rung(C('#CargarP'), [('S', '#PedirHome')])
    nh.rung(N(HOM + 'HomeOK'), [('R', '#PedirHome')])


# ============================================================ 01.Alarmas
def patch_01(b):
    b.add_temp('LimiteEntrada', 'DInt', 'V2.10i: Tolerancia_Hueco + Pulsos_Anticipo_Entrada')
    n1 = b.index_of_title('VALIDACIÓN DE PARÁMETROS')
    na = b.insert_net_after(n1, 'V2.10i LÍMITE DE ENTRADA', 'Tolerancia_Hueco + Pulsos_Anticipo_Entrada, para A10.')
    na.rung(None, [('ADD', P + 'Tolerancia_Hueco', P + 'Pulsos_Anticipo_Entrada', '#LimiteEntrada')])
    nb = b.insert_net_after(n1 + 1, 'V2.10i VALIDACIÓN DE LAS DOS VELOCIDADES DE PALAS (A10)',
                            'Pulsos_Aprox_M2 = 0: una velocidad (no se exige Vel_Aprox_M2). Distinto de 0: '
                            'Tolerancia_Hueco < Pulsos_Aprox_M2 < Pulsos_Por_Hueco y 1 <= Vel_Aprox_M2 < Vel_M2. Siempre: '
                            'Tolerancia + Anticipo < Pulsos_Por_Hueco y Pulsos_Aprox_M2 >= 0.')
    A = P + 'Pulsos_Aprox_M2'
    nb.rung(OR(C('#ParamMal'),
               CMP('Lt', A, '0:DInt', 'DInt'),
               AND(CMP('Ne', A, '0:DInt', 'DInt'),
                   OR(CMP('Le', A, P + 'Tolerancia_Hueco', 'DInt'),
                      CMP('Ge', A, P + 'Pulsos_Por_Hueco', 'DInt'),
                      CMP('Lt', P + 'Vel_Aprox_M2', '1', 'Int'),
                      CMP('Ge', P + 'Vel_Aprox_M2', P + 'Vel_M2', 'Int'))),
               CMP('Ge', '#LimiteEntrada', P + 'Pulsos_Por_Hueco', 'DInt')),
            [('=', '#ParamMal')])

    net = b.net(b.index_of_title('AVISOS: INFORMAN'))
    net.rung(C(ENT + 'TransferenciaDudosa'), [('=', '"Al_1_15"')])
    net.rung(C(SEL + 'Sel_Llenado_Off'), [('=', '"Al_1_8"')])
    net.append_comment('/ Al_1_8 = A09 Llenado deshabilitado: la máquina se para con las botellas bajo los grifos (V2.10i) '
                       '/ Al_1_15 = A16 Entrada interrumpida: hacer VACIADO (V2.10i)')

    net = b.net(b.index_of_title('RESUMEN DE ALARMAS'))
    coil = net.find_one('Coil', '"M_Avisos"')
    o = net.source_of(coil, 'in')[0]
    op = [p for p in net.parts if p.get('UId') == o][0]
    tv = op.find(F + 'TemplateValue')
    k = int(tv.text) + 1
    tv.text = str(k)
    out = net.build(C('"Al_1_15"'), ('RAIL',))
    net.connect(out, o, 'in%d' % k)
    add_or_branch(net, '"M_Avisos"', C('"Al_1_8"'))

    net = b.net(b.index_of_title('PRIMERA ALARMA'))
    m0 = [u for u in net.find('Move', '0', pin='in') if net.operand_of(u, 'out1') == '#Primera']
    assert len(m0) == 1
    rail = net._wire_from(('RAIL',))
    idx = [i for i, e in enumerate(list(rail)) if e.get('UId') == m0[0]][0]
    out = net._build_at(C('"Al_1_15"'), ('RAIL',), idx + 1)
    mv = net.move(out, '16', ['#Primera'])
    # mismo orden en la lista de partes: contacto y Move justo detrás del Move 0
    m0el = [p for p in net.parts if p.get('UId') == m0[0]][0]
    for u in (mv, out[0]):
        el = [p for p in net.parts if p.get('UId') == u][0]
        m0el.addnext(el)
    insert_move_after(net, '11', '#Primera', C('"Al_1_8"'), '9')
    net.append_comment('V2.10i: Al_1_15 (A16) es el aviso de mayor número; Al_1_8 (A09) va entre A11 y A06.')


# ============================================================ UDT y DB de parámetros
NEW_PARAMS = [
    ('Precarga_On', 'Bool', 'false', 'ENTRADA - V2.10i: precarga de la 1ª botella de la tanda siguiente (0 = como V2.10h)'),
    ('Vel_Aprox_M2', 'Int', '1', 'PALAS - V2.10i: velocidad lenta de aproximación (código 1..7, menor que Vel_M2)'),
    ('Pulsos_Aprox_M2', 'DInt', '0', 'PALAS - V2.10i: pulsos antes del objetivo en lento (0 = una sola velocidad)'),
]


def patch_udt(path_in, path_out):
    tree = etree.parse(path_in)
    root = tree.getroot()
    sec = next(s for s in root.iter(I + 'Section') if s.get('Name') == 'None')
    last = sec.findall(I + 'Member')[-1]
    names = [m.get('Name') for m in sec.findall(I + 'Member')]
    for name, dt, sv, com in NEW_PARAMS:
        assert name not in names
        m = copy.deepcopy(last)
        m.set('Name', name)
        m.set('Datatype', dt)
        m.find(I + 'Comment/' + I + 'MultiLanguageText').text = com
        m.find(I + 'StartValue').text = sv
        last.addnext(m)
        m.tail = last.tail
        last = m
    # T_Inercia_M1 se conserva tal como está en campo (Sergio lo ajustó en máquina; 06/11)
    tree.write(path_out, xml_declaration=True, encoding='utf-8')


NEW_SEL = [
    ('Sel_Llenado_Off', 'V2.10i LLENADO OFF: en producción la tanda se para bajo los grifos sin dosificar (ajuste de posición); A09. Se pierde con un corte de tensión (vuelve a LLENADO ON)'),
    ('P_Avance_Sin_Llenar', 'V2.10i Botón AVANZAR SIN LLENAR (con LLENADO OFF): da por terminada la tanda bajo los grifos y avanza a la siguiente; el PLC lo borra'),
]


def patch_db_sel(path_in, path_out):
    tree = etree.parse(path_in)
    root = tree.getroot()
    sec = next(s for s in root.iter(I + 'Section') if s.get('Name') == 'Static')
    tpl = next(m for m in sec.findall(I + 'Member') if m.get('Name') == 'P_Reset_Lote')
    last = sec.findall(I + 'Member')[-1]
    for name, com in NEW_SEL:
        m = copy.deepcopy(tpl)
        m.set('Name', name)
        m.find(I + 'Comment/' + I + 'MultiLanguageText').text = com
        for sv in m.findall(I + 'StartValue'):
            m.remove(sv)
        last.addnext(m)
        m.tail = last.tail
        last = m
    tree.write(path_out, xml_declaration=True, encoding='utf-8')


def patch_db_param(path_in, path_out, set_inercia):
    """DB global basado en UDT_Parametros: añade los 3 miembros al final (con su valor inicial).
    Conserva los StartValue de la instantánea si el export los trae. T_Acumulacion_Max := 3 s si set_inercia (T_Inercia_M1 se conserva de campo)."""
    tree = etree.parse(path_in)
    root = tree.getroot()
    sec = next(s for s in root.iter(I + 'Section') if s.get('Name') == 'None')
    members = sec.findall(I + 'Member')
    for name, dt, sv, com in NEW_PARAMS:
        m = etree.SubElement(sec, I + 'Member', Name=name, Datatype=dt)
        if any(x.find(I + 'StartValue') is not None for x in members):
            etree.SubElement(m, I + 'StartValue').text = sv
        m.tail = members[-1].tail
    if set_inercia:
        for m in members:
            if m.get('Name') == 'T_Acumulacion_Max':  # requisito FC4 (3 s); T_Inercia_M1 se conserva de campo
                s = m.find(I + 'StartValue')
                if s is None:
                    s = etree.SubElement(m, I + 'StartValue')
                s.text = 'T#3S'
    tree.write(path_out, xml_declaration=True, encoding='utf-8')


# ============================================================ HMI: variables
HMI_TAGS = [  # (nueva, plantilla, variable PLC, comentario)
    ('V2_P_Precarga_On', 'V2_Sel_Lote', 'DB_Parametros.P.Precarga_On', 'V2.10i Precarga de la 1ª botella de la tanda siguiente (0 = como V2.10h)'),
    ('V2_P_Vel_Aprox_M2', 'V2_P_Vel_M2', 'DB_Parametros.P.Vel_Aprox_M2', 'V2.10i Palas: velocidad lenta de aproximación (1..7, menor que Vel_M2)'),
    ('V2_P_Pulsos_Aprox_M2', 'V2_P_Tolerancia_Hueco', 'DB_Parametros.P.Pulsos_Aprox_M2', 'V2.10i Palas: pulsos finales en lento (0 = una velocidad)'),
    ('V2_Sel_Llenado_Off', 'V2_Sel_Lote', 'DB_Selectores.Sel_Llenado_Off', 'V2.10i Selector LLENADO OFF (parar bajo los grifos sin dosificar)'),
    ('V2_P_Avance_Sin_Llenar', 'V2_P_Sel_Formato_1', 'DB_Selectores.P_Avance_Sin_Llenar', 'V2.10i Botón AVANZAR SIN LLENAR (con LLENADO OFF)'),
    ('V2_ParoPedido', 'V2_ModoAjuste', 'DB_Marcha_Maquina.ParoPedido', 'V2.10i PARO pedido: la máquina para en el fin del llenado (indicador PARANDO...)'),
]


def patch_hmi_tags(path_in, path_out):
    tree = etree.parse(path_in)
    root = tree.getroot()
    tags = {t.find('AttributeList/Name').text: t for t in root.iter('Hmi.Tag.Tag')}
    for new, tpl, plc, com in HMI_TAGS:
        assert new not in tags, new
        src = tags[tpl]
        el = copy.deepcopy(src)
        el.find('AttributeList/Name').text = new
        el.find('LinkList/ControllerTag/Name').text = plc
        for mt in el.iter('MultilingualText'):
            if mt.get('CompositionName') == 'Comment':
                mt.find('.//Text').text = com
        src.addnext(el)
        el.tail = src.tail
    k = 0
    for e in root.iter():
        if isinstance(e.tag, str) and e.get('ID') is not None:
            e.set('ID', format(k, 'X'))
            k += 1
    tree.write(path_out, xml_declaration=True, encoding='utf-8')


# ============================================================ V2.10j (Sergio 06/11, en campo)
def _ton(net, inst):
    r = [p.get('UId') for p in net.parts if p.get('Name') == 'TON' and
         p.find(F + 'Instance/' + F + 'Component').get('Name') == inst]
    assert len(r) == 1, inst
    return r[0]


def set_pin(net, part_uid, pin, operand):
    """Cambia la variable/constante conectada a un pin de entrada de una caja."""
    for w in net.flg.find(F + 'Wires'):
        cons = list(w)
        nc = [c for c in cons if c.tag == F + 'NameCon' and c.get('UId') == part_uid and c.get('Name') == pin]
        ic = [c for c in cons if c.tag == F + 'IdentCon']
        if nc and ic:
            old = ic[0].get('UId')
            ic[0].set('UId', net.access(operand))
            if not any(c.get('UId') == old for c in net.flg.iter(F + 'IdentCon')):
                for a in net.parts:
                    if a.get('UId') == old:
                        net.parts.remove(a)
            return
    raise LookupError((part_uid, pin))


def patch_20j(b):
    # Tiempos: T_Retardo_Apertura -> T_Acum_Arranque (mismo fin: llenar la cola tras arrancar M1)
    n2 = b.index_of_title('SIN BOTELLAS: CINTA PARADA')
    net = b.net(n2)
    set_pin(net, _ton(net, 'TON_Retardo'), 'PT', P + 'T_Acum_Arranque')
    net.append_comment('V2.10j: el retardo tras SIN BOTELLAS usa T_Acum_Arranque (T_Retardo_Apertura queda sin uso).')
    # Q8.4: tiempos fijos y solo retiene con botella en FC1 (o con Q8.5 abierto)
    n4 = b.index_of_title('Q8.4: RETENCIÓN DE LA COLA')
    net = b.net(n4)
    set_pin(net, _ton(net, 'TON_RetFC1'), 'PT', 'T#100MS')
    set_pin(net, _ton(net, 'TON_Anticipo'), 'PT', 'T#150MS')
    net.delete_rung(net.find_one('Coil', '#Retener'))
    net.rung(AND(C(MAR + 'Produccion'), CMP('Ne', P + 'Modo_Tope_Cola', '0', 'Int'),
                 OR(C('#RetenerMem'), C('#Tope'))), [('=', '#Retener')])
    net.rung(AND(N('#FC1'), N('#Tope')), [('R', '#RetenerMem'), ('R', '#FC1Visto')])
    net.append_comment('V2.10j (Sergio): Q8.4 solo retiene con botella en FC1 o con Q8.5 abierto (que no pasen dos). '
                       'Con FC1 libre y Q8.5 cerrado se suelta enseguida: se quita la retención durante T_Separacion_Cola '
                       '(sin uso) y un FC1Visto/RetenerMem que quedaba memorizado sin botella (Q8.4 cerrado con la esclusa '
                       'vacía y Q8.5 sin poder abrir). T_Retencion_FC1 y T_Anticipo_Cola pasan a fijos (100 / 150 ms).')
    # A06: salida de la botella con la señal directa de FC1 (el filtro de 200 ms no llegaba a cumplirse)
    n11 = b.index_of_title('AVISO A06: LA BOTELLA NO SALE')
    net = b.net(n11)
    c = net.find_one('Contact', '#FC1', negated=True)
    net.replace_part(c, N('"DB_IO".E.FC1_Esclusa'))
    net.append_comment('V2.10j: la salida se detecta con la señal directa de FC1 durante la apertura (con la filtrada, '
                       'si la botella libraba FC1 a menos de T_Filtro_FC1 del cierre contaba como no salida: A06 falso).')


def patch_25j(b):
    n3 = b.index_of_title('LISTO PARA LLENAR Y MARCHA DE M2')
    net = b.net(n3)
    set_pin(net, _ton(net, 'TON_Espera2'), 'PT', P + 'T_Asiento_Botellas')
    net.append_comment('V2.10j: con una sola botella se espera el mismo T_Asiento_Botellas del formato '
                       '(T_Espera_Botella_2 queda sin uso).')


# ============================================================ principal
BLOCKS = [
    ('01.Alarmas', patch_01),
    ('10.Marcha_Maquina', patch_10),
    ('20.Entrada_Botellas', lambda b: (patch_20(b), patch_20j(b))),
    ('25.Palas', lambda b: (patch_25(b), patch_25j(b))),
    ('30.Llenado', patch_30),
    ('40.Ajuste_Formatos', patch_40),
    ('50.Salidas', patch_50),
]


def main(src, dst):
    bl = os.path.join(src, 'PLC_PLC_1', 'Bloques', 'LlenadoraV2')
    ty = os.path.join(src, 'PLC_PLC_1', 'Tipos', 'LlenadoraV2')
    os.makedirs(dst, exist_ok=True)
    errs = []
    for name, fn in BLOCKS:
        b = Block(os.path.join(bl, name + '.xml'))
        fn(b)
        e = check(b)
        errs += ['%s: %s' % (name, x) for x in e]
        b.write(os.path.join(dst, name + '.xml'))
        print('OK  ', name)
    patch_udt(os.path.join(ty, 'UDT_Parametros.xml'), os.path.join(dst, 'UDT_Parametros.xml'))
    print('OK   UDT_Parametros')
    patch_db_param(os.path.join(bl, 'DB_Parametros.xml'), os.path.join(dst, 'DB_Parametros.xml'), True)
    print('OK   DB_Parametros')
    patch_db_param(os.path.join(bl, 'DB_Parametros_Copia.xml'), os.path.join(dst, 'DB_Parametros_Copia.xml'), True)
    print('OK   DB_Parametros_Copia')
    patch_db_sel(os.path.join(bl, 'DB_Selectores.xml'), os.path.join(dst, 'DB_Selectores.xml'))
    print('OK   DB_Selectores')
    hmi = [d for d in os.listdir(src) if d.startswith('HMI_')]
    if hmi:
        patch_hmi_tags(os.path.join(src, hmi[0], 'Variables', 'Tags_LlenadoraV2.xml'),
                       os.path.join(dst, 'Tags_LlenadoraV2.xml'))
        print('OK   Tags_LlenadoraV2 (HMI)')
    if errs:
        print('\n'.join(errs))
        sys.exit(1)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
