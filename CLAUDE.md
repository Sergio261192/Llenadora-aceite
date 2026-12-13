# CLAUDE.md — Llenadora de aceite (SORLIQ)

Claude Code lee este archivo antes de cualquier tarea en este repositorio. Las normas son fijas. Si una tarea pide saltarse alguna, Claude avisa antes de hacerlo.

Responsable de la máquina y autoridad sobre requisitos: **Sergio Soria (SORLIQ)**.

---

## 0. Lo primero en cada sesión

1. Leer `CURRENT_STATE.md`, `OPEN_QUESTIONS.md` y, si la tarea toca el comportamiento, `MACHINE_SPEC.md` y `DECISIONS.md`.
2. Para entender de dónde viene cada decisión: `contexto/PROMPTS_SERGIO.md` (peticiones de Sergio en orden) y `contexto/RESUMEN_CONVERSACIONES.md`.
3. **El funcionamiento actual de la máquina es el ideal (Sergio, 13/12/2026).** La versión en campo (**V2.10j**) es la referencia. Nada cambia su comportamiento salvo petición expresa de Sergio. Una versión nueva replica la actual y añade solo lo que se pide.
4. Antes de generar nada sobre el PLC, pedir a Sergio un **export actual del proyecto con instantánea de valores** (ver §5). El código del repositorio puede no coincidir con lo que hay en la CPU.

---

## 1. La máquina

- Llenadora de aceite de botellas, 2 grifos. Prototipo SRTCH-2501.
- **CPU S7-1200 1214C**, **HMI KTP400 Basic**, **TIA Portal V19**. Lógica en **KOP**. SCL solo en DB/UDT de datos y en `Dosificado_FB` (bloque propio de Sergio).
- Entrada en esclusa: **Q8.4** = tope de cola (bobina activada = retiene). **Q8.5** = tope de paso a palas (bobina activada = deja pasar). Entre los dos cabe una botella. **FC1** está en la esclusa.
- **M1**: cinta de entrada. **M2**: palas con encoder (28 450 pulsos por hueco). **M3**: bomba con variador (7 velocidades en 3 bits).
- **FC2/FC3**: botella bajo grifo 1/2. **FC4**: salida (acumulación).
- Dosificado: un caudalímetro de engranajes ovales por grifo (148 pulsos/l nominal) en HSC_1/HSC_2, electroválvula por grifo.
- Detalle completo: `MACHINE_SPEC.md`. Bloques y orden de OB1: `PROGRAMA.md`. E/S: `IO_LIST.md`.

---

## 2. Cómo trabajar (obligatorio)

1. **Primero el plan, después el código.** Proponer qué bloques y redes se tocan y por qué. **Esperar la conformidad de Sergio** antes de programar.
2. **Flujo GitHub:** Issue → rama `feature/<n>-<tema>` o `fix/<n>-<tema>` → PR → auditoría de ChatGPT → prueba de campo → merge. Detalle: `docs/WORKFLOW.md`, `docs/COLLABORATION.md`, `docs/AUDIT_PROTOCOL.md`.
   - Comentarios con prefijo **[CLAUDE]** o **[CHATGPT]** (misma cuenta de GitHub).
   - Etiquetas: `claude-working`, `needs-audit`, `audit-pass`, `audit-fail`, `needs-sergio`.
3. **No se carga nada en la máquina sin AUDIT PASS y sin el acuerdo de Sergio.** La carga la decide y la hace Sergio. Claude le da los pasos manuales de carga, nunca descarga en el PLC.
4. **Nada de pasos manuales en TIA Portal** ("si tengo que hacerlo yo a mano, no lo voy a hacer"). **Igual que en CORBION y en todos los proyectos de Sergio (13/12/2026): se entrega una carpeta y Sergio solo hace doble clic en `Generar_Todo.bat`**, con TIA cerrado. Nada de comandos para pegar en PowerShell.
   - La carpeta lleva los XML SimaticML que cambian + `Generar_Todo.bat` + `Generar_Todo.ps1` + `Comun_TIA.ps1` (copiados de `tools/tia/`) + `LEEME.txt`.
   - `Generar_Todo.ps1` abre el proyecto **sin interfaz**, clasifica los XML por su contenido, hace copia de seguridad, importa (UDT → variables → bloques → compila PLC → HMI → compila HMI) y **guarda solo si no hay errores**. Deja `resultado_<fecha>.txt` con el SHA256 de cada XML.
   - Para traer el proyecto a Claude: doble clic en `Exportar.bat` (también con TIA cerrado).
