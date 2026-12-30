from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
  nodes = [
        Node(
        package='embodied_fleet_ab',
        executable='fleet_commander',
        name='fleet_commander',
        output='screen',
        parameters=[{
            'required_robots': 5,
            'require_manager': True,
            'expected_broadcast_subscribers': 1,
        }],
    ),
        Node(
            package='embodied_fleet_ab',
            executable='fleet_world',
            name='fleet_world',
            output='screen',
        ),
        Node(
            package='embodied_fleet_ab',
            executable='fleet_manager',
            name='fleet_manager',
            output='screen',
            parameters=[{
                'model': 'deepseek-chat',
            }],
        ),  
    ]
  
  stations = ['A', 'B', 'C', 'D']
  for robot_id in range(1, 6):
    nodes.append(
        Node(
            package='embodied_fleet_ab',
            executable='robot_agent',
            name=f'robot_agent_{robot_id}',
            output='screen',
            parameters=[{
                'robot_id': robot_id,
                'station_ids': stations,
            }],
        )
    )

  return LaunchDescription(nodes)
  