# Construcción reproducible para Linux

Esta receta reconstruye GT4 NTSC-U con el CORE v2.00. No necesita la biblioteca privada `ps2game.lib` de Windows;
esa biblioteca no se obtiene de un EXE distribuido. Tampoco hace decompilación al código fuente original del juego.

Para el AppImage con la instalación integrada en el launcher original, consulta también [RELEASE](RELEASE.md).
La receta manual de este documento sigue disponible para desarrolladores.
La receta también deriva ocho inserciones AOT en seis unidades para el cambio en H, sus repeticiones,
el embrague manual y su indicador de marcha, manteniendo intacto el inventario original de unidades. Los parches cuarto a séptimo de
`sources.lock.json` contienen esos mods. Sus límites se describen en [H_SHIFTER](H_SHIFTER.md) y [CLUTCH](CLUTCH.md);
están incluidos en el release 1.3.0-T0.2 y se activan de forma opcional en Wheel.
Los parches posteriores 0010–0013 amplían las entradas de licencias/Arcade y el embrague 4WD del R34, Celica ST165 y Peugeot 205 Turbo 16.
Están en las ramas de desarrollo; el AppImage público T0.2 anterior no los incorpora.

## Fuentes fijadas

`sources.lock.json` es la autoridad para las URL, revisiones y hashes. Identidades de esta receta:

| Componente | Identidad |
|---|---|
| Port Linux rc15 | `escarneiro/gt4-staticrecomp`, `13412ccbc769af4a15ec00e9ea004b30b735983b` |
| Arreglo IOP original | Ian Bertolucci, PR #250, `a7e6ff604abf361b7bca1d8f89c4558b405135ff` |
| Donante | `snuri00/ps2-web-recomp`, `1b4808793a12c45125262fd2d5f50a9ec9f7c020` |
| Vulkan-Headers | `8864cdc896bbc2a9b6eb36b3218fc9ef57908d77` |
| SDL-G29 | `s8n/SDL-g29`, `1a2d8032c891a2eaa523c0666fd15ff04e81c932` |
| AppImage de referencia | Linux rc15, SHA-256 `a48602c0cf6cc33a40dd686affd59a9a29ae86ce4e01352fa055e5321f7d8b96` |
| SDK Steam Runtime 4 | Imagen y digest completos en `sources.lock.json` |

El donante se obtiene con `core.autocrlf=true` porque sus 38 pines se tomaron con representación CRLF. No se modifican
los hashes para aceptar un checkout LF. Los parches de GT4 y SDL se verifican antes de aplicarlos; el índice Git incluye
los archivos nuevos de los parches y permite detectar cambios posteriores.

## Etapas

1. `scripts/setup.py` obtiene las revisiones públicas, aplica los parches locales, crea un venv con `pycdlib==1.20.0`,
   descarga el SDK y verifica/extrae el AppImage sin FUSE. La extracción completa queda inventariada.
2. `scripts/build_sdl.py` compila SDL3 de 64 bits con los dos parches de `patches/sdl/`. Comprueba que los drivers de
   joystick/hápticos G29 y los backends Wayland/X11 estén realmente compilados. Conserva licencia y procedencia.
3. `scripts/build.py` lee `/CORE.GT4;1` desde la ISO del usuario, verifica su tamaño/hash y llama al productor público
   para reconstruir el ELF fijado. `prepare --core` es el procedimiento publicado del port Linux: no se altera la
   política del productor ni se declara que cualquier ISO sea la imagen cualificada completa.
4. Compila `eerecomp` y `gt4_vu_recomp` en el SDK. Las herramientas generadas se ejecutan en el host Linux probado para
   producir las unidades de juego; por ello el host también debe ser compatible con sus bibliotecas del SDK.
5. Ejecuta `scripts/linux/v200-inputs.sh tuning`, que deriva y comprueba los siguientes trece directorios:

   ```text
   tuning-vu1-image                 tuning-vu1-gen
   tuning-vu0-image                 tuning-vu0-gen
   tuning-frame-cost-runtime        tuning-port-hw
   tuning-frameskip-guard-runtime    tuning-usb-runtime
   tuning-memcard-runtime           tuning-spu2-runtime
   tuning-ipu-fast-runtime          tuning-aspect
   tuning-release-units
   ```

   Después, `scripts/hshifter_units.py` deriva `private/tuning-hshifter-units` desde las unidades verificadas y guarda
   su recibo. Sus ocho inserciones en seis unidades habilitan H, embrague manual, repeticiones e indicador de marcha.
   CMake comprueba esa derivación mediante `GT4_LINUX_HSHIFTER_UNITS`; las unidades originales permanecen intactas.