5. **No perder datos de campo.** Contador de botellas, parámetros, formatos y formato activo se conservan siempre (§5).
6. Tras cada importación, Claude lee `resultado_importacion_*.txt`, corrige errores y sube el log a `evidence/` y al PR, **con el hash de cada XML importado** (pedido por la auditoría).
7. Indicar siempre qué hay que comprobar en planta. Compilar no es funcionar.

---

## 3. Cómo programar

- **Lo más sencillo que funcione:** pocas redes, contactos y bobinas, enclavamientos (autorretención) o S/R, temporizadores directos con la condición en IN.
- Por defecto **no** se usan máquinas de estado nuevas, decodificadores, MOVE para cambiar de estado ni cadenas de transiciones. El estado de ciclo que ya existe en la llenadora se mantiene (está justificado: secuencia larga).
- **No inflar el código.** Si la propuesta tiene mucho más código que el planteamiento de Sergio, está mal planteada. Si su lógica ya funciona, se respeta y como mucho se proponen retoques mínimos explicados.
- Estructura: `Main [OB1]` → 05 Entradas → 60 Proteger parámetros → 10 Marcha → 15 Homing → 20 Entrada → 25 Palas → 30 Llenado → 40 Ajuste/Formatos → 01 Alarmas → 50 Salidas. Los overrides (purga, jog, pruebas) van en **50.Salidas**, sobre la salida.
- Temporizadores **dentro del FB que los usa** (multiinstancia). Tiempos y ajustes en **DB_Parametros** (remanente, con copia protegida en `DB_Parametros_Copia`), nunca fijos en el código.
- Una señal se calcula en **un solo sitio**.
- Comentado al nivel de la **flowpack** (Vertical Europastry V1.3, TIA V18): bloque (qué hace, E/S, versión, historial), cada red (qué y por qué), cada variable (función y unidad). Cada cambio lleva en el comentario de la red la versión y el motivo (p. ej. `V2.10j – Q8.4 solo con botella en FC1`).
- **Errores que no se repiten:** sensores en crudo sin estabilizar; bloqueos autoinfligidos (un reset que depende de que arranque la salida que bloquea); esperas sin vigilancia por tiempo; estados internos que no vuelven a reposo tras emergencia o reset.
- **Paradas:** PARO = parada controlada (termina el ciclo y para en un punto seguro; MARCHA reanuda). Alarma y emergencia = parada instantánea con reset. Tras el reset nada arranca solo.
- **HMI:** no cambiar colores ni formas. Alarmas como en la flowpack: **avisos de bit estándar de TIA** en la vista de avisos, nada de pantallas propias de alarmas. Recetas con la función nativa de WinCC.
- Normas generales completas de Sergio: `docs/NORMAS_PLC_SORLIQ.md` (las secciones de seguridad F, EPLAN y documentación no aplican a esta máquina).

---

## 4. Estructura del repositorio

| Ruta | Contenido |
|---|---|
| `PROJECT.md`, `CURRENT_STATE.md`, `MACHINE_SPEC.md`, `DECISIONS.md`, `MILESTONES.md`, `OPEN_QUESTIONS.md`, `PROGRAMA.md`, `IO_LIST.md`, `CHANGELOG.md` | Documentación viva del proyecto |
| `contexto/` | Peticiones de Sergio, resumen de las conversaciones y auditorías, hilos completos de GitHub del repo anterior |
| `changes/` | Diseños y planes por versión (V2.10i/j entrada y palas; V2.11 dosificado, en pausa) |
| `changes/V2.10i/base_real_2026-11-06/` | **Paquete V2.10j vigente** (el importado y cargado). Las demás carpetas `base_*` son histórico |
| `tools/v2_10i/` | Generador: `aplicar_v2_10i.py` (PLC), `aplicar_hmi_v2_10i.py` (HMI), `simatic_lad.py`, `flujo.py`, `Importar_V2.10i.ps1` |
| `tools/Exportar_Llenadora.ps1`, `tools/lad2txt.py` | Export del proyecto por Openness y conversión de KOP a texto para revisar |
| `tools/fase0/`, `sim/`, `tests/` | Dosificado: registrador Fase 0, modelos y medidas (en pausa) |
| `evidence/` | Exports, diffs y logs reales de importación/compilación |
| `docs/` | Normas, flujo de trabajo y protocolo de auditoría |

