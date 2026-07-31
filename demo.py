'''
Sample script. Monitors character data for 30 seconds. Every time the Pulse updates, reprint the number of kills.
'''

from pyzpulse import Pulse
from pyzpulse.schema import DefaultSchema

p = Pulse()

@p.on_update
def dump(p: Pulse[DefaultSchema]):
    print(p.data.info.zombieKills)

p.heartbeat.join(30)