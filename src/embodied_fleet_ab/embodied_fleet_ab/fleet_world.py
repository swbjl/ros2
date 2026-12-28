import rclpy
from rclpy.node import Node

from .sim_core.scenario import make_sim
from std_msgs.msg import String
import json          

class FleetWorld(Node):
  def __init__(self):
    super().__init__('fleet_world')
    self.sim = make_sim()
    self.assign_sub = self.create_subscription(
        String, '/fleet/assign', self.on_assign, 10)
    self.state_pub = self.create_publisher(String, '/fleet/state', 10)
    self.event_index = 0
    self.create_timer(0.1, self.on_timer)
    self.get_logger().info('fleet_world ready: 5 robots, 4 stations')

  def on_assign(self, msg):
    try:
      data = json.loads(msg.data)
      robot_id = int(data['robot_id'])
      station = data['station']
      self.sim.assign(robot_id, station)
      self.get_logger().info(f'assign R{robot_id} -> {station}')
    except Exception as exc:
      self.get_logger().error(f'bad assign: {msg.data} ({exc})')

  def on_timer(self):
    self.sim.step()
    self._log_new_events()
    self._publish_state()

  # 只打印新产生的事件
  def _log_new_events(self):
    while self.event_index < len(self.sim.events):
      time, msg = self.sim.events[self.event_index]
      self.get_logger().info(f'[{time:5.1f}s] {msg}')
      self.event_index += 1

  def _publish_state(self):
    payload = {
        't': round(self.sim.time, 2),
        'robots': {
            str(r.id): {
                'x': round(r.x, 3),
                'y': round(r.y, 3),
                'state': r.state.value,
            }
            for r in self.sim.robots.values()
        },
        'stations': {
            sid: {
                'queue': s.queue,
                'serving': s.serving,
            }
            for sid, s in self.sim.stations.items()
        },
    }
    done_count, makespan, avg_wait = self.sim.summary()
    payload['metrics'] = {
            'done': done_count,
            'makespan': round(makespan, 3) if makespan is not None else None,
            'avg_wait': round(avg_wait, 3),
            'active': self.sim.active,
        }
    self.state_pub.publish(
        String(data=json.dumps(payload, ensure_ascii=False)))

def main(args = None):
  rclpy.init(args = args)
  node = FleetWorld() 
  try:
    rclpy.spin(node)
  except KeyboardInterrupt:
    pass
  finally:
    node.destroy_node()
    rclpy.shutdown()


if __name__ =="__main__":
  main()