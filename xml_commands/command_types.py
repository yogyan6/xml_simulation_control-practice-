"""
XML指令类型定义模块
定义各种仿真控制指令的类型和参数
"""

from enum import Enum
from dataclasses import dataclass
from typing import Dict, Any, Optional, List

class CommandType(Enum):
    """指令类型枚举"""
    CONTROL = "CONTROL"      # 控制指令
    QUERY = "QUERY"          # 查询指令
    STATUS = "STATUS"        # 状态指令
    CONFIG = "CONFIG"        # 配置指令
    EMERGENCY = "EMERGENCY"  # 紧急指令

class ActionType(Enum):
    """动作类型枚举"""
    START = "START"
    STOP = "STOP"
    PAUSE = "PAUSE"
    RESUME = "RESUME"
    RESET = "RESET"
    MOVE = "MOVE"
    ROTATE = "ROTATE"
    SET_SPEED = "SET_SPEED"
    SET_POSITION = "SET_POSITION"

class Priority(Enum):
    """优先级枚举"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4
    EMERGENCY = 5

class ObjectType(Enum):
    """目标对象类型枚举"""
    ROBOT = "ROBOT"
    VEHICLE = "VEHICLE"
    SENSOR = "SENSOR"
    CAMERA = "CAMERA"
    ACTUATOR = "ACTUATOR"
    SIMULATION = "SIMULATION"

@dataclass
class CommandHeader:
    """指令头部信息"""
    command_id: str
    command_type: CommandType
    timestamp: str
    sequence_number: int
    priority: Priority
    
@dataclass
class TargetObject:
    """目标对象信息"""
    object_id: str
    object_type: ObjectType

@dataclass
class Action:
    """动作信息"""
    action_type: ActionType
    parameters: Dict[str, Any]

@dataclass
class CommandFooter:
    """指令尾部信息"""
    checksum: str
    sender_id: str

@dataclass
class SimulationCommand:
    """完整的仿真指令结构"""
    header: CommandHeader
    target_object: Optional[TargetObject] = None
    action: Optional[Action] = None
    query_parameters: Optional[Dict[str, Any]] = None
    footer: Optional[CommandFooter] = None

# 预定义的常用参数模板
PARAMETER_TEMPLATES = {
    "move": {
        "x": 0.0,
        "y": 0.0,
        "z": 0.0,
        "speed": 1.0
    },
    "rotate": {
        "roll": 0.0,
        "pitch": 0.0,
        "yaw": 0.0,
        "angular_speed": 1.0
    },
    "set_speed": {
        "linear_speed": 1.0,
        "angular_speed": 0.0
    },
    "sensor_query": {
        "data_type": "all",
        "sample_rate": 10,
        "duration": 5
    }
}