# CLAUDE.md — Normas de programación PLC de Sergio Soria (SORLIQ)

Este archivo lo lee Claude Code antes de cualquier tarea en este repositorio.
Son normas fijas. Si una tarea pide saltarse alguna, se avisa antes de hacerlo.

Complementa (no sustituye) a `README.md`, `docs/WORKFLOW.md` y `tia-core/` (protocolo de auditoría y colaboración).
Referencia de estilo de enclavamientos: `templates/REF_Enclavamiento_TampoGrande_LLIGATS.md`.
**Lecciones de CORBION (seguridad, SFB, HMI Unified, proceso): `docs/LECCIONES_CORBION.md`. Leerlas antes de empezar un proyecto de seguridad.**

---

## 1. Contexto

- Automatización industrial con PLC Siemens en **TIA Portal (V18 / V19 / V21)**.
- CPUs habituales: S7-1200 (1212C, 1214C), S7-1200 F (1214FC), S7-300 F (315F).
- Seguridad con componentes **Schmersal**: bloques SFB y biblioteca **BDF200**.
- HMI: paneles Siemens (KTP400 Basic, MTP700 Unified) con WinCC en TIA Portal.
- Proyectos de referencia, en `projects/`:
  - **LLIGATS** (tampografía): referencia de estilo de enclavamientos y de organización de la CPU con BDF200 / SFB.
  - **Flowpack vertical** (Europastry V1.3, TIA V18): referencia de comentarios, alarmas y estilo KOP.
  - **CORBION** (paletizado + enfardado, 1214FC, MTP700, SFB Schmersal): referencia de proyecto completo comentado.
  - **LLENADORA_ACEITE**: referencia de estructura modular OB1 → FC/FB.

---

## 2. Flujo de trabajo (obligatorio)

1. **Primero el plan, después el código.** Antes de programar, proponer el plan: qué bloques se tocan, qué redes cambian y por qué. **Esperar conformidad de Sergio.**
2. Cada cambio sigue `docs/WORKFLOW.md`: **Issue → rama → PR → auditoría de ChatGPT → prueba de campo → merge**.
3. **Nada de pasos manuales en TIA Portal.** Si hay que tocar a mano, la propuesta no vale. Los bloques se entregan como:
   - **XML SimaticML (KOP)** listo para importar, y
   - **script PowerShell de TIA Openness** para importarlo (el usuario ya está en el grupo "Siemens TIA Openness"), lanzado con **doble clic en `Generar_Todo.bat`** con TIA cerrado, como en CORBION (Sergio, 13/12/2026: "así para todos los proyectos"). Nunca comandos para pegar.
4. Si una versión anterior funcionaba en planta, **esa versión es la referencia**. Una versión nueva debe replicar su comportamiento y añadir solo las mejoras pedidas.
5. Nunca dar por bueno un cambio que no se ha probado en planta: indicar siempre qué hay que comprobar.

---

## 3. Cómo programar

### 3.1 Principio general: lo más sencillo que funcione

- **Pocas redes.** Contactos y bobinas.
- **Enclavamiento (autorretención) o Set/Reset** para memorizar estados.
- **Temporizadores directos** (TON/TOF) con la condición en la entrada IN.
- **No** usar por defecto: máquinas de estado con números de estado, decodificadores, MOVE para cambiar de estado ni cadenas de muchas transiciones.
- **Elegir la técnica según la tarea.** Enclavamientos simples donde basten. Una secuencia realmente larga (por ejemplo, el ciclo de la llenadora) sí puede llevar un estado de ciclo, pero hay que justificarlo en el plan.
- **No inflar el código.** Si la solución propuesta tiene mucho más código que el planteamiento de Sergio, está mal planteada.
- **Si su lógica ya funciona, se respeta.** Como mucho, retoques mínimos y explicados.

### 3.2 Lenguaje

- **Lógica en KOP (Ladder).**
- **SCL solo** para DB/UDT de datos y para cálculos que en KOP serían ilegibles (por ejemplo, regulación de caudal en un bloque de dosificado). Ese SCL va muy comentado.

### 3.3 Estructura de la CPU

- `Main [OB1]` llama a bloques modulares, en este orden:
  1. **FC Inputs**: lectura y acondicionamiento de entradas (filtros, flancos).
  2. **FB por función de máquina** (un FB por grupo funcional: transportador, tope, dosificado, etc.).
  3. **FC Outputs**: escritura de salidas físicas. Los **overrides** (purgado, manual, pruebas) se hacen aquí, sobre la salida, no dentro de los FB de proceso.
