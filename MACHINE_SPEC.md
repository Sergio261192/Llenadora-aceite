# Especificación de máquina

> Solo comportamiento confirmado por Sergio. Lo que no está confirmado va a `OPEN_QUESTIONS.md`.

## 1. Descripción general
- Llenadora de aceite de botellas con **2 grifos** que llena dos botellas a la vez (una "tanda").
- Recorrido: cola de botellas en la cinta **M1** → **esclusa** de una botella → **palas** (M2) que llevan las botellas bajo los grifos → llenado → salida (FC4).

## 2. Entrada (esclusa)
- **Q8.4** = tope de cola: con la bobina activada **retiene** toda la cola.
- **Q8.5** = tope de paso a palas: con la bobina activada **deja pasar** una botella.
- Entre Q8.4 y Q8.5 cabe **una botella**. La fotocélula **FC1** está en la esclusa.
- Ciclo (04/10/2026): palas en espera → Q8.4 retiene la cola → Q8.5 se abre y sale una botella a palas → Q8.5 se cierra → Q8.4 suelta y entra otra botella en la esclusa → Q8.4 retiene de nuevo.
- V2.10j: Q8.4 solo retiene **cuando FC1 ve botella** y mientras Q8.5 está abierto (que no pasen dos).
- Q8.5 solo abre con M1 en marcha desde `T_Inercia_M1` (cinta lanzada) y palas en posición o dentro de la ventana de anticipo (entrada al vuelo de la 2ª botella).

## 3. Palas (M2)
- Encoder incremental: **28 450 pulsos por hueco**. Homing con marca de referencia.
- Avance de un hueco por botella; M2 para cuando le quedan `Tolerancia_Hueco` pulsos y llega por inercia. Dispersión observada en V2.10h: 3–4 mm.
- Preparado (desactivado): aproximación en dos velocidades (rápido el recorrido, lento al final).

## 4. Llenado
- FC2 / FC3 ven la botella bajo cada grifo. Se estabilizan (`T_Estab_Grifos`) antes de usarse.
- M1 asienta las botellas contra las palas (`T_Asiento_Botellas`) antes de llenar.
- La tanda empieza a llenarse en cuanto hay botellas asentadas y botella en FC1 (V2.10i/j).
- M1 arranca justo al cerrarse los dos grifos (sin espera). M2 sigue parada hasta el fin del llenado.
- Vigilancia de arranque de la bomba: si no arranca en `T_Arranque_Bomba` → A08.
- Una botella nunca se llena dos veces (`Llenadas` hasta que palas indexa en automático).

## 5. Salida (FC4)
- FC4 ocupada = acumulación en la salida.
- Requisito de Sergio (31/10 y 06/11): la seguridad de FC4 **solo actúa en el avance de palas**, no durante el llenado. Se comprueba **al inicio de cada avance**: M1 en marcha hasta 3 s para despejar; si FC4 se libera, el avance sigue; si no, **A12** y espera; cuando FC4 se libera, sigue sola.

## 6. Modos, paradas y rearme
- Estados: PARADA, HOMING, POSICIONANDO, PRODUCCIÓN, PARANDO, VACIADO, ALARMA, EMERGENCIA.
- **PARO** = parada controlada: no para al momento, sigue el ciclo y para en un punto concreto (fin del llenado, espera sin proceso, pausa A12). **MARCHA** reanuda.
- **Alarma y paro de emergencia** = parada instantánea, con reset.
- Si una entrada se interrumpe con Q8.5 abierto (alarma, emergencia, reset, pérdida de referencia): aviso A16 y **VACIADO obligatorio** antes de producir.
- **Cargar un formato** borra la referencia: la siguiente MARCHA hace homing.
- **LLENADO OFF** (selector HMI): la tanda se para bajo los grifos sin llenar y avanza con el botón AVANZAR SIN LLENAR (para ajustes de posición). Tras un corte de tensión vuelve a LLENADO ON.
- Purga: botón HMI mantenido → bomba a velocidad 4 y los dos grifos abiertos (override en 50.Salidas).

## 7. Formatos y HMI
- Formatos (recetas WinCC) con parámetros por formato (pulsos de dosis por grifo, offset de entrada, retardos de cierre, anticipo…). 15 formatos en campo (13/12/2026 no verificado).
- Cada formato conserva sus propios valores; al elegirlo se cargan en `DB_Parametros` (remanente).
- Alarmas: **avisos de bit estándar** en la vista de avisos (como la flowpack).
- No cambiar colores ni formas de las pantallas.


## 8. Dosificado
- Dos grifos con electroválvula (EV1, EV2). Cada grifo tiene su caudalímetro de engranajes ovales: 148 pulsos/l según el fabricante (sin calibrar).
- Bomba M3 con variador de 7 velocidades. Al final del llenado, la velocidad baja a la mínima (step 1).
- Grifos de estrangulación manuales en el circuito, para que el flujo sea más controlado. Presión con ellos cerrados: 1,4 bar trabajando y 2,1 bar estática tras el cierre. Al abrirlos: unos 1,1 bar.
- Sensor de presión instalado en el circuito. Hoy no se usa en el PLC.
- Error actual de la dosis: 3–4 ml, mayor con menos presión.
- Sergio quiere trabajar a menos presión, para que el aceite salga más rápido, con la dosis estable.
- **Confirmado (23/10/2026):** la variación de la dosis aparece **al mover el estrangulador**. Con el estrangulador quieto, la dosis no varía (no hay deriva dentro de una producción).
- **Signo confirmado:** a menor presión (≈1,1 bar) sale **más** aceite; a mayor presión (≈1,4 bar), **menos**.
- **Requisito:** **dosis repetible con cualquier posición del estrangulador o presión**, sin tener que recalibrar el cierre cada vez que se mueve.

- **Datos de instalación (Sergio, 24/10/2026):**
  - bomba de **paletas (desplazamiento positivo)** con variador;
  - **un sensor de presión común** para el circuito;
  - **válvula antirretorno** instalada: al cerrar los grifos, la presión sube a unos 2 bar;
  - cada grifo cierra cuando alcanza sus pulsos, de forma independiente.
  - **Sergio (13/12/2026):** orden del circuito **bomba → sensor de presión → estrangulador → caudalímetro → electroválvula/grifo** (el sensor mide la presión común antes de los dos estranguladores). **No hay válvula de alivio ni retorno a depósito.**
  - El sensor está en la entrada analógica integrada de la CPU (dirección a confirmar en el export).
  - Hay báscula para las pesadas.

### Restricciones del dosificado
- La regulación de la bomba de Dosificado_FB se mantiene sin cambios.
- La dosis se introduce en ml por formato.

### Pendiente de confirmar (dosificado)
- Factor real del caudalímetro (calibración por pesada).
- Tiempo de cierre real de las electroválvulas.
- Valor online de la estática `J` de Dosificado_DB.
- Tiempo de ciclo real del OB1.

## 9. Instalación (histórico)
- Bomba de paletas (desplazamiento positivo) con variador, a 0,2 m del suelo; depósito a 1 m; electroválvulas de grifo a 1,6 m.
- El 13/09/2026 se diagnosticó entrada de aire por falta de antirretorno; el 24/10/2026 Sergio confirma la **válvula antirretorno instalada**.
