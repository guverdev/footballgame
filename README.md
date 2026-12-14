# ⚽ FootballGame

Juego de fútbol 3D con partidos contra la inteligencia artificial, penales, repeticiones, narración y cambios de clima. Incluye demostraciones del penal de Baggio de 1994, un gol de penal con estadísticas y la transición de sol a lluvia.

[Ejecutar](#inicio-rápido) · [Instalar](#instalación-por-sistema) · [Modos de juego](#menú-del-juego) · [Capturas](#capturas-del-juego) · [Ayuda](#si-no-inicia)

![Menú principal de FootballGame con las opciones de partido, controles, ajustes y demostraciones](docs/images/menu-principal.png)

**Todo desde el menú principal.** Inicia un partido, consulta los controles o elige una demostración automática de penal, Baggio 1994 o cambio de clima.

## Inicio rápido

Si ya compilaste el juego, ejecuta desde la carpeta del proyecto:

```bash
bash jugar.sh
```

El script inicia `build/gameplayfootball` desde `build/`, donde debe encontrar las carpetas `media/` y `databases/`. No basta con copiar únicamente el ejecutable.

**¿Es la primera vez?** Sigue la instalación de tu sistema. En Windows, utiliza la terminal de Ubuntu de WSL 2.

## Instalación por sistema

| Sistema | Método | Estado |
| --- | --- | --- |
| [Arch Linux / CachyOS](#arch-linux--cachyos) | Compilación local | Compilación y arranque comprobados |
| [Windows](#windows-con-wsl-2) | Ubuntu en WSL 2 | Pendiente de comprobar |
| [macOS](#macos) | Compilación con Homebrew | Pendiente de comprobar |

Necesitas una sesión gráfica y soporte OpenGL. Cada sistema debe compilar su propio ejecutable.

## Arch Linux / CachyOS

### 1. Instalar las dependencias

```bash
sudo pacman -S --needed base-devel git cmake mesa libglvnd \
  sdl2-compat sdl2_image sdl2_ttf sdl2_gfx openal boost boost-libs sqlite
```

### 2. Descargar el proyecto

Si ya tienes el repositorio, entra en su carpeta y omite la descarga.

```bash
git clone https://github.com/guverdev/footballgame.git
cd footballgame
```

### 3. Compilar y ejecutar

Desde la raíz del repositorio:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build build --parallel 4
cp -R data/. build/
bash jugar.sh
```

## Windows con WSL 2

Esta guía utiliza el entorno Linux de WSL 2, **no un ejecutable nativo de Windows**. El funcionamiento del juego en este entorno aún no está comprobado.

### 1. Preparar WSL

En PowerShell como administrador:

```powershell
wsl --install -d Ubuntu
```

Reinicia si se solicita. Abre **Ubuntu** y completa la creación de tu usuario. Necesitas WSL 2 con soporte para aplicaciones gráficas (WSLg) y los controladores gráficos actualizados; consulta los [requisitos de Microsoft](https://learn.microsoft.com/windows/wsl/tutorials/gui-apps).

### 2. Instalar las dependencias

Ejecuta lo siguiente **dentro de Ubuntu**, no en PowerShell:

```bash
sudo apt update
sudo apt install git cmake build-essential libgl1-mesa-dev \
  libsdl2-dev libsdl2-image-dev libsdl2-ttf-dev libsdl2-gfx-dev \
  libopenal-dev libboost-all-dev libsqlite3-dev
```

### 3. Descargar, compilar y ejecutar

En la terminal de Ubuntu:

```bash
cd ~
git clone https://github.com/guverdev/footballgame.git
cd footballgame
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build build --parallel 4
cp -R data/. build/
bash jugar.sh
```

## macOS

La compilación y ejecución de esta versión no se han comprobado en macOS. Los siguientes pasos son una guía de compilación, no una garantía de compatibilidad.

### 1. Preparar las herramientas

Instala [Homebrew](https://brew.sh/) si aún no lo tienes. En Terminal, instala las herramientas de desarrollo y las dependencias:

```bash
xcode-select --install
```

Espera a que termine la instalación antes de continuar:

```bash
brew install git cmake sdl2 sdl2_image sdl2_ttf sdl2_gfx boost openal-soft sqlite
```

### 2. Descargar, compilar y ejecutar

```bash
git clone https://github.com/guverdev/footballgame.git
cd footballgame
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DCMAKE_PREFIX_PATH="$(brew --prefix);$(brew --prefix openal-soft);$(brew --prefix sqlite)"
cmake --build build --parallel 4
cp -R data/. build/
bash jugar.sh
```

## Menú del juego

| Opción | Qué permite hacer |
| --- | --- |
| **Jugar partido** | Configurar e iniciar un partido. |
| **Controles** | Consultar las teclas del juego. |
| **Ajustes** | Configurar las opciones disponibles. |
| **Gol Benchips** | Ver un penal automático con estadísticas y repetición. |
| **Baggio 1994** | Ver una recreación guionada del penal fallado. |
| **De sol a lluvia** | Ver una transición meteorológica en una demostración automática. |

Las tres demostraciones utilizan jugadores controlados por la inteligencia artificial.

## Capturas del juego

### Preparación del penal

![Vista detrás de Baggio, con el portero frente al balón y un anuncio de penal presentado por Pragmatic y Holistec](docs/images/preparacion-penal.png)

La cámara se coloca detrás del ejecutante antes del disparo. La presentación del penal muestra a **Pragmatic y Holistec**, junto con el marcador patrocinado por **PJG System** y las tribunas del estadio.

### Gol y estadísticas

![Gol de penal de Italia ante Perú con el anuncio de PJG System y el panel Benchips de estadísticas](docs/images/gol-estadisticas.png)

Tras la conversión, el marcador muestra **Italia 1–0 Perú**. El panel **Benchips** detalla el ejecutante, la velocidad, la colocación, el tiempo al arco y los penales anotados. El aviso inferior indica que se está grabando la repetición; no confirma que el video ya se haya exportado o compartido.

## Si no inicia

- **No existe el ejecutable:** revisa que la compilación haya terminado sin errores.
- **Faltan recursos:** desde la raíz, ejecuta `cp -R data/. build/` y vuelve a abrir con `bash jugar.sh`.
- **CMake no encuentra una biblioteca:** revisa las dependencias de tu sistema y repite la configuración.
- **La compilación consume demasiada memoria:** utiliza `--parallel 2` o `--parallel 1`.
- **No aparece la ventana:** revisa la salida de la terminal y el soporte gráfico del sistema. En Windows, comprueba también WSLg.