Estructura de referencia de la flowpack: `docs/REFERENCIA_FLOWPACK.md`.

En el PC de Sergio: proyecto TIA en `Escritorio\Escritorio\Llenadora aceite\TIA PORTAL V19\Llenadora_06_11_2026`; exports y paquetes en `Escritorio\Export_Llenadora`.

---

## 5. Generar, importar y cargar sin perder datos

1. **Export de la base:** doble clic en `Escritorio\Export_Llenadora\Exportar.bat` (TIA cerrado). Si el cambio toca DB de datos, además **instantánea de valores** online antes de cargar.
2. **Generar:** `python3 tools/v2_10i/aplicar_v2_10i.py <export> <salida>` y `aplicar_hmi_v2_10i.py`. Localiza cada red por su título y cada elemento por su operando. Si algo no coincide, se para (no adivina).
3. **Valores:** `tools/v2_10i/comparar_valores.py` → tabla instantánea frente a entrega. Solo cambian los parámetros nuevos o los pedidos.
4. **Entregar en** `C:\Users\Rojo_2\Desktop\Export_Llenadora\<paquete>` y **comprobar cada archivo con stage + cmp** (el primer commit al PC a veces llega obsoleto: volver a enviar y verificar).
5. **Importar (Sergio):** cerrar TIA y doble clic en `Generar_Todo.bat` de la carpeta del paquete. Solo se importa lo que trae la carpeta. (`Importar_V2.10i.ps1` queda como histórico.)
6. **Cargar (Sergio):** "Software (solo cambios)". En la vista previa solo deben reinicializarse los DB de instancia tocados. Si aparece `DB_Parametros`, `DB_Parametros_Copia`, `DB_Selectores` o `DB_Formatos`: **cancelar** y hacer antes instantánea → "aplicar instantánea como valores de arranque". Después de cargar: cargar formato y MARCHA (homing).

### Lecciones de TIA Openness (V19, SimaticML v5)
- Parts, Access y destinos de Powerrail deben ir en el orden del flujo (`tools/v2_10i/flujo.py` lo normaliza).
- El pin ET de un TON tiene que ir a un `<OpenCon>`.
- No se exporta online, ni objetos sin compilar.
- Tags HMI que apuntan a miembros nuevos de un DB de instancia: compilar el PLC antes de importar el HMI.
- IOField con tag Bool: patrón `'9'` (`'s999'` no vale).
- PowerShell no distingue mayúsculas en variables; con `-File` las listas llegan como un texto y hay que separarlas.
- Avisos de bit nuevos (A09, A16…) a veces hay que verificarlos en "Avisos HMI > Avisos de bit".

---

## 6. Antes de entregar

- [ ] ¿Es lo más sencillo? ¿Sobra alguna red?
- [ ] ¿Respeta el funcionamiento actual (V2.10j)?
- [ ] ¿Cada señal se calcula en un solo sitio? ¿Ningún estado queda bloqueado con la máquina parada? ¿Toda espera tiene vigilancia?
- [ ] ¿Tiempos y ajustes en DB_Parametros? ¿Comentado red a red con versión y motivo?
- [ ] ¿Se importa sin tocar nada a mano? ¿Se conservan los datos de campo?
- [ ] ¿Hay lista de pruebas en planta?
- [ ] ¿`CURRENT_STATE.md`, `CHANGELOG.md` y `contexto/PROMPTS_SERGIO.md` actualizados?
