#!/bin/bash
# Copy game data (textures, shaders, models) into the build folder.
cd "$(dirname "$0")/.." && rsync -a data/ build/
