# Puntos abiertos

> La máquina funciona bien (V2.10j, ideal según Sergio). Ninguno de estos puntos se cambia sin hablarlo antes con él.

## 1. Auditoría de ChatGPT de la V2.10j (Issue #12, 06/11 19:43 · 06/11 20:40 · 07/11 09:45) — FAIL
Estos comentarios no se reportaron a Sergio cuando se publicaron (las revisiones automáticas solo miraban el PR #13). Hilo completo: `contexto/hilos_github/issue_12.md`.

**HIGH**
1. **Reanudación tras PARO durante A12:** objetivo de palas pendiente en estado 20 con FC4 todavía ocupada. Hay que confirmar que al dar MARCHA no avanza contra la salida llena.
2. **Precarga con M2 retenida:** 20 r7 debería exigir `S.M2_Marcha` y excluir `VerifFC4` / `PausaAcum`. Solo afecta con `Precarga_On = 1` (hoy desactivada).
3. **Q8.5 puede abrir en el mismo scan en que Q8.4 deja de retener** (orden TON_Separacion / TON_Anticipo / RetenerListo en 20 r4, r6–r7, r9). En campo no se ha visto; revisar.

**MEDIUM**
- A06 con un parpadeo de FC1 o una liberación justo en el scan de cierre (20 r9 / r11).
- `TON_Espera2` puede adelantar `ListoLlenar` para la 2ª botella (25 r3 / 30).
- Registrar los hashes del paquete importado (ya incluido en `CLAUDE.md` §2.6).
- Pruebas de campo T11/T12 y comprobación visual del HMI (pantallas del 05/11, avisos A09/A16).

## 2. Parámetros a confirmar
- `T_Inercia_M1`: en campo 800 ms; la decisión del 30/10 era 500 ms ajustable. ¿Se deja 800?
- `T_Acumulacion_Max`: entregado 3 s (requisito de Sergio) frente a 4 s de arranque en UDT.
- `T_Separacion_Cola` y los demás tiempos quitados de pantalla en V2.10j siguen en el DB sin efecto: confirmar que no influyen indirectamente.

## 3. Pruebas pendientes
- Precarga de la 1ª botella (`Precarga_On`) y palas a dos velocidades (`Pulsos_Aprox_M2`, `Vel_Aprox_M2`).
- Dosificado: Fase 0 de medida (`tests/FASE0_MEDIDA.md`), después retomar V2.11.

## 4. Organización
- Estructura flowpack revisada el 13/12 (`docs/REFERENCIA_FLOWPACK.md`): la llenadora ya la sigue. Sin cambios salvo que Sergio pida igualar nombres de pantallas o tablas de variables.
- **Repo público:** pasar a privado (lleva todo el programa de la máquina).
- **Acceso de ChatGPT** al repo nuevo para seguir auditando.
- Los Issues/PR #10–#13 del repo `TIA-PORTAL---AUTOMATION` siguen abiertos: decidir si se cierran con un enlace a este repo.
- Necesario un export actual del PLC con instantánea antes de cualquier cambio (la base del 06/11 puede no coincidir con los valores de hoy).
