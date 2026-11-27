# Validación y límites

## Entorno probado

Bazzite 45, KDE Plasma/Wayland, kernel 7.3.5, glibc 2.44, NVIDIA RTX 3070 Ti, Logitech G29 USB `046d:c24f`.
La validación corresponde al 27 de noviembre de 2026. No constituye una prueba de otras distribuciones, GPU o volantes.

## Arreglo IOP

El productor genera una variante del donante fijado. En una regresión con sus funciones reales extraídas:

- La base conserva 2.000 alarmas canceladas después de 2.000 ciclos.
- La corrección conserva cero después de 40.000 ciclos.
- Se comprueban callbacks, rearmado, cancelación selectiva, timers ausentes/inactivos/duplicados, reentrada y claves de 64 bits.

Pasaron **17 pruebas focalizadas, sin omisiones**, del productor, selección CMake y comportamiento. También pasaron
**10 CTest nativos seleccionados**, de controles, USB/DFP, volante, memoria, pacing, contabilidad y VU.

La suite Python completa del checkout Linux **no está toda en verde**: 603 pruebas, 6 fallos, 19 errores y 98 omisiones.
Los fallos del sampler dependen de rutas Windows; los errores incluyen imports exclusivos de Windows. No se confunden
esos resultados con las pruebas focalizadas satisfactorias.

## Pruebas físicas cortas

Se compararon dos binarios Linux desde la misma base, con el mismo SDK y ajustes, usando copias privadas de las partidas.
Escenario elegido: Sunday Cup, Beginner Course, Mazda RX-7. El G29 mantuvo el FFB activado.

La primera prueba con SDL del sistema no producía fuerzas reales y se excluyó. Después se empleó la misma SDL local
corregida en base y candidato. El usuario confirmó dirección, todos los pedales y FFB real, y posteriormente informó
que el candidato corrió bien sin problemas. No detalló el número exacto de carreras del candidato ni un relato separado
de guardar/cargar. Ambas sesiones terminaron con `NormalClose`.

| Métrica emitida | Base Linux | Candidato Linux |
|---|---|---|
| Carreras informadas | Aproximadamente 3 | Número exacto no especificado |
| Intervalos periódicos completos | 516,018 s | 460,794 s |
| Media de VBlanks/s | 59,895 | 59,866 |
| IOP medio ponderado | 3,537 ms por muestra | 1,156 ms por muestra |
| Rango IOP de los intervalos | 0,509–6,176 ms | 0,613–2,298 ms |
| Último CoreGS wall | 16,67 ms/VBlank | 16,67 ms/VBlank |
| Último GPU busy | 4,94 ms/VBlank | 4,89 ms/VBlank |
| Contadores finales renderizados / omitidos | 30.978 / 25 | 27.576 / 20 |

Las sesiones mezclan arranque, menús, cargas y carreras, y sus duraciones difieren. La media IOP menor es una observación
descriptiva, no una mejora causal equivalente de un porcentaje determinado. VBlanks/s no es necesariamente FPS
presentado con frame skip activo. Los percentiles por intervalo tampoco permiten inventar un 1% low global.

El muestreo de memoria comenzó en fases distintas del arranque; no se usan sus pendientes para afirmar una mejora o
regresión de fugas. No se añadió un contador periódico de `g_alarms` al juego; el mapa acotado se comprueba en la regresión.

El usuario decidió no prolongar la comparación a 30 minutos/cinco carreras por variante. La base Linux no reprodujo la
caída hacia 20 FPS durante esta prueba corta. **El funcionamiento físico corto fue satisfactorio; la eliminación del
lag tras sesiones prolongadas no está certificada.**

## Automatización pública

La receta nueva de este repositorio se ejecutó también desde un workspace independiente, descargando fuentes públicas,
aplicando los parches y reconstruyendo SDL y juego desde la ISO propia. Pasaron la generación con sus pines, las 17 pruebas
IOP y las 6 pruebas de automatización. `package.py --g29` creó un perfil nuevo y `ejecutar.sh --check` verificó paquete,
ISO enlazada y dependencias del host. Un arranque nativo Wayland/CoreGS 2 con RTX 3070 Ti alcanzó 600 VBlanks y terminó
con código 0; sus mapas de proceso confirmaron la SDL privada. Ese arranque no añade una prueba física de carreras.

| Artefacto de esa ejecución local | SHA-256 |
|---|---|
| Juego recién recompilado | `ce5cbed7022f0fec6498ea2f6c2edfa1ebdbad0ab74e07d9845cf0551c814b4a` |
| SDL recién compilada | `4fee815972d0fc465bd74a8e6e6b8593784a88a757070b1b9e0056bfe7de16cd` |

`python3 -m unittest discover -s tests -v` comprueba casos que no requieren juego: detección de archivos/parches alterados,
reutilización de fuentes, inventario y enlaces del paquete extraído, detección de GT4 bajo Wine y exclusión de datos
personales en Git. La construcción completa se comprueba localmente con una ISO propia; no se sube a CI ningún dato
ni compilado del juego.

Los paquetes generados en otra ruta o con otro compilador pueden tener hashes distintos. El procedimiento conserva
pines de fuente y de datos generados, junto con recibos de su binario concreto. Las pruebas físicas anteriores no deben
atribuirse a cualquier binario recompilado por terceros como si todos hubieran sido conducidos y validados.

## Comparación prolongada opcional

Si se decide ampliarla, usar al menos cinco carreras y 30 minutos por variante, mismo circuito, auto, clima, rivales,
renderer, escala, salida y frame skip. Reiniciar el proceso entre variantes y mantener varias carreras dentro de cada una.
Conservar el FFB. F7 inicia un intervalo y F8 lo registra en esta base; la opción `performance_report` también activa
informes periódicos.

Registrar controles, fuerzas reales, menú y guardado/carga, tiempos IOP/CoreGS/GPU, cuadros omitidos y memoria cuando
estén disponibles. Si ninguna base reproduce el problema, el resultado para el lag original continúa siendo inconcluso.
