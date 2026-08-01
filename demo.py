'''
Sample script. Shows how to register a callback with the Pulse.
Prints a simple message whenever a zombie is killed.
'''

from pyzpulse import Pulse
from pyzpulse.schema import DefaultSchema
from time import sleep
import signal
import sys

p = Pulse()

@p.on_change(DefaultSchema.info.zombieKills)
def celebrate(pulse: Pulse, old: int, new: int):
    print("Yay!")

def handle_interrupt(signum, frame):
    print('\nStopping pulse monitor...')
    sys.exit(0)

signal.signal(signal.SIGINT, handle_interrupt)

try:
    while True:
        sleep(0.25)
except KeyboardInterrupt:
    print('\nStopping pulse monitor...')
    sys.exit(0)