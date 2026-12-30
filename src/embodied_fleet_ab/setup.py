from setuptools import find_packages, setup
from glob import glob

package_name = 'embodied_fleet_ab'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='li126',
    maintainer_email='2461550681@qq.com',
    description='A->B->all multi-robot fleet',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'fleet_world = embodied_fleet_ab.fleet_world:main',
            'fleet_manager = embodied_fleet_ab.fleet_manager:main',
            'robot_agent = embodied_fleet_ab.robot_agent:main',
            'fleet_view = embodied_fleet_ab.fleet_view:main',
            'fleet_commander = embodied_fleet.fleet_commander:main',
        ],
    },
)
