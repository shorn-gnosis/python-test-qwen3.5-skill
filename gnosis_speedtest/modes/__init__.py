"""Test modes for Gnosis VPN Speed Tester."""

from .locations import cmd_locations
from .repeated import cmd_repeated
from .ramp import cmd_ramp
from .gap import cmd_gap

__all__ = [
    "cmd_locations",
    "cmd_repeated",
    "cmd_ramp",
    "cmd_gap",
]
