#!/bin/bash
# Entry point for Top Car Race Flatpak

cd "$FLATPAK_BASE_DIR"/usr/share/org.ilyassari.TopCarRace

exec python3 main.py