- Temporizadores **dentro del FB que los usa** (multiinstancia), no en DB sueltos.
- **DB_Param remanente** para parámetros ajustables. Los tiempos y valores de ajuste nunca van fijos en el código.
- **DB_Alarmas** con un bit por alarma (`A010_FalloDosificado`, etc.).
- Seguridad: organización como **LLIGATS**. Señales mapeadas según la biblioteca **SFB / BDF200**. Lo que se escribe en un DB externo (por ejemplo `DB_SFB1`) se declara como salida del bloque; lo que viene de campo, como entrada.
- Una señal se calcula **en un solo sitio**. Si una habilitación hace falta en varios bloques, se calcula una vez y se reutiliza.

### 3.3b Programa de seguridad (patrón LLIGATS, obligatorio)

- `01_INPUTS`: **todos los ESTOP1** (uno por dispositivo con el rearme de su zona; setas en un ESTOP1 por zona; cortinas intermedias condicionadas; rearme doble; temporizadores).
- `02_LOGIC`: **solo contactos y bobinas**. Primero el estado por tipo de dispositivo (setas, puertas, cortinas, **sin mezclarlos**), después las funciones de seguridad reales (SF1, SF2…), después las zonas (función + setas) y los accesos.
- `03_OUTPUTS`: **FDBACK** por F-DQ, salidas y desbloqueo de puertas.
- Las funciones de seguridad son las que define Sergio, **no una por dispositivo**. Preguntar qué dispara, qué corta y cómo se rearma cada una.
- Rearme por zona con su pulsador; las setas paran todo pero cada zona se rearma por separado; desbloqueo solo de las puertas de la botonera que pide el acceso.
- Temporizar en F con **ESTOP1 + TIME_DEL (ACK_NEC = 0)**, no con TON/TOF (fallan al importar por Openness).
- Detalle y porqué: `docs/LECCIONES_CORBION.md` §1.

### 3.4 Paradas y rearme

- **PARO** = parada controlada. No para al momento: termina el ciclo y para en un punto seguro (fin de llenado, espera sin proceso). MARCHA reanuda.
- **Alarma y paro de emergencia** = parada instantánea. Requiere **reset**.
- Tras el reset nada arranca solo: hace falta una orden de MARCHA.

### 3.5 Errores que no deben repetirse

- **Sensores en crudo.** Fotocélulas y detectores que deciden una acción se estabilizan con un TON o un filtro antes de usarse.
- **Bloqueos autoinfligidos.** Ninguna condición de reset puede depender de que arranque la misma salida que bloquea. Revisar siempre: "¿cómo se sale de este estado si la máquina está parada?".
- **Esperas sin salida.** Toda espera de un evento físico (botella, posición, arranque de bomba) lleva vigilancia por tiempo que termina en alarma.
- **Reset tras emergencia.** Comprobar que todos los bloques con estado interno vuelven a reposo.
- **Lógica de seguridad.** Nunca se puentea ni se simula una seguridad para que la máquina funcione. Cualquier cambio en la parte F se marca explícitamente y su validación la hace Sergio.

---

## 4. Nombres

- Nombres **descriptivos y completos**, en el idioma del proyecto (castellano o catalán, según el cliente). Ejemplos reales: `Solicitud_de_Acceso`, `Permis per moure`.
- Bloques: `FB_<Función>`, `FC_<Función>`, `DB_<Contenido>`.
- Temporizadores: `TON_<QuéEspera>` (por ejemplo `TON_TransitoEntrada`, `TON_EsperaArranqueBomba`).
- Parámetros de tiempo con prefijo `t` (`tTiempoTransitoEntradaPalas`). Contadores con prefijo `n`.
- Alarmas: `A<nnn>_<Descripción>`.
- Dispositivos de seguridad **por su TAG** (`SW29330_Puerta_Apilador_Batiente`). **"SFn" solo para funciones de seguridad reales**, nunca para nombrar un dispositivo.
- Módulos y equipos con el nombre del esquema EPLAN (`F-DI ... - 13A2`).
- Sin abreviaturas crípticas. Si hace falta leer el código para entender un nombre, el nombre está mal.

---

## 5. Comentarios

