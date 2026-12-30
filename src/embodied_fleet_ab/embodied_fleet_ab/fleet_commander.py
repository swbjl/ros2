import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy
from std_msgs.msg import String
READY_QOS = QoSProfile(
    depth=10,
    durability=DurabilityPolicy.TRANSIENT_LOCAL,
)

class FleetCommander(Node):
  def __init__(self):
    super().__init__('fleet_commander')
    self.declare_parameter('required_robots', 5)
    self.declare_parameter('require_manager', False)
    self.declare_parameter('expected_broadcast_subscribers', 5)

    self.required_robots = int(
        self.get_parameter('required_robots').value)
    self.require_manager = bool(
        self.get_parameter('require_manager').value)
    self.expected_broadcast_subscribers = int(
        self.get_parameter('expected_broadcast_subscribers').value)
    self.ready_robots = set()
    self.manager_ready = False
    self.pending = None
    self.all_ready_logged = False

    self.broadcast_pub = self.create_publisher(
        String, '/fleet/broadcast', 10)

    self.create_subscription(
        String, '/fleet/ready', self.on_ready, READY_QOS)
    self.create_subscription(
        String, '/fleet/command', self.on_command, 10)
    self.create_timer(0.2, self.check_ready)

    self.get_logger().info(
        f'ready robots: {sorted(self.ready_robots)}; '
        f'manager_ready={self.manager_ready}; '
        f'broadcast_subs='
        f'{self.broadcast_pub.get_subscription_count()}/'
        f'{self.expected_broadcast_subscribers}')
    
  def on_command(self, msg):
    text = msg.data.strip()
    if not text:
        return
    self.pending = text
    self.get_logger().info(f'got command: {text}')
    if not self.is_ready():
        self.get_logger().info(
            'command queued until all receivers are ready')
    self.try_publish()

  def is_ready(self):
    if len(self.ready_robots) < self.required_robots:
        return False
    # **这是按架构切换的条件。**
    if self.require_manager and not self.manager_ready:
      return False
    if (self.broadcast_pub.get_subscription_count()
          < self.expected_broadcast_subscribers):
        return False
    return True

  def check_ready(self):
    if not self.all_ready_logged and self.is_ready():
      self.all_ready_logged = True
      self.get_logger().info(
          'ALL READY: send command to /fleet/command')
    self.try_publish()

  def try_publish(self):
    if self.pending is None or not self.is_ready():
        return
    self.broadcast_pub.publish(String(data=self.pending))
    self.pending = None
    self.get_logger().info('broadcast published')

  def on_ready(self, msg):
    data = msg.data.strip()
    if data == 'manager':
        self.manager_ready = True
    elif data.startswith('robot:'):
        try:
            robot_id = int(data.split(':', 1)[1])
        except ValueError:
            self.get_logger().warning(
                f'bad ready message: {data!r}')
            return
        self.ready_robots.add(robot_id)
    else:
        return


    

def main(args = None):
  rclpy.init(args = args)
  node = FleetCommander() 
  try:
    rclpy.spin(node)
  except KeyboardInterrupt:
    pass
  finally:
    node.destroy_node()
    rclpy.shutdown()


if __name__ =="__main__":
  main()