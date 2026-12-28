import rclpy
from rclpy.node import Node
from .llm import DeepSeekClient, extract_json
from std_msgs.msg import String
import json
import time

class FleetManager(Node):
  def __init__(self):
    super().__init__('fleet_manager')
    self.declare_parameter('model', 'deepseek-chat')
    self.declare_parameter('station_ids', ['A', 'B', 'C', 'D'])

    self.station_ids = list(
        self.get_parameter('station_ids').value)
    self.client = DeepSeekClient(
        model=self.get_parameter('model').value,
    )

    self.task_pub = self.create_publisher(
        String, '/fleet/robot_task', 10)
    self.create_subscription(
        String, '/fleet/broadcast', self.on_broadcast, 10)
    self.get_logger().info('fleet_manager ready')

  def on_broadcast(self, msg):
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
        if action != 'goto':
          continue
        if station not in self.station_ids:
          self.get_logger().warning(
              f'unknown station: {station}')
          continue
        out = json.dumps(
            {'robot_id': robot_id, 'station': station},
            ensure_ascii=False)
        self.task_pub.publish(String(data=out))
        count += 1
      self.get_logger().info(
        f'manager parsed {len(tasks)} tasks, published {count} '
        f'in {time.perf_counter() - t0:.2f}s')
    except Exception as exc:
      self.get_logger().error(f'manager parse failed: {exc}')
      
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