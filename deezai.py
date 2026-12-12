#!/usr/bin/env python3
# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""DeezAI launcher. The code lives in the deezai/ package; run  python deezai.py --help"""
import sys

from deezai.cli import main

if __name__ == "__main__":
    # The built program (DeezAI.exe / DeezAI) opened by double-click has no options:
    # open the dashboard full screen, with no browser header, instead of a one-off check that closes straight away.
    if getattr(sys, "frozen", False) and len(sys.argv) == 1:
        sys.argv += ["--ui", "--window"]
    main()
