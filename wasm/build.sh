#!/bin/bash
# HTML5 build of Gameplay Football (WebAssembly, WebGL 2, pthreads).
# Needs emsdk in ~/emsdk (./emsdk install latest && ./emsdk activate latest).
# Usage: wasm/build.sh [jobs]      Output: wasm/dist/ (index.html + gameplayfootball.js/.wasm/.data)
# The page needs the headers Cross-Origin-Opener-Policy: same-origin and
# Cross-Origin-Embedder-Policy: require-corp (threads use SharedArrayBuffer); wasm/serve.py sends them.
set -e
cd "$(dirname "$0")/.."
source ~/emsdk/emsdk_env.sh > /dev/null 2>&1
JOBS="${1:-8}"

# what the game reads at run time, as the browser sees it at /
mkdir -p wasm/fs wasm/out wasm/dist
rsync -a --delete data/ wasm/fs/

cd wasm/out
[ -f Makefile ] || emcmake cmake ../.. -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5
emmake make -j"$JOBS" gameplayfootball
cd ../..

# hard links: the 86 MB data file exists once on disk
ln -f wasm/out/gameplayfootball.js wasm/out/gameplayfootball.wasm wasm/out/gameplayfootball.data wasm/dist/
[ -f wasm/out/gameplayfootball.worker.js ] && cp wasm/out/gameplayfootball.worker.js wasm/dist/
cp wasm/shell.html wasm/dist/index.html
ls -la wasm/dist
