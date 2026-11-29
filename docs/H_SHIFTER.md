# Cambio en H: primera etapa experimental

Esta etapa añade selección directa de las marchas del jugador en GT4 NTSC-U v2.00. La configuración está en la
sección **Wheel** del launcher. El modo permanece desactivado hasta que se asignan las seis posiciones y la reversa.
El embrague sigue siendo automático salvo que se active por separado **Manual clutch**. El pedal progresivo,
sus requisitos y su alcance se describen en [CLUTCH](CLUTCH.md).

El release 1.3.0-T0.2 incluye este trabajo y utiliza un launcher y un juego compatibles juntos.
La validación del usuario se realizó con un perfil de prueba separado. Una interfaz nueva no debe escribir su configuración sobre un
runtime anterior: el launcher actual comprueba las capacidades `direct-h-shifter-v1` y `manual-clutch-v1`
antes de considerar instalado el juego. El preparador también exige `direct-h-shifter-replay-v1`.

## Configuración y prueba

1. Conectar la palanca a la base del G29 y dejarla en punto muerto.
2. En **Wheel**, buscar **H-pattern shifting · Experimental**, debajo de Force Feedback.
3. Usar **Map** para cada posición 1–6 y R. Volver a punto muerto antes de iniciar cada captura.
4. Activar el modo H. Los cambios se aplican en el siguiente **Play**.
5. Elegir transmisión **Manual** dentro de GT4.
6. Probar un salto válido, por ejemplo sexta a cuarta con una caja de seis marchas, o quinta a tercera con una de cinco.

Las posiciones que exceden la cantidad de marchas del coche se rechazan; no se convierten silenciosamente en otra marcha.
Punto muerto abre el embrague automático conservando el índice de relación interno. GT4 no tiene un valor propio de
marcha neutral: su HUD puede conservar la marcha atenuada, mientras Wheel muestra N. La reversa se rechaza cuando la
velocidad del drivetrain supera el umbral conservador usado por el selector; su escala física queda pendiente de medir.

El código posterior al release T0.2 reconoce el jugador de `RaceSinglePlayer` (GT Mode y Arcade Single Race),
`RaceSolitaire` (licencias y pruebas individuales) y `RaceFreeRun` (Arcade Time Trial). El parche 0010 resuelve
la entrada física mediante el getter de cada familia; en Solitaire admite ambas ubicaciones del jugador y excluye
las dos entradas de fantasma. No modifica el formato de los paquetes de repetición ni requiere nuevas inserciones AOT.
Sunday Cup conserva su ruta anterior. Pausa, contexto inválido o pérdida de entrada no autorizan control desde la palanca.
La ampliación de modos requiere el runtime corregido; el release público T0.2 anterior no incluye el parche 0010.
La palanca cede al control original desde la pantalla «presiona el acelerador», durante la salida y desde la meta.
También respeta la retención de salida, la inhibición de cambios de la transmisión y el flag de fin de carrera.
Durante esos periodos, ambos puntos de intervención ceden el control a GT4 sin cambiar marcha, embrague ni solicitudes
originales. Cuando el juego devuelve el control al jugador, se exigen dos muestras nuevas de la palanca.
Las repeticiones nuevas de estas carreras registran la orden H dentro de la extensión nativa del paquete de control.
Al reproducirlas se usa esa orden, sin consultar la palanca ni exigir que H esté activado en Wheel. Las repeticiones
antiguas sin esa información siguen el comportamiento original. Las carreras grabadas con la primera versión de H
perdieron las marchas directas: esta corrección no puede recuperar esos datos.

Una repetición grabada con H necesita un runtime con `direct-h-shifter-replay-v1` para reproducir esos cambios fielmente.
El contenedor de repetición y el formato de partida permanecen nativos; un ejecutable anterior puede leer la repetición,
pero carece de la interpretación H necesaria. Los **fantasmas de una vuelta todavía no tienen soporte H validado**:
utilizan otro grabador. Su fidelidad no queda cubierta por esta corrección.

### Coches con tracción integral

