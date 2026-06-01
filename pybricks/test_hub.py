from pybricks.hubs import PrimeHub
from pybricks.tools import wait
from usys import stdout

hub = PrimeHub()

while True:
    stdout.buffer.write(b"rdy")
    wait(1000)