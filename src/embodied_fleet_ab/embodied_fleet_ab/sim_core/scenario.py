from .models import Robot, Station
from .sim import FleetSim

def make_sim() -> FleetSim:
    robots = [
        Robot(1, 0.0, 0.0),
        Robot(2, 0.0, 2.0),
        Robot(3, 0.0, 4.0),
        Robot(4, 0.0, 6.0),
        Robot(5, 0.0, 8.0),
    ]
    stations = [
        Station('A', 10.0, 0.0),
        Station('B', 10.0, 10.0),
        Station('C', 0.0, 10.0),
        Station('D', 10.0, 5.0),
    ]
    return FleetSim(robots, stations, dt=0.1)