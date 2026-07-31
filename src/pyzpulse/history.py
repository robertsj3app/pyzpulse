from pyzpulse.pulse import CharacterPulse
import sqlite3
from typing import Self

class History:

    def __init__(self: Self, pulse: CharacterPulse):
        self.pulse = pulse