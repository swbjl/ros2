import rclpy
from rclpy.node import Node
import json
from std_msgs.msg import String
from rclpy.qos import QoSProfile, DurabilityPolicy
class RobotAgent(Node):
  def __init__(self):
    super().__init__('robot_agent')
    self.declare_parameter('robot_id', 1)
    self.declare_parameter('station_ids', ['A', 'B', 'C', 'D'])
    self.robot_id = int(self.get_parameter('robot_id').value)
    self.station_ids = list(
        self.get_parameter('station_ids').value)

    self.ready_pub = self.create_publisher(
        String,
        '/fleet/ready',
        QoSProfile(
            depth=10,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
        ),
      )
    self.assign_pub = self.create_publisher(
        String, '/fleet/assign', 10)
    self.create_subscription(
        String, '/fleet/robot_task', self.on_robot_task, 10)
    
    self.ready_pub.publish(String(data=f'robot:{self.robot_id}'))

    self.get_logger().info(f'robot_agent R{self.robot_id} ready')
    
  def on_robot_task(self, msg):
    try:
      data = json.loads(msg.data)
      robot_id = int(data.get('robot_id'))
      station = data.get('station')
      if robot_id != self.robot_id:
        return
      if station not in self.station_ids:
        self.get_logger().warning(
            f'R{self.robot_id} invalid station: {station}')
        return
      out = json.dumps(
        {'robot_id': self.robot_id, 'station': station},
        ensure_ascii=False)
      self.assign_pub.publish(String(data=out))
      self.get_logger().info(
        f'R{self.robot_id} forward -> {station}')
    except Exception as exc:
      self.get_logger().error(f'R{self.robot_id} bad task: {exc}')

def main(args = None):
  rclpy.init(args = args)
  node = RobotAgent() 
  try:
    rclpy.spin(node)
  except KeyboardInterrupt:
    pass
  finally:
    node.destroy_node()
    rclpy.shutdown()


if __name__ =="__main__":
  main()