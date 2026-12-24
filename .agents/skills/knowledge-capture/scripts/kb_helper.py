#!/usr/bin/env python3
"""Backward-compatible entrypoint forwarding to mykb.py."""
import sys
from mykb import main

if __name__ == "__main__":
    sys.exit(main())
