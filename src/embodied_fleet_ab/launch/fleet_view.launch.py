from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='embodied_fleet_ab',
            executable='fleet_view',
            name='fleet_view',
            output='screen',
        )
    ])