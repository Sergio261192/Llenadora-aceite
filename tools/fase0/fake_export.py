"""Genera un DB_Registro_Fase0.xml de prueba con la estructura de export de TIA (Subelement Path = índices de los arrays), a partir de prueba_registro.py."""
import sys, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import prueba_registro as P
r = P.r
def leaf(name, items):
    subs = ''.join(f'<Subelement Path="{",".join(map(str, k))}"><StartValue>{v}</StartValue></Subelement>' for k, v in items)
    return f'<Member Name="{name}" Datatype="X">{subs}</Member>'
reg = []
fields = {'Num': [], 'Formato': [], 'Modo': [], 'J': [], 'CicloMax_ms': []}
G = {k: [] for k in ('NPul', 'T', 'Paso', 'P', 'PCierre', 'PMaxPost', 'TOtroCierre', 'NPost', 'TPost', 'PrelCierre', 'PrelFinal')}
for i in range(1, 31):
    R = r.Reg[i]
    if not R.get('Num'): continue
    fields['Num'].append(((i,), R['Num'])); fields['Formato'].append(((i,), 9)); fields['Modo'].append(((i,), 0)); fields['J'].append(((i,), 3.0)); fields['CicloMax_ms'].append(((i,), R['CicloMax_ms']))
    for g in (1, 2):
        g_ = R['G'][g]
        for k in ('NPul', 'PCierre', 'PMaxPost', 'TOtroCierre', 'NPost', 'PrelCierre', 'PrelFinal'): G[k].append(((i, g), g_.get(k, 0)))
        for k, arr in (('T', g_.get('T', [])), ('Paso', g_.get('Paso', [])), ('P', g_.get('P', []))):
            for j, v in enumerate(arr, 1): G[k].append(((i, g, j), v))
        for j, v in enumerate(g_.get('TPost', [])[:g_.get('NPost', 0)], 1): G['TPost'].append(((i, g, j), v))
inner = ''.join(leaf(k, v) for k, v in fields.items()) + '<Member Name="G" Datatype="Array[1..2] of Struct">' + ''.join(leaf(k, v) for k, v in G.items()) + '</Member>'
xml = f'<Document><SW.Blocks.InstanceDB><AttributeList><Interface><Sections><Section Name="Static"><Member Name="Reg" Datatype="Array[1..30] of Struct">{inner}</Member></Section></Sections></Interface></AttributeList></SW.Blocks.InstanceDB></Document>'
open(sys.argv[1], 'w').write(xml)
