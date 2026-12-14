# FootballGame

Juego de fútbol 3D basado en [Gameplay Football](https://github.com/BazkieBumpercar/GameplayFootball), de Bastiaan Konings Schuiling, adaptado para el hackathon con penales, patrocinadores, tifos, narración y una transición de sol a lluvia.

Esta guía describe la compilación y ejecución en **Linux**, donde se comprobó el arranque del juego.

## Si ya está compilado

Desde la carpeta del proyecto:

```bash
bash jugar.sh
```

Se abrirá la ventana del juego. Si no existe `build/gameplayfootball`, sigue los pasos de instalación.

## Instalación y compilación

### 1. Instalar las dependencias

Se necesita un entorno gráfico con soporte OpenGL, un compilador de C++ y las bibliotecas de desarrollo del juego.

**Ubuntu / Debian**

```bash
sudo apt update
sudo apt install git cmake build-essential libgl1-mesa-dev \
  libsdl2-dev libsdl2-image-dev libsdl2-ttf-dev libsdl2-gfx-dev \
  libopenal-dev libboost-all-dev libsqlite3-dev
```

**Arch Linux / CachyOS**

```bash
sudo pacman -S --needed base-devel git cmake mesa libglvnd \
  sdl2-compat sdl2_image sdl2_ttf sdl2_gfx openal boost boost-libs sqlite
```

### 2. Obtener el proyecto

Si ya tienes este repositorio, entra en su carpeta y omite la descarga.

```bash
git clone https://github.com/guverdev/footballgame.git
cd footballgame
```

### 3. Compilar y copiar los recursos

Ejecuta desde la raíz del repositorio:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build build --parallel 4
cp -a data/. build/
```

La compilación genera `build/gameplayfootball`. La copia coloca las imágenes, sonidos, modelos y bases de datos junto al ejecutable.

El parámetro `CMAKE_POLICY_VERSION_MINIMUM=3.5` permite configurar este proyecto antiguo con la versión de CMake utilizada en la prueba local. Pueden aparecer advertencias de compatibilidad; la compilación debe terminar sin errores.

### 4. Ejecutar

Desde la raíz del repositorio:

```bash
bash jugar.sh
```

El script entra en `build/` antes de iniciar el juego para que encuentre sus recursos. También puedes hacerlo manualmente:

```bash
cd build
./gameplayfootball
```

## Qué probar

| Opción del menú | Función |
| --- | --- |
| **Jugar partido** | Configurar e iniciar un partido. |
| **Controles** | Consultar los controles del juego. |
| **Ajustes** | Configurar las opciones disponibles. |
| **Gol Benchips** | Ver una demostración automática de un penal con estadísticas y repetición. |
| **Baggio 1994** | Ver una recreación guionada del penal fallado. |
| **De sol a lluvia** | Ver la transición meteorológica durante una demostración automática. |

Las tres demostraciones se ejecutan con jugadores controlados por la IA.

## Volver a compilar después de cambios

Desde la raíz del repositorio:

```bash
cmake --build build --parallel 4
cp -a data/. build/
bash jugar.sh
```

Si cambian las dependencias o la configuración de compilación, repite también el comando de configuración del paso 3.

## Problemas frecuentes

- **No existe `build/gameplayfootball`:** completa la compilación y revisa el primer error que muestre la terminal.
- **Faltan imágenes, sonidos o bases de datos:** ejecuta `cp -a data/. build/` desde la raíz y abre el juego mediante `bash jugar.sh`.
- **CMake no encuentra una biblioteca:** instala el paquete de desarrollo correspondiente y repite el paso 3.
- **La compilación consume demasiada memoria:** cambia `--parallel 4` por `--parallel 2` o `--parallel 1`.
- **No se abre una ventana:** ejecútalo desde una sesión gráfica y revisa los errores de la terminal.

### Grabación de Gol Benchips

El juego intenta guardar el clip en `~/Movies/GolBenchips/` y genera un archivo `compartir.txt`. Para convertir los cuadros a video necesita `ffmpeg` instalado y disponible en `PATH`. Asegúrate de que exista la carpeta `~/Movies`.

El mensaje de guardado no garantiza que la conversión haya terminado correctamente: comprueba el archivo `gol_benchips.mp4` antes de compartirlo. La publicación del video es manual.
