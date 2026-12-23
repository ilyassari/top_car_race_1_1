#!/usr/bin/env python3
import os
import sys

# Add AppDir to path so assets can be found relative to the bundle
APPDIR = os.environ.get("APPDIR", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.join(APPDIR, "usr", "share"))

sys.path.insert(0, os.path.join(APPDIR, "usr", "share"))

import pygame
pygame.init()

from main import main

main()
