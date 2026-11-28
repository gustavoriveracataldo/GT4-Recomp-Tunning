# Release del launcher nativo

El AppImage abre el launcher original de GT4Recomp. El parche de integración agrega la preparación del programa local
al flujo existente de selección/verificación de ISO, antes de la comprobación gráfica. No se entrega otro asistente.

La identidad de esta versión de desarrollo es **1.3.0-T0.2**, donde T0.2 identifica Tuning 0.2. Su portada muestra
las novedades en inglés y los créditos «Made by Moesuito · Modified by Guzz», sin botón de donaciones.
Cargo y Tauri conservan la base numérica 1.3.0 para la compatibilidad interna upstream. La portada, About y los
paquetes usan la identidad Tuning completa. `VERSION` determina el nombre del paquete; el empaquetador comprueba
que el launcher compilado contiene esa misma identidad antes de generar los archivos.

## Flujo del usuario

1. Permitir la ejecución del AppImage desde el gestor de archivos y abrirlo.
2. Usar Install y elegir una ISO compatible.
3. Esperar mientras la pantalla de instalación prepara el programa.
4. Usar Play después de completar también la comprobación CoreGS 2.

El primer inicio copia el launcher y la receta a una ubicación persistente del usuario y crea un acceso de aplicaciones.
Los datos quedan bajo `~/.local/share/gt4-recomp-tunning/` o la ubicación equivalente de `XDG_DATA_HOME`. El programa
preparado, la ISO enlazada, las partidas y las preferencias sobreviven al cierre del AppImage.

`launcher_bootstrap.py` conserva el aislamiento XDG y activa únicamente para este proceso `GT4_TUNING_BUILDER`.
El launcher normal, sin esa variable, conserva su comportamiento upstream. `launcher_build.py` recibe la ISO y el raíz
de datos del launcher; prepara fuentes, SDL y juego en un intento independiente. No crea un segundo launcher ni copia
perfiles. Devuelve un directorio de juego persistente; Tauri lo usa para comprobar CoreGS y, si todo pasa, lo guarda en
la configuración existente. Tener una ISO extraída ya no basta para mostrar Finish o habilitar Play en este modo.

La cancelación viaja por stdin y el helper detiene solo sus propios procesos y contenedores. Si se cierra inesperadamente
el padre, el EOF también solicita cancelación. Una etapa fallida no sustituye un runtime anterior ni borra partidas.
Los reintentos usan un árbol nuevo. El runtime terminado se valida por hashes y puede reutilizarse sin compilar de nuevo.

## Construcción para mantenedores

Se necesita Podman rootless y `mksquashfs`. La construcción del launcher no necesita ISO, CORE, ELF ni código de juego.

```bash
# Usar un árbol nuevo si el lock de fuentes cambió desde una instalación anterior.
python3 scripts/setup.py --work-dir .work/release-sources
python3 scripts/build_launcher.py --work-dir .work/release-sources --jobs 4
python3 scripts/make_launcher_release.py \
  --launcher .work/release-sources/maintainer/target/release/GT4Recomp
```

El Containerfile instala las dependencias de desarrollo GTK3/WebKitGTK y Rust 1.92.0 dentro de un contenedor, sin
modificar el host. El archivo de Rust se comprueba por SHA-256. Cargo usa el lock del upstream; los recibos conservan
la procedencia del binario. Las rutas de construcción se remapean a nombres genéricos dentro del ejecutable.

El empaquetador usa el runtime oficial de AppImage fijado en `installer/runtime.lock.json`, comprobando su SHA y aviso
de licencia. Produce el AppImage, una alternativa `.tar.gz` y `SHA256SUMS` bajo `dist/`. Incluye un índice de recursos
fuente y del launcher genérico; no toma `.work`, clones personales ni el juego compilado. El empaquetador también rechaza
un ejecutable que no corresponda al launcher con la integración esperada.

Antes de publicar, revisar el inventario del SquashFS: no debe contener `game/gt4`, `gt4-spec2`, ISO, CORE, ELF,
fuentes traducidas, tarjetas o perfiles. El launcher GUI sí es un binario permitido: su código procede del proyecto
abierto del launcher; el programa con código del juego se construye en el equipo de cada usuario.
