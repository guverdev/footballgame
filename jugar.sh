#!/bin/bash
# Launch Gameplay Football from its build folder (needs media/ and databases/ next to the binary).
cd "$(dirname "$0")/build" && exec ./gameplayfootball "$@"
