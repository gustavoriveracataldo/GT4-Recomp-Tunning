# GT4 Recomp Tunning

**Para Linux x86-64. Probado en Bazzite 45, KDE Plasma/Wayland, Logitech G29 y NVIDIA RTX 3070 Ti.**

La versión de prueba es **1.3.0-T0.2 (Tuning 0.2)**: añade cambio en H, embrague manual progresivo,
repeticiones compatibles y una portada actualizada en inglés. Hecha por Moesuito y modificada por Guzz.
Consulta las [notas de Tuning 0.2](docs/release-notes/1.3.0-T0.2.md).

Receta para construir y ejecutar GT4Recomp de forma nativa en Linux, con el arreglo de alarmas IOP del volante,
una SDL con correcciones para el G29 y el launcher gráfico. No requiere Wine ni Proton.

Este repositorio reúne automatización, parches y versiones exactas de las fuentes públicas. No es el proyecto original
de GT4Recomp: se basa en el port Linux de [escarneiro](https://github.com/escarneiro/gt4-staticrecomp), derivado de
[GT4Recomp](https://github.com/moesuito/gt4-staticrecomp). Los autores originales conservan su atribución.

## Descargar y usar el launcher

El [release para Linux, 1.3.0-T0.2](https://github.com/gustavoriveracataldo/GT4-Recomp-Tunning/releases/tag/v1.3.0-T0.2)
usa **el mismo launcher gráfico de GT4Recomp**, con la preparación del programa corregido integrada en su botón de instalación.

1. Descarga [**GT4-Recomp-Tunning-1.3.0-T0.2-x86_64.AppImage**](https://github.com/gustavoriveracataldo/GT4-Recomp-Tunning/releases/download/v1.3.0-T0.2/GT4-Recomp-Tunning-1.3.0-T0.2-x86_64.AppImage).
2. Permite su ejecución desde **Propiedades → Permisos** del gestor de archivos y ábrelo.
3. En el launcher, pulsa **Install**, elige tu ISO compatible y continúa la preparación.
4. La primera vez se descargarán los componentes y se construirá el programa corregido. El launcher muestra el progreso;
   cuando todo esté listo podrás usar **Play**.

No necesitas clonar este repositorio, abrir una terminal ni escribir comandos. La primera preparación requiere Internet,
descarga varios GB y puede tardar; no es una descarga instantánea de un juego listo para redistribuir. Tu ISO no se incluye
ni se sube a ningún servidor. El release contiene el launcher y la receta; el programa con código del juego se construye
localmente a partir de tu copia.

Se crea un acceso **GT4 Recomp Tunning** en el menú de aplicaciones. El launcher y sus datos quedan en una ubicación
persistente del usuario; no necesitas conservar el AppImage de Descargas. Una instalación previa en Steam/Proton permanece
intacta. El `.tar.gz` del release ofrece la misma aplicación para extraer y abrir `AppRun` si no puedes usar AppImage.

La versión está dirigida al **Bazzite 45 probado**. El sistema necesita Python 3.11+, Git, Curl, Podman rootless y
GTK3/WebKitGTK 4.1; esos componentes estaban disponibles en el equipo de prueba. No se instalan paquetes del sistema
ni se cambian permisos USB automáticamente. Otras distribuciones pueden necesitar dependencias adicionales.

En desarrollo: [interfaz online mundial](docs/ONLINE.md), con directorio de salas, cola Ranked persistente y
clasificación global de temporada. Cada sala y carrera admite hasta seis pilotos; ese límite no afecta al directorio
ni al ranking. Todavía falta conectar el servicio y las carreras; no está en el AppImage público anterior.

## Qué funciona y qué se probó

- Compilación nativa de **Gran Turismo 4 NTSC-U, SCUS-97328, con el CORE de v2.00**.
- Launcher, dirección, acelerador, freno y Force Feedback real con G29 en el equipo Bazzite indicado.
- Cambio directo en H, embrague manual gradual, respuesta al acelerador, indicador de marcha y una repetición nueva,
  comprobados con G29 y Mazda RX-7. Se configuran en **Wheel** y permanecen desactivados por defecto.
- Parche del [PR #250 de Ian Bertolucci](https://github.com/moesuito/gt4-staticrecomp/pull/250): elimina alarmas IOP
  canceladas que se acumulaban y podían encarecer el trabajo del procesador IOP.
- SDL local con inicialización correcta de los ejes del G29 y corrección de fuerzas continuas.
- Perfiles y partidas separados de una instalación anterior de Windows/Proton.

La comparación física de rendimiento fue corta: aproximadamente tres carreras en la base y una sesión satisfactoria con la versión
corregida. Se registraron 8 min 36 s y 7 min 41 s de intervalos, respectivamente. **No se completó la comparación de
30 minutos y cinco carreras por versión**, ni se reprodujo la caída progresiva en la base Linux. No se presenta como
una solución del lag prolongado ya certificada. Los resultados y sus límites están en [TESTING](docs/TESTING.md).

Otras distribuciones, GPU y volantes no están validados aquí. Spec II, versiones PAL y otras revisiones quedan fuera
de esta receta. El ejecutable Spec II que contiene el AppImage de referencia no está reconstruido ni corregido.

## Requisitos

1. **Linux x86-64**, controlador Vulkan de la GPU y sesión gráfica funcional. El equipo probado usa Bazzite 45,
   glibc 2.44 y NVIDIA; no se establece una versión mínima universal de glibc para otras distribuciones.
2. **Tu propia ISO compatible de Gran Turismo 4**. La extracción verifica el tamaño y SHA-256 de `CORE.GT4`; una ISO de
   otra edición no sirve solo por cambiarle el nombre. No se ofrecen enlaces a juegos, BIOS ni partidas.
3. **Python 3.11 o posterior**, soporte `venv`/`pip`, Git, Curl y Podman con contenedores rootless habilitados.
4. **GTK3 y WebKitGTK 4.1 instalados en el host** para el launcher. En el Bazzite probado estaban disponibles `gtk3`
   y `webkit2gtk4.1`. El Vulkan loader, audio y controladores también vienen del host.
5. Internet para descargar las fuentes, `pycdlib==1.20.0`, el SDK y el AppImage público de referencia.
6. Espacio para el SDK (aproximadamente 6,6 GiB descomprimido), fuentes y compilados, además de la ISO. Esta receta
   enlaza la ISO donde la guardas; no duplica sus aproximadamente 5,3 GB.

La compilación usa un **Steam Runtime 4 SDK fijado por digest**, Clang/GCC, CMake y Ninja dentro de Podman. No instala
paquetes del sistema ni modifica permisos USB. Antes de empezar, esas herramientas y permisos deben estar disponibles.
En el equipo probado también estaba instalado `oversteer-udev`; el acceso al G29 puede depender de las reglas de tu
propia distribución. No hace falta ejecutar el juego como root.

## Construcción manual desde fuentes (opcional)

<details>
<summary>Mostrar instrucciones avanzadas</summary>

Cierra cualquier GT4Recomp abierto antes de preparar el launcher. Desde una terminal:

```bash
git clone https://github.com/gustavoriveracataldo/GT4-Recomp-Tunning.git
cd GT4-Recomp-Tunning

# Fuentes públicas fijadas, entorno Python privado, SDK y launcher de referencia.
python3 scripts/setup.py

# Compila la SDL con los dos parches G29, solo para este proyecto.
python3 scripts/build_sdl.py --jobs 4

# Extrae tu CORE, recompila EE/VU y construye el juego corregido.
# Sustituye el ejemplo por la ruta real de TU ISO; conserva las comillas.
python3 scripts/build.py --iso "/ruta/a/Gran Turismo 4 (USA) (v2.00).iso" --jobs 4
```

La primera descarga del SDK y la compilación pueden tardar. `--jobs 4` limita los procesos de compilación; puedes
reducirlo si falta memoria. Los resultados quedan en `.work/`, excluido de Git.

Conecta el G29, pon su selector en **PS3** y prepara un perfil nuevo:

```bash
python3 scripts/package.py --g29
./ejecutar.sh --check
./ejecutar.sh
```

`--g29` detecta el GUID de tu volante y crea el mapa nativo de pedales. Si no usas G29, omite esa opción y configura
el dispositivo en el launcher. Si el perfil ya tiene `wheel.toml`, su configuración se conserva: no repitas `--g29`;
modifica lo necesario en la página del volante.

Esta ruta con `package.py` conserva la interfaz rc15 del AppImage de referencia. Para configurar H y embrague manual
en Wheel, usa el AppImage Tuning 0.2 de la descarga principal o construye el launcher Tuning siguiendo [RELEASE](docs/RELEASE.md).

El launcher debe mostrar GT4 preparado. Pulsa **Play**. En la primera partida sin tarjeta importada aparecerán las
pantallas normales de creación/formateo de datos. El launcher y el juego son nativos; no fuerces Proton para ejecutarlos.

### Qué hace la «recompilación»

No recupera el código C++ original de Polyphony Digital. El proceso reconstruye el ELF desde `CORE.GT4`, traduce las
unidades EE y VU a código C++ y las compila para x86-64 antes de ejecutar el juego (**AOT**). Un runtime implementa
servicios del hardware PS2; no se afirma que desaparezca toda emulación ni todos los caminos de interpretación.

Se comprueban el CORE, el ELF reconstruido, las imágenes y tablas VU, las cápsulas del runtime y el inventario de las
unidades generadas. Los nueve shaders antiguos se obtienen del AppImage público verificado, sin depender de un juego
previamente instalado en tu PC. El código del CoreGS actual se compila desde las fuentes.

La receta completa y las versiones están en [BUILD](docs/BUILD.md) y [sources.lock.json](sources.lock.json). Los checksums
no se cambian para aceptar entradas diferentes. El build es **Release sin PGO/LTO**; no equivale a la distribución
optimizada del upstream.

</details>

## Partidas y configuración

El release gráfico conserva su perfil bajo `~/.local/share/gt4-recomp-tunning/profile/data-home/GT4Recomp/`
(o la ubicación equivalente de `XDG_DATA_HOME`). El runtime corregido se prepara bajo su carpeta `data/tuning-build/`.

En la construcción manual, cada variante usa este perfil persistente:

```text
.work/profiles/fixed/data-home/GT4Recomp/
  user/                         ajustes y partidas exportadas por el launcher
  data/games/gt4/prepared/       CORE, ELF y recibo de la ISO
  data/games/gt4/runtime/        tarjeta PS2 de trabajo
```

Cerrar y abrir `./ejecutar.sh` conserva ese perfil. La ISO debe permanecer en la ruta usada para compilar. Las partidas
y los accesos de una instalación anterior en Steam/Proton no se sustituyen.

Para importar una **tarjeta raw PS2 válida que ya sea tuya**, solo al crear un perfil nuevo:

```bash
python3 scripts/package.py --g29 --import-card "/ruta/a/mi/card.ps2"
```

Se aceptan tarjetas de 8 MiB con o sin bytes ECC (8.388.608 o 8.650.752 bytes). La opción copia el archivo y no escribe
en el original. El tamaño correcto por sí solo no garantiza que la tarjeta sea válida. Para un perfil existente,
usa la importación de la página **Saves** del launcher. Conserva una copia propia antes de importar.

## Volante y FFB

El G29 nativo probado expone estos ejes:

| Control | Fuente | Modo |
|---|---|---|
| Dirección | `axis:0` | 900 grados |
| Embrague | `axis:1` | Invertido |
| Acelerador | `axis:2` | Invertido |
| Freno | `axis:3` | Invertido |

El Driving Force Pro virtual no aporta un canal de embrague manual. Tuning 0.2 añade selección directa en H
y un mod de embrague progresivo que usa el eje calibrado del pedal. Ambos se configuran en **Wheel** y permanecen
desactivados por defecto; H conserva el embrague automático mientras no se active **Manual clutch**.
El release 1.3.0-T0.2 incluye esos mods experimentales. Consulta [H_SHIFTER](docs/H_SHIFTER.md) y [CLUTCH](docs/CLUTCH.md)
para requisitos, límites y pruebas con launcher y runtime compatibles juntos.

El FFB se mantiene activado. Comprueba fuerzas en curvas y pianos: notar solo el muelle de centrado no demuestra que
las fuerzas del juego funcionen. La biblioteca corregida se carga desde el paquete local, sin reemplazar la SDL del
sistema. Si no aparece el volante, comprueba conexión, modo PS3 y permisos de acceso a los dispositivos de entrada.

## Uso desde Steam

Con el release, puedes añadir el **AppImage como juego externo** y dejar desactivada la compatibilidad forzada con
Proton. Si Steam apunta al AppImage, conserva ese archivo en la misma ubicación; el acceso del menú de aplicaciones
usa la copia persistente del launcher y no depende de la descarga.

Con la construcción manual, puedes crear un acceso **nuevo** al archivo `ejecutar.sh`, con el directorio del repositorio como carpeta de inicio,
y dejar desactivada la compatibilidad forzada con Proton. El script debe conservar permiso de ejecución.
Un acceso anterior que apunte a `gt4.exe` seguirá usando la versión Windows: publicar este repositorio o compilarlo
no modifica ese acceso. Esta receta no edita automáticamente los accesos de Steam.

## Errores frecuentes y nuevas compilaciones

- **`CORE.GT4` no coincide:** la ISO no contiene el CORE compatible, está dañada o pertenece a otra revisión. No cambies
  los hashes para saltarte el control.
- **Faltan GTK/WebKit o símbolos:** ejecuta `./ejecutar.sh --check`. Necesitas el conjunto GTK3/WebKitGTK 4.1 de tu host;
  no crees enlaces falsos entre versiones de `libjpeg`, `libjxl` u otras bibliotecas.
- **Hay un GT4Recomp abierto:** ciérralo normalmente antes de construir el paquete o abrir otra variante.
- **Una etapa quedó incompleta:** no se borran resultados ni partidas automáticamente. Usa un directorio nuevo dentro
  de `.work/` y repite todas las etapas con `GT4_TUNING_WORK_DIR`, por ejemplo:

  ```bash
  export GT4_TUNING_WORK_DIR="$PWD/.work/segundo-intento"
  # Repetir setup.py, build_sdl.py, build.py y package.py; ejecutar.sh usa la misma variable.
  ```

- **La salida no coincide con la resolución del launcher:** el backend Linux de monitores de esta base no aplica
  todos los controles de salida. En el equipo probado se usó pantalla completa 2560×1440 y escala interna 3×. La
  resolución interna no es necesariamente la de presentación.

No muevas `.work/` después de prepararla: los recibos registran rutas absolutas locales. Si necesitas otra ubicación,
elige `--work-dir` o `GT4_TUNING_WORK_DIR` antes de ejecutar las etapas.

## Pruebas y contribuciones

Las pruebas de la automatización no necesitan ISO, GPU ni G29:

```bash
python3 -m unittest discover -s tests -v
```

Con las fuentes preparadas, las 17 pruebas del arreglo IOP se ejecutan así. Estas pruebas opcionales necesitan también
CMake y un compilador C++20 en el host; si faltan, algunas se omiten. Ese requisito es de las pruebas, no del build en SDK.
El ejemplo usa `.work/` por defecto; ajusta el `cd` si elegiste otro directorio de trabajo.

```bash
cd .work/sources/gt4
private/tooling-venv/bin/python -m unittest \
  tests.python.test_iop_alarm tests.python.test_iop_alarm_behavior tests.python.test_iop_alarm_cmake -v
```

No se publica código generado, ejecutables del juego, ISO, CORE/ELF, tarjetas, logs ni perfiles personales. El SDK y
el AppImage de referencia se descargan localmente; no se redistribuyen aquí. Usa [TESTING](docs/TESTING.md) para conocer
los resultados reales, incluidos los fallos de portabilidad de la suite Python completa.

## Créditos y licencias

GT4Recomp: João Alano y colaboradores; port Linux: escarneiro; arreglo IOP: Ian Bertolucci, PR #250. Runtime donante:
[ps2-web-recomp](https://github.com/snuri00/ps2-web-recomp). SDL para G29: [s8n/SDL-g29](https://github.com/s8n/SDL-g29).

La automatización original de este repositorio usa MIT. El código y los parches de terceros conservan sus licencias;
consulta [THIRD_PARTY](THIRD_PARTY.md) y [LICENSES](LICENSES). Gran Turismo 4 y sus marcas pertenecen a sus titulares.
Este es un proyecto de aficionados sin afiliación con Sony ni Polyphony Digital.
