from typing import Iterable,Dict,Optional,Tuple
from .models import Robot, RobotState, Station
import math
class FleetSim:
  """最小 2D 车队仿真：移动、站点队列、服务时间。"""
  def __init__(self, robots: Iterable[Robot],
    stations: Iterable[Station], dt: float = 0.1):
    self.robots: Dict[int, Robot] = {r.id: r for r in robots}
    self.stations: Dict[str, Station] = {s.id: s for s in stations}
    self.dt = dt
    self.time = 0.0
    self.events = []
    self.arrival_times = {}
    self.wait_times = {r.id: 0.0 for r in self.robots.values()}

  def log(self, text: str): #开始分发机器人和对应的补给站
        self.events.append((self.time, text))

# **给指定机器人分配一个目标补给站，让它进入 `MOVING` 状态。**
  def assign(self, robot_id: int, station_id: str):
    if robot_id not in self.robots:
      raise KeyError(f'unknown robot: {robot_id}')
    if station_id not in self.stations:
      raise KeyError(f'unknown station: {station_id}')
    robot = self.robots[robot_id]
    robot.target_station = station_id
    robot.state = RobotState.MOVING
    robot.done_time = None
    self.log(f'R{robot_id} -> {station_id}')

# **如果站点空闲且有机器人排队，就从队列里取出下一台机器人开始服务。**
  def _start_next_service(self, station: Station): #站点服务
    if station.serving is not None or not station.queue: #站点正在服务，不能开始下一台；队列为空，没人可服务
      return
    robot_id = station.queue.pop(0)
    robot = self.robots[robot_id]
    station.serving = robot_id
    station.remaining = station.service_time
    robot.state = RobotState.SERVING
    self.wait_times[robot_id] = self.time - self.arrival_times[robot_id]
    self.log(
        f'R{robot_id} start service at {station.id}, '
        f'wait={self.wait_times[robot_id]:.2f}s')

# 推进一个站点的服务时间；如果当前服务结束，就切换到下一台。
  def _update_station(self, station: Station):
    if station.remaining > 0:
      station.remaining -= self.dt
      if station.remaining <= 0:
          robot_id = station.serving
          station.serving = None
          station.remaining = 0.0
          robot = self.robots[robot_id]
          robot.state = RobotState.DONE
          robot.done_time = self.time
          self.log(f'R{robot_id} done at {station.id}')
    self._start_next_service(station)

# **更新一台机器人的移动状态。**
  def _update_robot(self, robot: Robot):
    if robot.state != RobotState.MOVING:
      return
    station = self.stations[robot.target_station]
    dx = station.x - robot.x
    dy = station.y - robot.y
    dist = math.hypot(dx, dy)
    step = robot.speed * self.dt #步长
    if dist <= step:
      robot.x, robot.y = station.x, station.y
      robot.state = RobotState.WAITING
      self.arrival_times[robot.id] = self.time
      if robot.id not in station.queue:
          station.queue.append(robot.id)
      self.log(f'R{robot.id} arrived {station.id}, queue={station.queue}')
    elif dist > 0:
      robot.x += dx / dist * step
      robot.y += dy / dist * step

  # **推进整个仿真一个时间步。**
  def step(self):
    self.time += self.dt
    for robot in self.robots.values():
        self._update_robot(robot)
    for station in self.stations.values():
        self._update_station(station)

# **判断当前是否还有“没结束的任务”。**
  @property
  def active(self) -> bool:
    return any(
        r.state in (RobotState.MOVING, RobotState.WAITING, RobotState.SERVING)
        for r in self.robots.values()
    )
  
# 持续调用 `step()`，直到：
  def run(self, max_time: float = 120.0):
    while self.time < max_time and self.active:
        self.step()
    if self.active:
        self.log(f'timeout at {max_time}s')

# **`makespan` 是“所有机器人完成任务的最终时间”，即全部完成时间。**
  @property
  def makespan(self) -> Optional[float]:
    done = [r.done_time for r in self.robots.values()
            if r.done_time is not None]
    return max(done) if done and not self.active else None
  
# 汇总结果
  def summary(self) -> Tuple[int, Optional[float], float]:
    done_count = sum(1 for r in self.robots.values()
                     if r.done_time is not None)
    waits = list(self.wait_times.values())
    avg_wait = sum(waits) / len(waits) if waits else 0.0
    return done_count, self.makespan, avg_wait
  
    
     