6. Copia los nueve shaders antiguos desde el AppImage público verificado y los comprueba contra los pines slice114.
   No toma archivos de una instalación particular. Como alternativa de investigación, el productor público
   `tools/wgsl_spirv` permite generarlos desde `runtime/src/gs/gpu/gs.wgsl` del donante, usando Cargo con `--locked`;
   esa alternativa no es un requisito de la receta automatizada y debe seguir pasando los mismos pines.
7. Genera la cápsula IOP corregida y configura el juego con todos los inputs. Vulkan-Headers se monta de solo lectura
   en `/opt/gt4-vulkan-headers`; no sustituye el Vulkan loader ni el driver del host.
8. Comprueba `compile_commands.json`: debe contener exactamente una compilación de `tuning-iop-alarm/libs.cpp` y
   ninguna del original. Compila `gt4_linux_window` en Release, sin PGO ni LTO.
9. `scripts/package.py` copia la interfaz del AppImage a un AppDir privado y sustituye el GT4 v2.00 y su SDL. Crea un
   perfil independiente con un recibo schema 3 y configuración schema 9. No copia partidas de nadie por defecto.
   Esa interfaz es la referencia rc15; los ajustes H y embrague en Wheel requieren el launcher Tuning del release
   o su construcción descrita en [RELEASE](RELEASE.md).
10. `scripts/launch.py` verifica el inventario del paquete y la ISO enlazada. Usa GTK/WebKit del host; al iniciar el
    juego, el launcher antepone `game/lib` y carga la SDL local. Los logs de ejecución permanecen dentro de `.work/`.

## Contenedor

Las compilaciones se ejecutan con Podman rootless, sin red, sin modo privilegiado y con el directorio de trabajo
montado en la misma ruta absoluta. `--security-opt=label=disable` se aplica al contenedor para acceder al árbol de
compilación en Bazzite; no cambia políticas ni permisos del sistema. Los productores Python se ejecutan en el venv
privado del host. Las descargas solo pertenecen a `setup.py`.

No se instalan paquetes host. El launcher necesita GTK3/WebKitGTK 4.1 y los drivers de Vulkan/audio disponibles en la
sesión del usuario. La adaptación de GTK se comprobó en Bazzite; no garantiza portabilidad a cualquier distribución.

## Resultados locales

```text
.work/artifacts/fixed/gt4_linux_window
.work/artifacts/fixed/SHA256SUMS
.work/artifacts/fixed/build-receipt.json
.work/runtime/libSDL3.so.0
.work/runtime/provenance.json
.work/launchers/fixed.AppDir/
.work/installations/fixed.json
.work/profiles/fixed/
```

Los recibos identifican fuentes, herramientas, ISO, CORE/ELF, shaders, binario y SDL. Rutas, timestamps y compiladores
pueden cambiar el SHA del ejecutable entre máquinas. La receta comprueba inputs/selección de fuentes; no promete un
hash universal del binario ni una distribución Linux cualificada para cualquier hardware.

Una etapa de generación completa puede reutilizarse solo cuando coinciden sus entradas e inventario. Si queda una
etapa parcial o alterada, el script se detiene sin borrar nada. Para repetir desde cero, elige otro subdirectorio bajo
`.work/` mediante `GT4_TUNING_WORK_DIR` y ejecuta todas las etapas de nuevo. Conserva aparte cualquier partida.

## Base de control

Para construir el mismo Linux sin aplicar la cápsula IOP al enlace, después de la compilación normal:

```bash
python3 scripts/build.py --iso "/ruta/a/mi/GT4.iso" --variant baseline --jobs 4
python3 scripts/package.py --variant baseline --g29
./ejecutar.sh --variant baseline
```

La fuente contiene el parche disponible en ambos casos, pero solo la variante `fixed` selecciona su cápsula. La base
compila el `libs.cpp` original del donante. Ambos usan la misma SDL corregida y perfiles separados. No compares Windows
rc16 frente a Linux rc15 como si la única diferencia fuera el arreglo IOP.

## Windows y Spec II

La investigación inicial revisó rc16 de Windows, pero faltaban la biblioteca AOT privada cualificada y un entorno de
compilación Windows. Este repositorio publica la ruta Linux reproducible. No publica `ps2game.lib`, ejecutables rc16
modificados ni datos privados del juego. Spec II y sus inputs no son parte de esta receta.
