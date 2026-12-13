
# ⚽ FootballGameV2

![Platform](https://img.shields.io/badge/Platform-Linux-FCC624?logo=linux&logoColor=black)
![Language](https://img.shields.io/badge/Language-C++-00599C?logo=cplusplus&logoColor=white)
![CMake](https://img.shields.io/badge/Build-CMake-064F8C?logo=cmake)
![OpenGL](https://img.shields.io/badge/Graphics-OpenGL-5586A4?logo=opengl)
![Status](https://img.shields.io/badge/Status-In%20Development-orange)
![Developer](https://img.shields.io/badge/Developer-guverdev-181717?logo=github)

## 📖 About the Project

**FootballGame** is an open-source 3D football game based on
the original Gameplay Football project.

The project focuses on modernizing and extending an existing
football game engine, improving gameplay mechanics, graphics,
performance, and compatibility with modern Linux distributions.

Developed as part of a hackathon project, FootballGame aims
to provide an enjoyable and extensible football simulation
experience while exploring game development with C++.

## 🎯 Project Objectives

- Modernize the existing football game engine.
- Improve gameplay mechanics and player interactions.
- Optimize graphics rendering and performance.
- Improve compatibility with modern Linux distributions.
- Enhance the user interface and gaming experience.
- Explore artificial intelligence for football simulation.
- Maintain a modular and extensible codebase.

## 🛠️ Technology Stack

| Technology | Purpose |
|------------|---------|
| C++ | Core game engine |
| CMake | Build system |
| OpenGL | 3D graphics rendering |
| SDL2 | Window management and input |
| SDL2 Image | Image processing |
| SDL2 TTF | Font rendering |
| SDL2 GFX | Graphics utilities |
| OpenAL | Audio engine |
| Boost | C++ utilities |
| SQLite | Local data management |
| Git | Version control |

## 🐧 Building on Linux

Linux is the primary development platform for FootballGame.

### Prerequisites

Make sure your system has the required development tools
and libraries installed.

### Arch Linux / CachyOS

Install the main dependencies:

```bash
sudo pacman -S --needed base-devel git cmake \
sdl2-compat sdl2_image sdl2_ttf sdl2_gfx \
openal boost boost-libs mesa libglvnd \
mesa-utils sqlite
```

Additional legacy dependencies may be required depending
on the game engine configuration and system environment.

### Ubuntu / Debian

Install the required dependencies:

```bash
sudo apt update

sudo apt install git cmake build-essential \
libgl1-mesa-dev libsdl2-dev \
libsdl2-image-dev libsdl2-ttf-dev \
libsdl2-gfx-dev libopenal-dev \
libboost-all-dev libdirectfb-dev \
libst-dev mesa-utils xvfb x11vnc \
libsqlite3-dev
```

## 📥 Installation

### 1. Clone the repository

```bash
git clone https://github.com/guverdev/footballgame.git
cd footballgame
```

Alternatively, using SSH:

```bash
git clone git@github.com:guverdev/footballgame.git
cd footballgame
```

### 2. Prepare the build directory

```bash
mkdir -p build
cp -R data/. build/
```

### 3. Configure the project

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
```

### 4. Compile the game

```bash
cmake --build build --parallel
```

### 5. Run FootballGame

```bash
cd build
./gameplayfootball
```

Enjoy the game!

## 📂 Project Structure

```text
footballgame/
├── CMakeModules/       # Custom CMake modules
├── data/               # Game assets and resources
├── src/                # Game engine source code
├── tools/              # Development utilities
├── build/              # Generated build files
├── CMakeLists.txt      # Main build configuration
├── sources.cmake       # Source file configuration
├── .gitignore          # Git ignore rules
├── LICENSE             # Project license
└── README.md           # Project documentation
```

## 💻 Development

To compile the project in Debug mode:

```bash
cmake -S . -B build-debug -DCMAKE_BUILD_TYPE=Debug
cmake --build build-debug --parallel
cp -R data/. build-debug/
```

Run the Debug version:

```bash
cd build-debug
./gameplayfootball
```

## 🚀 Roadmap

- [ ] Modernize the game engine.
- [ ] Improve Linux compatibility.
- [ ] Optimize CPU and GPU performance.
- [ ] Redesign the main menu.
- [ ] Improve player animations.
- [ ] Enhance ball physics.
- [ ] Improve football AI.
- [ ] Improve keyboard and controller support.
- [ ] Add new teams and stadiums.
- [ ] Implement additional game modes.
- [ ] Improve audio and visual effects.
- [ ] Create distributable Linux packages.

## 🖥️ Platform Support

| Platform | Status |
|----------|--------|
| Linux | Primary development platform |
| Arch Linux / CachyOS | Development target |
| Ubuntu / Debian | Intended compatibility |
| Windows | Future consideration |
| macOS | Future consideration |

## 🤝 Contributing

Contributions, suggestions, and bug reports are welcome.

1. Fork this repository.
2. Create a feature branch.
3. Implement your changes.
4. Commit your changes.
5. Push your branch.
6. Open a pull request.

```bash
git switch -c feature/new-feature

git add .
git commit -m "feat: implement new feature"

git push -u origin feature/new-feature
```

## 🐛 Bug Reports

If you encounter any issues, please open an issue describing:

- Your operating system.
- Hardware specifications.
- Steps to reproduce the problem.
- Expected behavior.
- Actual behavior.
- Relevant error messages or logs.

[Report an issue](https://github.com/guverdev/footballgame/issues)

## 📜 License

This project preserves the licensing terms of its upstream
codebase.

See the [LICENSE](LICENSE) file for more information.

## 🙏 Acknowledgments

FootballGame builds upon the work of the open-source
community and the following projects:

- [Original Gameplay Football](https://github.com/BazkieBumpercar/GameplayFootball)
  — Created by Bastiaan Konings Schuiling.

- [GameplayFootball by vi3itor](https://github.com/vi3itor/GameplayFootball)
  — Community continuation of the original project.

- [Google Research Football](https://github.com/google-research/football)
  — Football simulation and reinforcement learning environment
  developed by Google Research.

Special thanks to the original developers and contributors
who made this project possible.

## 👨‍💻 Developer

**guverdev**

Software Development | Game Development | Artificial Intelligence

- GitHub: [@guverdev](https://github.com/guverdev)
- Repository: [FootballGame](https://github.com/guverdev/footballgame)

---

<p align="center">
  <strong>⚽ Built with passion for football and technology.</strong>
</p>

<p align="center">
  Developed on Linux 🐧
</p>
