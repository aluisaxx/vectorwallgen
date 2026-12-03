#!/bin/sh
# VectorWallGen launcher inside the Flatpak
export PYTHONPATH="/app/share/vectorwallgen${PYTHONPATH:+:$PYTHONPATH}"
exec python3 /app/share/vectorwallgen/ultimatum_studio.py "$@"
