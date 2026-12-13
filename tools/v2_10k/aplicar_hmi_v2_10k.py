"""V2.10k HMI: pantalla 10_Ajuste_Formato con los 3 ajustes de paso a palas claros.

Uso: python3 aplicar_hmi_v2_10k.py <carpeta_export> <carpeta_salida>
- Quita las filas "2ª apert. desde" (T_Entrada_Botellas) y "2ª apert. hasta" (T_Transito): sin uso desde V2.10k.
- Renombra "Apertura Q8.5 (ms)" -> "Q8.5 abierto (ms)" y "Avance palas (ms)" -> "Espera palas (ms)".
- Sube "Espera palas" y "Asiento botellas" para no dejar huecos (mismas formas, colores y tamaños).
Se para si algo del export no coincide.
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'v2_10i'))
from aplicar_hmi_v2_10i import load, write, items, by_name, set_attr, set_text  # noqa: E402


def buscar(base, nombre):
    for d, _, fs in os.walk(base):
        if nombre in fs:
            return os.path.join(d, nombre)
    raise FileNotFoundError(nombre)


def fila(t, n):
    return [by_name(t, '%s_F%s' % (p, n)) for p in ('Txt', 'Edit', 'EditA', 'Ver', 'VerE')]


def texto(el):
    return ' '.join(x.text.strip() for x in el.iter() if x.tag in ('p', 'Text') and x.text and x.text.strip())


def main(src, dst):
    t = load(buscar(src, '10_Ajuste_Formato.xml'))
    esperado = {'10': 'Apertura Q8.5 (ms)', '11': '2ª apert. desde (ms)', '12': '2ª apert. hasta (ms)',
                '13': 'Avance palas (ms)', '14': 'Asiento botellas (ms)'}
    for n, txt in esperado.items():
        if texto(by_name(t, 'Txt_F' + n)) != txt:
            raise SystemExit('Txt_F%s no es "%s"' % (n, txt))
    for n in ('11', '12'):
        for el in fila(t, n):
            el.getparent().remove(el)
    set_text(by_name(t, 'Txt_F10'), 'Text', 'Q8.5 abierto (ms)')
    set_text(by_name(t, 'Txt_F13'), 'Text', 'Espera palas (ms)')
    for n, top in (('13', 90), ('14', 118)):
        for el in fila(t, n):
            set_attr(el, 'Top', top)
    os.makedirs(dst, exist_ok=True)
    write(t, os.path.join(dst, '10_Ajuste_Formato.xml'))
    print('OK   10_Ajuste_Formato')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