El cambio H con embrague automático conserva la transmisión nativa de los coches 4WD. El parche 0011 amplía el
embrague manual al sistema 4WD de tipo interno 5 medido en el Skyline GT-R R34, con sus comprobaciones de geometría
y diferencial. El parche 0012 añade el tipo interno 3 del Celica GT-FOUR ST165, medido en B-11.
El parche 0013 añade el tipo interno 4 del Peugeot 205 Turbo 16 medido en B-12.
Otras disposiciones 4WD siguen cediendo al control original con Manual clutch activado; en esos casos,
desactiva Manual clutch antes de iniciar el juego para usar H con el embrague automático.
La ampliación 4WD usa paquetes de repetición versión 4. Los FR/FF conservan versión 3 y las repeticiones 4WD anteriores
mantienen su comportamiento. El Celica usa versión 5 y el Peugeot versión 6; las versiones anteriores de esos tipos siguen inactivas.
Consulta [CLUTCH](CLUTCH.md) para alcance, modelo y validación.

## Estado de la palanca en Wheel

El encabezado muestra dos chips independientes: el volante conectado y el estado de la palanca.
**Shifter detected** confirma dos lecturas consecutivas de una marcha asignada, incluso con H desactivado;
**H enabled** o **H disabled** refleja la opción guardada en Wheel. El punto muerto inicial muestra
**Shifter not confirmed**: introduce una marcha para confirmar la detección. Volver a neutral conserva esa evidencia.

La confirmación se reinicia al desconectar un dispositivo referenciado, cambiar las asignaciones o reiniciar SDL.
Mientras el juego utiliza el volante, aparece **Shifter check paused**. En una palanca conectada a la base del G29,
retirar solo el cable de la palanca puede producir la misma lectura que neutral: el chip confirma actividad observada,
no una señal independiente de presencia física. Su tooltip explica esta limitación.

## Implementación

El trabajo de investigación de [luanantony en PR #255](https://github.com/moesuito/gt4-staticrecomp/pull/255), commit
`b4f0fab222f85ec00f63a84348714f6c7c7fd123`, identificó la transmisión. Esta adaptación comprueba los puntos de
intervención contra las unidades de nuestra ISO verificada y evita el puntero cacheado y el bloque de parámetros del PR.

- `Automobile + 0x624` es la relación real, no una copia del indicador del HUD.
- Las cinco inserciones de la etapa H en cuatro unidades AOT notifican el contexto, registran y consumen la orden por paquete, aplican el
  destino después del embrague automático y antes de las fuerzas, y mantienen el escritor posterior en ese destino.
  No se generan pulsos de subir o bajar.
- La identidad usa el input físico embebido en la carrera, compartido por `CarRecord + 0x343C` y `Automobile + 0x0C`.
  Se resuelve de nuevo antes de intervenir, con comprobaciones de rango, modo, pausa, propiedad y tipo de transmisión.
- Ambos puntos comprueban `Automobile + 0x5BE` (`u16`, inhibición del selector), `Automobile + 0x5C0` (`u8`, retención
  de salida) y `RaceBase + 0xD80` (`u32`, fin de carrera), antes de sustituir el control original. Además, ceden si
  `Automobile + 0x56A == 1` o `Automobile + 0x56B != 0`, igual que el selector original: estos estados cubren
  el control previo a la salida y la transición de meta antes del flag de fin.
- La ausencia de un dispositivo SDL referenciado y las asignaciones ambiguas se distinguen del punto muerto.
  Se exigen dos muestras consecutivas estables. Con la palanca conectada a la base, no se ha validado distinguir
  su desconexión física del estado sin botones que representa neutral mientras la base permanece conectada.
- La extensión H con embrague automático (versión 1) añade seis bytes después de los cuatro o seis comandos nativos. Incluye identificación, versión y
  posición; la ausencia de una orden válida devuelve el control original. La compresión original conserva bytes
  inactivos entre paquetes: el productor H hereda esa cola del grabador y el consumidor restaura solo la longitud,
  para que las transiciones entre marcha, neutral y ausencia de orden no alteren las diferencias comprimidas.
  Las versiones 2 y 3 del embrague manual añaden siete bytes y conservan también el recorrido cuantizado del pedal.
  La versión 3 selecciona la capacidad nominal corregida; las repeticiones versión 2 conservan la física anterior.
- `hshifter_units.py` conserva el inventario base fijado y verifica que eliminar sus inserciones recupera exactamente
  los archivos originales. Las unidades derivadas y el ejecutable permanecen privados.

Las pruebas de configuración, generación y RAM simulada no sustituyen una prueba real en pista. La aceptación física
debe comprobar salto de marchas sin intermedias, neutral, reversa, salida, llegada, reinicio de carrera, dirección,
pedales, FFB y una repetición completa de una carrera nueva.
