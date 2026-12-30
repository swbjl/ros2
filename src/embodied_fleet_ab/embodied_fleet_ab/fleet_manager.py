import rclpy
from rclpy.node import Node
from .llm import DeepSeekClient, extract_json
from std_msgs.msg import String
import json
import time
from rclpy.qos import QoSProfile, DurabilityPolicy

class FleetManager(Node):
  def __init__(self):
    super().__init__('fleet_manager')
    self.declare_parameter('model', 'deepseek-chat')
    self.declare_parameter('station_ids', ['A', 'B', 'C', 'D'])

    self.declare_parameter('required_robots', 5)
    self.required_robots = int(
        self.get_parameter('required_robots').value)
    
    self.ready_pub = self.create_publisher(
    String,
    '/fleet/ready',
    QoSProfile(
        depth=10,
        durability=DurabilityPolicy.TRANSIENT_LOCAL,
    ),
    )
    self.manager_ready_announced = False
    self.create_timer(0.2, self.check_task_subscribers)

    self.station_ids = list(
        self.get_parameter('station_ids').value)
    self.client = DeepSeekClient(
        model=self.get_parameter('model').value,
    )

    self.task_pub = self.create_publisher(
        String, '/fleet/robot_task', 10)
    self.create_subscription(
        String, '/fleet/broadcast', self.on_broadcast, 10)
    
    self.create_subscription(
            String, '/fleet/state', self.on_state, 10)
    # 每个站点等待的任务列表：station -> [robot_id, ...]
    self.pending = {}
    # 当前正在执行的任务：station -> robot_id
    self.active = {}
    # 当前预约的机器人是否已经动起来，避免把上一轮 DONE 当成完成
    self.started = {}
    self.running = False

    self.get_logger().info('fleet_manager ready')

  def check_task_subscribers(self):
      if self.manager_ready_announced:
          return
      count = self.task_pub.get_subscription_count()
      if count >= self.required_robots:
          self.ready_pub.publish(String(data='manager'))
          self.manager_ready_announced = True
          self.get_logger().info(
              f'fleet_manager ready: {count} robot_task subscribers')
          
  def on_broadcast(self, msg):
    if self.running:
      self.get_logger().warning(
          'manager busy, ignore broadcast until current batch finishes')
      return
    
    text = msg.data.strip()
    if not text:
      return
    system = (
            '你是多机器人调度器。请从广播中提取所有机器人的任务。'
            '可用机器人编号: 1, 2, 3, 4, 5。'
            f'可用站点: {", ".join(self.station_ids)}。'
            '只输出 JSON，不要解释。'
            '格式: {"tasks": ['
            '{"robot_id": 1, "action": "goto", "station": "A"}]}。'
            '没有任务的机器人可以省略。'
        )
    user = f'广播:\n{text}'
    t0 = time.perf_counter()
    try:
      raw = self.client.chat(system, user)
      data = extract_json(raw)
      tasks = data.get('tasks')
      if not isinstance(tasks, list):
        raise ValueError(f'tasks is not a list: {raw}')
      queues = {station: [] for station in self.station_ids}
      seen_robots = set() #避免重复任务
      count = 0
      for task in tasks:
        if not isinstance(task, dict):
          continue
        robot_id = int(task.get('robot_id'))
        action = task.get('action')
        station = task.get('station')

        if robot_id not in (1, 2, 3, 4, 5):
          self.get_logger().warning(
              f'unknown robot: {robot_id}')
          continue
        if robot_id in seen_robots:
          continue
        if action != 'goto':
          continue
        if station not in self.station_ids:
          self.get_logger().warning(
            f'unknown station: {station}')
          continue

        seen_robots.add(robot_id)
        queues[station].append(robot_id)
        count += 1

      if count == 0:
        self.get_logger().warning('manager parsed no valid tasks')
        return
      
      self.pending = queues
      self.active.clear()
      self.started.clear()
      self.running = True

      for station in self.station_ids:
        self._dispatch_next(station)
        
      self.get_logger().info(
        f'manager parsed {len(tasks)} tasks, published {count} '
        f'in {time.perf_counter() - t0:.2f}s')
    except Exception as exc:
      self.get_logger().error(f'manager parse failed: {exc}')

  def _dispatch_next(self, station):
    if station in self.active:
      return
    queue = self.pending.get(station)
    if not queue:
      return
    robot_id = queue.pop(0)
    self.active[station] = robot_id
    self.started[station] = False
    out = json.dumps(
      {'robot_id': robot_id, 'station': station},
      ensure_ascii=False)
    self.task_pub.publish(String(data=out))
    self.get_logger().info(
      f'Manager reserve {station} for R{robot_id}, '
      f'pending={queue}')
  
  def on_state(self, msg):
    if not self.running:
      return
    try:
      data = json.loads(msg.data)
    except Exception:
      return
    robots = data.get('robots', {})

    for station, robot_id in list(self.active.items()):
      info = robots.get(str(robot_id))
      if not info:
        continue
      state = info.get('state')
      # 先确认机器人已经动起来，避免把上一轮的 DONE 当成本轮完成
      if not self.started.get(station, False):
        if state in ('MOVING', 'WAITING', 'SERVING'):
          self.started[station] = True
        continue
      if state == 'DONE':
        del self.active[station]
        self.started.pop(station, None)
        self.get_logger().info(
            f'B release {station} from R{robot_id}')
        self._dispatch_next(station)
    if (self.running and not self.active
        and not any(self.pending.values())):
      self.running = False
      self.get_logger().info('B run complete')

def main(args = None):
  rclpy.init(args = args)
  node = FleetManager() 
  try:
    rclpy.spin(node)
  except KeyboardInterrupt:
    pass
  finally:
    node.destroy_node()
    rclpy.shutdown()


if __name__ =="__main__":
  main()