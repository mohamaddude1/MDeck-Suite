"""GUI-ready installer core; see core.py for the separation contract."""
from .core import (DISPLAY_NAMES, SCREEN_CONTRACTS, SCREEN_GAPS, SCREENS,
                   STEP_RAIL, InstallerCore, Result, screen_state)

__all__ = ["InstallerCore", "Result", "SCREENS", "SCREEN_CONTRACTS",
           "SCREEN_GAPS", "DISPLAY_NAMES", "STEP_RAIL", "screen_state"]
