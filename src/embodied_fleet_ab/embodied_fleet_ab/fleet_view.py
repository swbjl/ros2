import rclpy
from rclpy.node import Node
import pygame
from std_msgs.msg import String
import json

class FleetView(Node):
  def __init__(self):
    super().__init__('fleet_view')
    self.width = 800
    self.height = 800
    self.margin = 50
    self.world_size = 12.0

    self.state = None

    pygame.init()
    self.screen = pygame.display.set_mode(
        (self.width, self.height))
    pygame.display.set_caption('Embodied Fleet View')
    self.clock = pygame.time.Clock()
    self.font = pygame.font.Font(None, 24)
    self.font_big = pygame.font.Font(None, 30)
    self.create_subscription(
      String, '/fleet/state', self.on_state, 10)
    self.create_timer(0.03, self.on_timer)
    self.state_colors = {
        'IDLE': (140, 140, 140),
        'MOVING': (60, 140, 255),
        'WAITING': (255, 170, 40),
        'SERVING': (200, 80, 255),
        'DONE': (60, 200, 100),
    }
    self.robot_colors = {
        1: (255, 100, 100),
        2: (100, 255, 100),
        3: (100, 150, 255),
        4: (255, 220, 80),
        5: (255, 130, 255),
    }
    self.station_color = (70, 200, 220)

    self.get_logger().info('fleet_view ready')


  def on_state(self, msg):
    try:
        self.state = json.loads(msg.data)
    except Exception as exc:
        self.get_logger().error(f'bad state: {exc}')

  def on_timer(self):
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            self.get_logger().info('closing view')
            rclpy.shutdown()
            return

    self.draw()
    self.clock.tick(30)

  def world_to_screen(self, x, y):
      usable = self.width - 2 * self.margin
      sx = self.margin + x / self.world_size * usable
      sy = self.height - self.margin - y / self.world_size * usable
      return int(sx), int(sy)
  
  def draw(self):
    self.screen.fill((20, 24, 32))

    # 网格
    for i in range(13):
        p1 = self.world_to_screen(i, 0)
        p2 = self.world_to_screen(i, 12)
        pygame.draw.line(self.screen, (45, 50, 60), p1, p2, 1)
        p1 = self.world_to_screen(0, i)
        p2 = self.world_to_screen(12, i)
        pygame.draw.line(self.screen, (45, 50, 60), p1, p2, 1)
    if self.state is None:
        text = self.font_big.render(
            'waiting for /fleet/state...', True, (220, 220, 220))
        self.screen.blit(text, (self.margin, self.margin))
        pygame.display.flip()
        return
     
    robots = self.state.get('robots', {})
    stations = self.state.get('stations', {})
    metrics = self.state.get('metrics', {})
    # 站点
    coords = {
              'A': (10.0, 0.0),
              'B': (10.0, 10.0),
              'C': (0.0, 10.0),
              'D': (10.0, 5.0),
          }
    for sid, info in stations.items():
        cx, cy = coords.get(sid, (0.0, 0.0))
        sx, sy = self.world_to_screen(cx, cy)
        pygame.draw.circle(
            self.screen, self.station_color, (sx, sy), 18, 3)
        label = self.font.render(f'Station {sid}', True, (230, 230, 230))
        self.screen.blit(label, (sx - 35, sy + 24))

        serving = info.get('serving')
        queue = info.get('queue', [])
        status = f'serving={serving}, queue={queue}'
        small = self.font.render(status, True, (180, 180, 180))
        self.screen.blit(small, (sx - 70, sy + 48))
    # 机器人
    for rid, info in robots.items():
        x = float(info.get('x', 0.0))
        y = float(info.get('y', 0.0))
        state = info.get('state', 'IDLE')
        sx, sy = self.world_to_screen(x, y)

        color = self.robot_colors.get(
            int(rid), self.state_colors.get(state, (255, 255, 255)))
        pygame.draw.circle(self.screen, color, (sx, sy), 14)
        pygame.draw.circle(self.screen, (255, 255, 255), (sx, sy), 14, 2)

        label = self.font.render(
            f'R{rid}', True, (20, 20, 20))
        self.screen.blit(label, (sx - 12, sy - 10))
        sub = self.font.render(
            state, True, self.state_colors.get(state, (200, 200, 200)))
        self.screen.blit(sub, (sx - 30, sy + 18))
    # 指标
    t = self.state.get('t', 0.0)
    done = metrics.get('done', 0)
    makespan = metrics.get('makespan')
    avg_wait = metrics.get('avg_wait')
    active = metrics.get('active')

    lines = [
        f'time: {t}s',
        f'done: {done}/5',
        f'makespan: {makespan}',
        f'avg_wait: {avg_wait}',
        f'active: {active}',
    ]
    y0 = 10
    for line in lines:
        surf = self.font.render(line, True, (220, 220, 220))
        self.screen.blit(surf, (10, y0))
        y0 += 24

    # 图例
    legend = [
        ('IDLE', self.state_colors['IDLE']),
        ('MOVING', self.state_colors['MOVING']),
        ('WAITING', self.state_colors['WAITING']),
        ('SERVING', self.state_colors['SERVING']),
        ('DONE', self.state_colors['DONE']),
    ]
    x0 = self.width - 170
    y0 = 10
    for name, color in legend:
        pygame.draw.circle(self.screen, color, (x0, y0 + 10), 7)
        surf = self.font.render(name, True, (220, 220, 220))
        self.screen.blit(surf, (x0 + 14, y0))
        y0 += 24

    pygame.display.flip()


def main(args = None):
  rclpy.init(args = args)
  node = FleetView() 
  try:
    rclpy.spin(node)
  except KeyboardInterrupt:
    pass
  finally:
    node.destroy_node()
    if rclpy.ok():
      rclpy.shutdown()
    pygame.quit()


if __name__ =="__main__":
  main()