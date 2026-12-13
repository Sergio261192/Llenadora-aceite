# Programa PLC (V2.10j)

## Orden de llamada en `Main [OB1]`
| Orden | Bloque | Función |
|---|---|---|
| 1 | `05.Entradas` | Lee y estabiliza entradas a `DB_IO.E` (FC1–FC4 filtradas, pulsadores, seta) |
| 2 | `60.Proteger_Parametros` | Copia protegida de `DB_Parametros` ↔ `DB_Parametros_Copia`; en marcha no se pueden cambiar desde panel |
| 3 | `10.Marcha_Maquina` | Estados (PARADA 0, HOMING 10, POSICIONANDO 20, PRODUCCIÓN 30, VACIADO, PARANDO, ALARMA 90, EMERGENCIA), PARO controlado (`ParoPedido`, `PuntoParada`), rearme |
| 4 | `15.Homing_Encoder` | Referencia de palas, vigilancia de encoder |
| 5 | `20.Entrada_Botellas` | Esclusa Q8.4/Q8.5, `Retener`, `Tope`, entrada al vuelo, precarga, A06, A16 (`TransferenciaDudosa`) |
| 6 | `25.Palas` | Indexado de M2 por pulsos (`Objetivo`, `M2_Mover`, `EnPosicion`), dos velocidades, A04 |
| 7 | `30.Llenado` | `ListoLlenar`, `PuedeLlenar`, `Llenadas`, `LiberarM1`, `BloquearTransportes`, FC4 (`VerifFC4`, `PausaAcum`, A12), LLENADO OFF; llama a `Dosificado_FB` (SCL de Sergio) |
| 8 | `40.Ajuste_Formatos` | Recetas/formatos, cargar formato (`PedirHome`) |
| 9 | `01.Alarmas` | Palabra `Alarmas_1` (%MW100) bits `Al_1_n`; nivel 1 para, avisos informan; validación de parámetros (A10) |
| 10 | `50.Salidas` | Única escritura de salidas `DB_IO.S`; overrides de purga, jog, vaciado y homing |

## Datos
- `DB_Parametros` (UDT_Parametros, remanente) y `DB_Parametros_Copia`.
- `DB_Selectores` (selectores HMI: LLENADO OFF, etc.).
- `DB_Formatos` (recetas; **nunca** en un paquete).
- `DB_IO` (`E` entradas, `S` salidas), DB de instancia de cada FB.

## Alarmas (bits de `Alarmas_1`)
- A06 = `Al_1_5`: la botella no sale de la entrada (3 aperturas) — aviso.
- A09 = `Al_1_8`: llenado deshabilitado — aviso.
- A10 = `Al_1_9`: parámetros no válidos — nivel 1.
- A11 = `Al_1_10`: sin botellas en la cinta de entrada — aviso.
- A12: salida acumulada (FC4) — pausa.
- A16 = `Al_1_15`: entrada interrumpida, hacer VACIADO — aviso.
- Resto (A01–A15): ver comentarios de `01.Alarmas.xml` y textos en el HMI.

## Parámetros (`UDT_Parametros`, valores de arranque del paquete V2.10j)
Ver `changes/V2.10i/base_real_2026-11-06/VALORES_instantanea_vs_entrega.md` (valores reales del 06/11, CNT_Total 8232).

En pantalla 05 (V2.10j): `T_Apertura_Tope`, `T_Entrada_Botellas`, `T_Transito`, `T_Avance_Palas`, `T_Inercia_M1`, `T_Acum_Arranque`, `T_Sin_Botellas`, `T_Filtro_FC1`, `Modo_Tope_Cola`, más velocidades y palas.
Sin efecto desde V2.10j (siguen en el DB): `T_Retardo_Apertura`, `T_Retencion_FC1`, `T_Anticipo_Cola`, `T_Separacion_Cola`, `T_Espera_Botella_2`.

## Diseño detallado
- `changes/V2.10i_ENTRADA_PALAS.md` (diseño), `changes/V2.10i_PLAN_IMPLEMENTACION.md`, `changes/V2.10i_TRAZAS.md` (trazas T1–T12 scan a scan).
- Dosificado: `changes/V2.11_DOSIFICADO.md`, `changes/V2.11/`.
