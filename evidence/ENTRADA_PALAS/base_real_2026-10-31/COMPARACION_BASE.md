# Base real (export del PLC, 31/10/2026 11:04) frente a la base provisional

- Proyecto `Llenadora_31_10_2026`: *Cargar del dispositivo (software)* + instantánea de todos los DB copiada como valores iniciales (Sergio). 27 bloques, 0 avisos.
- **Código idéntico** a la base provisional (comparando el XML sin la fecha de export): 01, 10, 15, 20, 25, 30, 40, 50, 60, 90, Main y Dosificado_FB.
- Solo cambian los datos: DB_Ajuste_Formatos, DB_Alarmas, DB_Formatos, DB_Parametros, DB_Parametros_Copia y DB_Selectores.
- La V2.10i generada sobre la base real es **idéntica** (salvo la fecha) a la auditada sobre la provisional en los 7 bloques de código.
- `DB_Formatos`: 14 formatos activos (250 ml PET … SEED 500 ml). No se toca.
- Valores: `changes/V2.10i/base_real_2026-10-31/VALORES_instantanea_vs_entrega.md`. Solo cambian los 3 parámetros nuevos y `T_Inercia_M1` (1 s → 500 ms). Además, DB_Selectores += `Sel_Llenado_Off` y `P_Avance_Sin_Llenar` (valor por defecto 0).
- Observación para el campo: los formatos 1, 2 y 4–8 tienen `Anticipo` = 0 y la ventana `Entrada`/`Transito` = 1,2 s/1,8 s (2ª apertura simultánea, avance de 2 huecos). Con `Anticipo` = 0, `PermisoEntrada` solo se da con palas en tolerancia (parado), así que en esos formatos la precarga no actúa (exige `M2_Mover`) y el ciclo queda como en V2.10h. La precarga solo tiene efecto en los formatos con anticipo (3 y 9–14). Hay que probar las dos familias de entrada: dos aperturas antes del avance (1, 2, 4–8) y entrada al vuelo (3, 9–14).

| Nº | Nombre | Dosis1/2 | Offset | Anticipo | Apertura | Entrada | Tránsito | Avance | Asiento |
|---|---|---|---|---|---|---|---|---|---|
| 1 | '250 ml PET' | 37/37 | 26800 | 0 | T#800MS | T#1S_200MS | T#1S_800MS | T#1S | T#200MS |
| 2 | '500 ml PET' | 74/74 | 26800 | 0 | T#800MS | T#1S_200MS | T#1S_800MS | T#1S | T#200MS |
| 3 | '500 ml Dorica' | 74/74 | 26800 | 14000 | T#800MS | T#700MS | T#801MS | T#1S | T#600MS |
| 4 | '750 ml PET' | 111/111 | 26800 | 0 | T#800MS | T#1S_200MS | T#1S_800MS | T#1S | T#200MS |
| 5 | '750 ml cristal' | 111/111 | 26800 | 0 | T#800MS | T#1S_200MS | T#1S_800MS | T#1S | T#200MS |
| 6 | '1 L PET' | 148/148 | 26800 | 0 | T#800MS | T#1S_200MS | T#1S_800MS | T#1S | T#200MS |
| 7 | '3 L PET' | 444/444 | 26800 | 0 | T#800MS | T#1S_200MS | T#1S_800MS | T#1S | T#200MS |
| 8 | '5 L cristal' | 740/740 | 26800 | 0 | T#800MS | T#1S_200MS | T#1S_800MS | T#1S | T#200MS |
| 9 | '500 mL Melani' | 77/77 | 29500 | 12000 | T#900MS | T#700MS | T#701MS | T#500MS | T#1S |
| 10 | '500 mL Origen' | 77/77 | 28000 | 12000 | T#800MS | T#700MS | T#701MS | T#500MS | T#200MS |
| 11 | 'Exclusive 500 ml' | 77/77 | 27000 | 12000 | T#900MS | T#700MS | T#701MS | T#500MS | T#1S |
| 12 | 'GARDIE 500 ml' | 76/76 | 28000 | 12000 | T#900MS | T#700MS | T#701MS | T#500MS | T#50MS |
| 13 | '500 mL ROYAL' | 77/77 | 27500 | 12000 | T#900MS | T#700MS | T#701MS | T#500MS | T#1S |
| 14 | 'SEED 500 ml' | 76/76 | 28200 | 12000 | T#900MS | T#700MS | T#701MS | T#500MS | T#50MS |
