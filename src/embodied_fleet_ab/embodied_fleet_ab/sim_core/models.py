from dataclasses import dataclass,field
from enum import Enum
from typing import Optional,List

class RobotState(str, Enum):
    IDLE = 'IDLE'
    MOVING = 'MOVING'
    WAITING = 'WAITING'
    SERVING = 'SERVING'
    DONE = 'DONE'
    
@dataclass
class Robot:
    id: int   #机器人编号
    x: float  #xy坐标
    y: float
    speed: float = 1.0    #速度
    state: RobotState = RobotState.IDLE #机器人状态
    target_station: Optional[str] = None #目标补给站
    done_time: Optional[float] = None #完成任务时间


@dataclass
class Station:
    id: str
    x: float
    y: float
    service_time: float = 3.0 #服务一次需要 3 秒
    queue: List[int] = field(default_factory=list) #排队等待的机器人编号列表，如 `[5]`
    serving: Optional[int] = None #当前正在接受服务的机器人编号；没有时为 `None`
    remaining: float = 0.0  #当前服务还剩多少秒