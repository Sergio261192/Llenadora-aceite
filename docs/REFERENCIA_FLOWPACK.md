# Estructura de referencia: proyecto flowpack (Vertical V1.3, TIA V18)

Revisado el 13/12/2026 sobre el export que hay en el portátil de Sergio (`UserFiles/Exportacion_Claude`, 19/11/2026). El proyecto del cliente **no se copia a este repo**; aquí solo se recoge su estructura.

## Programa
- `Main`: redes con título que agrupan las llamadas por función: contadores rápidos (HSC) → alarmas → funcionamiento de la máquina (un bloque por grupo funcional) → motores/variadores (hardware de salida al final).
- Bloques numerados por función: `01.Alarmas`, `06.…`, `10.…` … `40.Dosificador`, `50.Motores_Hardware` (salidas físicas al final).
- Datos: `DB_Parametros`, `DB_Recetas`, `DB_Selectores`, un DB por HSC, DB de contadores.
- Tablas de variables separadas: `Variables_I_O`, `Variables_Alarmas`, `Variables_PLC`.

## HMI
- Pantallas numeradas por zona: `0.Alarmas`, `10.Pantalla de Trabajo`, `20.Menu Principal`, `25.Manuales`, `30–3x.Formato_n`, `50–5x.Dosificador_n`, `70.Recetas`, más las de sistema.
- Una plantilla común y listas de textos/gráficos.

## Comparación con la llenadora (V2.10j)
- Ya sigue el mismo esquema: bloques numerados por función, `01.Alarmas`, salidas al final (`50.Salidas`), `DB_Parametros`/`DB_Selectores`/`DB_Formatos`, alarmas de bit estándar.
- Diferencias que **no** se cambian sin petición de Sergio: la llenadora usa FB con multiinstancia (la flowpack, FC), y sus pantallas se numeran `00_Principal`, `03_Menu`, `05_Ajustes_Esclusa`, `11_Llenado`…
