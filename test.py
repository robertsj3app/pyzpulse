from pyzpulse import Pulse
import time 


p = Pulse()

while True:
    print(p.data.needs)
    time.sleep(1)