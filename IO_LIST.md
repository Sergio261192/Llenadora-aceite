# Lista de E/S (simbólica, `DB_IO`)

> Direcciones físicas: solo las confirmadas. El resto, completar con el export de la tabla de variables del PLC.

## Entradas (`DB_IO.E`)
| Señal | Función |
|---|---|
| `FC1_Esclusa` | Botella en la esclusa (entre Q8.4 y Q8.5) |
| `FC2_Grifo1` / `FC3_Grifo2` | Botella bajo grifo 1 / 2 |
| `FC4_Salida` | Acumulación en la salida |
| `Encoder` | Encoder de palas (HSC) |
| `Caudal1` / `Caudal2` | Caudalímetros grifo 1 / 2 (HSC_1 / HSC_2, 148 p/l nominal) |
| `PB_Marcha`, `PB_Paro`, `PB_Reset` | Pulsadores |
| `SetaOK` | Paro de emergencia OK |

## Salidas (`DB_IO.S`)
| Señal | Dirección | Función |
|---|---|---|
| `M3_Marcha` | %Q0.4 | Bomba en marcha |
| `M3_B0..B2` | %Q8.1–%Q8.3 | Velocidad de la bomba (7 pasos) |
| `Tope_Cola` | %Q8.4 | Tope de cola (activado = retiene) |
| `Tope_Paso` | %Q8.5 | Tope de paso a palas (activado = deja pasar) |
| `M1_Marcha`, `M1_Vel` | — | Cinta de entrada |
| `M2_Marcha`, `M2_Vel`, `M2_Conflicto` | — | Palas |
| `EV_Grifo1` / `EV_Grifo2` | — | Electroválvulas de grifo |