Todo comentado, con el nivel del Flowpack y de CORBION:

- **Bloque**: título; qué hace la máquina en esta parte; entradas y salidas principales; versión, fecha e historial de cambios.
- **Cada red**: título corto y comentario de **qué hace y por qué** (no repetir lo que ya se ve en el contacto).
- **Cada variable** de la interfaz y de los DB: comentario con su función y unidad (s, ms, mm, pulsos).
- **Señales de seguridad**: indicar qué protegen (puerta, zona, seta).
- **Cambios**: en el comentario de la red, la versión y el motivo (por ejemplo, `V2.10h – estabilizar FC2 antes de evaluar`).

---

## 6. HMI

- **No cambiar colores ni formas** de las pantallas existentes.
- **Alarmas: avisos de bit estándar de TIA** con la vista de avisos, como en el Flowpack. Nada de pantallas propias con listas o pilotos.
- Recetas con la función nativa de Recetas de WinCC.
- Parámetros críticos protegidos con usuario de Runtime **solo si Sergio lo pide** (en CORBION: sin roles ni contraseñas). Preguntarlo al empezar.
- **Una pantalla por vista**, sin elementos ocultos ni superpuestos. Indicadores de dispositivos siempre visibles; el sombreado de zona solo indica su estado.
- Nada tapa la instalación (desplazar, no reducir) y las referencias no se superponen.
- Fecha y hora arriba a la derecha. Avisos importados desde Excel generado (en V21 no por Openness).
- Detalles de HMI Unified y puesta en marcha del panel: `docs/LECCIONES_CORBION.md` §3.

---

## 6b. EPLAN

- La hoja IO de `projects/<PROYECTO>/eplan/EPLAN_Datos.xlsx` es la fuente única de las señales para TIA y para EPLAN.
- Si una tarea cambia E/S, se actualiza primero ese Excel y después se regeneran la tabla de variables de TIA y los datos de EPLAN.
- Normas detalladas de EPLAN: `eplan/CLAUDE.md`.

## 6c. Componentes y documentación

- Listado de componentes (BOM técnico y valorado): `componentes/CLAUDE.md`. Los precios no entran en el repositorio.
- Documentación final de entrega (un PDF montado desde Word, Excel y el esquema): `documentacion/CLAUDE.md`.
- Las cuatro salidas (TIA, EPLAN, componentes y documentación) salen del mismo Excel maestro del proyecto.
- **Proyecto completo desde un DASS**: seguir `docs/PROCESO_PROYECTO_INGENIERIA.md` fase a fase, con revisión de Sergio al final de cada una.

---

## 7. Entregables de cada tarea

1. Plan aprobado (en la Issue).
2. XML SimaticML de los bloques modificados + script PowerShell de importación.
3. Documento por bloque con la descripción red a red (`NN_<Bloque>_LAD.md`).
4. Registro de cambios en `projects/<PROYECTO>/CHANGELOG.md`.
5. **Lista de pruebas en planta**: qué comprobar, en qué orden y qué resultado se espera.
6. En seguridad, **descripción funcional numerada** de todo lo implementado (⚠ en lo que decide Claude) para que Sergio la valide OK/NOK punto a punto antes de las pruebas.
7. Línea de versión actualizada en los `.bat` de generación.

---

## 8. Comprobación antes de entregar

- [ ] ¿Es la forma más sencilla? ¿Sobra alguna red?
- [ ] ¿Respeta lo que ya funcionaba?
- [ ] ¿Cada señal se calcula en un solo sitio?
- [ ] ¿Ningún estado se queda bloqueado con la máquina parada?
- [ ] ¿Toda espera tiene vigilancia por tiempo?
- [ ] ¿Los tiempos ajustables están en DB_Param?
- [ ] ¿Bloque, redes y variables comentados?
- [ ] ¿Se importa sin tocar nada a mano en TIA Portal?
- [ ] ¿Hay lista de pruebas en planta?
- [ ] Seguridad: ¿ESTOP1 solo en INPUTS, LOGIC solo contactos sin mezclar tipos, FDBACK en OUTPUTS?
- [ ] ¿Dispositivos nombrados por TAG y "SFn" solo para funciones reales?
- [ ] ¿Se ha comprobado que en el PC no hay cambios sin subir antes de sobrescribir?
- [ ] ¿Se ha recordado que cambia la firma F y hay que repetir la validación?
