"""V2.10k (Issue #1 de Llenadora-aceite): quita el aviso A06 y deja el paso a palas con 3 ajustes por formato.

Uso:  python3 aplicar_v2_10k.py <carpeta_base> <carpeta_salida>
  <carpeta_base> = export de Exportar_Llenadora.ps1 (o carpeta con los XML de la V2.10j). Se busca
  20.Entrada_Botellas.xml dentro, a cualquier profundidad.
Solo cambia la LÓGICA de 20.Entrada_Botellas. Ningún DB ni interfaz cambia → no se reinicializa nada.
Localiza cada red por su título y cada elemento por su operando; si algo no coincide, se para.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'v2_10i'))
from simatic_lad import Block, check  # noqa: E402

V = 'V2.10k'


def buscar(base, nombre):
    for d, _, fs in os.walk(base):
        if nombre in fs:
            return os.path.join(d, nombre)
    raise FileNotFoundError(nombre)


def upstream(net, uid, acc=None):
    """Operandos de todo lo que alimenta a uid."""
    acc = set() if acc is None else acc
    for pin in ('in', 'pre', 'en', 'IN', 'in1', 'in2'):
        s = net.source_of(uid, pin)
        if s and s != ('RAIL',):
            op = net.operand_of(s[0])
            if op:
                acc.add(op)
            for p2 in ('in1', 'in2'):
                o2 = net.operand_of(s[0], p2)
                if o2:
                    acc.add(o2)
            upstream(net, s[0], acc)
    return acc


def patch_20(b):
    # --- Red 3: palas avanza cuando Q8.5 lleva T_Avance_Palas cerrado (sin la ventana T_Entrada/T_Transito)
    net = b.net_by_title('TIEMPOS DE LA ENTRADA')
    net.bypass(net.find_one('Contact', '#TON_Intro.Q', negated=False), 'in', 'out')
    ton = [p.get('UId') for p in net.parts if p.get('Name') == 'TON' and
           p.find('.//{*}Instance/{*}Component').get('Name') == 'TON_Intro']
    assert len(ton) == 1
    net.delete_rung(ton[0])
    net.set_text('Comment', 'Apertura de Q8.5 = T_Apertura_Tope. Palas avanza cuando Q8.5 lleva T_Avance_Palas cerrado '
                 'desde la apertura (TON_Avance). ' + V + ' (Sergio 13/12): se quita la ventana de 2ª apertura al vuelo '
                 '(T_Entrada_Botellas / T_Transito): con Q8.5 abierto más tiempo que la ventana nunca se cumplía y solo '
                 'confundía el ajuste. Ajustes de paso por formato: T_Apertura_Tope, T_Avance_Palas, Pulsos_Anticipo_Entrada.')
    # --- Red 6: fuera la rama de la 2ª apertura (Entra2)
    net = b.net_by_title('APERTURAS DE Q8.5')
    c2 = net.find_one('SCoil', '#Entra2')
    tope = [u for u in net.find('SCoil', '#Tope') if '#TON_Intro.ET' in upstream(net, u)]
    assert len(tope) == 1, tope
    net.delete_rung(c2)
    net.delete_rung(tope[0])
    net.append_comment(V + ': sin 2ª apertura al vuelo (una botella por apertura, como funciona hoy en máquina).')
    # --- Red 11: aviso A06 suprimido; solo queda la memoria de Q8.5 (TopeAnt), que usa la red 9
    net = b.net_by_title('AVISO A06: LA BOTELLA NO SALE')
    for name, op in (('SCoil', '#SalioBotella'), ('RCoil', '#SalioBotella')):
        net.delete_rung(net.find_one(name, op))
    for name in ('Move', 'Add'):
        for u in [p.get('UId') for p in net.parts if p.get('Name') == name]:
            net.delete_rung(u)
    assert net.find('Coil', '#TopeAnt'), 'falta TopeAnt'
    net.set_text('Title', 'MEMORIA DE Q8.5 (' + V + ': AVISO A06 SUPRIMIDO)')
    net.set_text('Comment', V + ' (Sergio 13/12): se quita el aviso A06 "la botella no sale (3 aperturas)": con las '
                 'botellas pegadas FC1 no llega a verse libre y el aviso quedaba fijo con la máquina funcionando bien. '
                 'Un atasco real ya se ve: palas sin botella → FC2/FC3 no ven nada (TON_EsperaGrifos) y sin botellas → A11. '
                 'Queda solo TopeAnt (flanco de cierre de Q8.5 para la red 9).')
    # --- Red 17: Atasco siempre a 0 (01.Alarmas: Al_1_5 := Atasco → A06 nunca se activa)
    net = b.net_by_title('ESTADO Y DIAGNÓSTICO PARA EL HMI')
    net.delete_rung(net.find_one('Coil', '#Atasco'))
    net.rung(None, [('R', '#Atasco')])
    net.append_comment(V + ': Atasco siempre 0 (aviso A06 suprimido).')


def main(src, dst):
    os.makedirs(dst, exist_ok=True)
    b = Block(buscar(src, '20.Entrada_Botellas.xml'))
    patch_20(b)
    e = check(b)
    if e:
        print('\n'.join(e))
        sys.exit(1)
    b.write(os.path.join(dst, '20.Entrada_Botellas.xml'))
    print('OK   20.Entrada_Botellas')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
