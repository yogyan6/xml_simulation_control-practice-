"""
指令处理器模块
负责解析和执行XML格式的仿真控制指令
"""

import json
import logging
import sys
import os
from typing import Dict, Any, Optional, List
from xml.etree.ElementTree import fromstring, Element
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from communication.protocol import ResponseCode, create_response_message

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimulationState:
    """仿真状态管理"""
    
    def __init__(self):
        self.is_running = False
        self.simulation_time = 0.0
        self.objects: Dict[str, Dict[str, Any]] = {}
        self.sensors: Dict[str, Dict[str, Any]] = {}
        self.last_update = datetime.now()
        
    def add_object(self, object_id: str, object_type: str, 
                  position: Dict[str, float] = None, 
                  properties: Dict[str, Any] = None):
        """添加仿真对象"""
        self.objects[object_id] = {
            "type": object_type,
            "position": position or {"x": 0.0, "y": 0.0, "z": 0.0},
            "rotation": {"roll": 0.0, "pitch": 0.0, "yaw": 0.0},
            "velocity": {"linear": 0.0, "angular": 0.0},
            "status": "IDLE",
            "properties": properties or {},
            "last_command_time": datetime.now()
        }
        logger.info(f"添加仿真对象: {object_id} ({object_type})")
    
    def update_object(self, object_id: str, updates: Dict[str, Any]):
        """更新仿真对象状态"""
        if object_id in self.objects:
            self.objects[object_id].update(updates)
            self.objects[object_id]["last_command_time"] = datetime.now()
            logger.info(f"更新对象 {object_id}: {updates}")
        else:
            logger.warning(f"对象 {object_id} 不存在")
    
    def get_object(self, object_id: str) -> Optional[Dict[str, Any]]:
        """获取仿真对象信息"""
        return self.objects.get(object_id)
    
    def get_all_objects(self) -> Dict[str, Dict[str, Any]]:
        """获取所有仿真对象"""
        return self.objects.copy()

class CommandProcessor:
    """XML指令处理器"""
    
    def __init__(self):
        self.simulation_state = SimulationState()
        self.command_handlers = {
            "CONTROL": self._handle_control_command,
            "QUERY": self._handle_query_command,
            "STATUS": self._handle_status_command,
            "CONFIG": self._handle_config_command,
            "EMERGENCY": self._handle_emergency_command
        }
        
        # 初始化一些默认对象
        self._initialize_default_objects()
    
    def _initialize_default_objects(self):
        """初始化默认的仿真对象"""
        # 添加默认机器人
        self.simulation_state.add_object(
            "ROBOT_001", "ROBOT",
            position={"x": 0.0, "y": 0.0, "z": 0.0},
            properties={"max_speed": 2.0, "payload": 10.0}
        )
        
        # 添加默认车辆
        self.simulation_state.add_object(
            "VEHICLE_001", "VEHICLE",
            position={"x": 10.0, "y": 0.0, "z": 0.0},
            properties={"max_speed": 50.0, "fuel": 100.0}
        )
        
        # 添加默认传感器
        self.simulation_state.add_object(
            "SENSOR_001", "SENSOR",
            position={"x": 5.0, "y": 5.0, "z": 2.0},
            properties={"type": "LIDAR", "range": 100.0, "accuracy": 0.01}
        )
    
    def process_xml_command(self, xml_string: str) -> str:
        """
        处理XML指令
        
        Args:
            xml_string: XML格式的指令字符串
            
        Returns:
            JSON格式的响应消息
        """
        try:
            # 解析XML
            root = fromstring(xml_string)
            
            # 提取指令信息
            command_info = self._extract_command_info(root)
            
            if not command_info:
                return create_response_message(
                    ResponseCode.BAD_REQUEST,
                    "无法解析XML指令"
                )
            
            # 根据指令类型处理
            command_type = command_info.get("type")
            handler = self.command_handlers.get(command_type)
            
            if handler:
                return handler(command_info)
            else:
                return create_response_message(
                    ResponseCode.BAD_REQUEST,
                    f"不支持的指令类型: {command_type}"
                )
                
        except Exception as e:
            logger.error(f"处理XML指令失败: {e}")
            return create_response_message(
                ResponseCode.INTERNAL_ERROR,
                f"指令处理失败: {str(e)}"
            )
    
    def _extract_command_info(self, root: Element) -> Optional[Dict[str, Any]]:
        """从XML中提取指令信息"""
        try:
            command_info = {}
            
            # 提取头部信息
            header = root.find("Header")
            if header is not None:
                command_info["command_id"] = self._get_element_text(header, "CommandID")
                command_info["type"] = self._get_element_text(header, "CommandType")
                command_info["timestamp"] = self._get_element_text(header, "Timestamp")
                command_info["sequence"] = self._get_element_text(header, "SequenceNumber")
                command_info["priority"] = self._get_element_text(header, "Priority")
            
            # 提取主体信息
            body = root.find("Body")
            if body is not None:
                command_info["body"] = self._extract_body_content(body)
            
            # 提取尾部信息
            footer = root.find("Footer")
            if footer is not None:
                command_info["checksum"] = self._get_element_text(footer, "Checksum")
                command_info["sender_id"] = self._get_element_text(footer, "SenderID")
            
            return command_info
            
        except Exception as e:
            logger.error(f"提取指令信息失败: {e}")
            return None
    
    def _extract_body_content(self, body: Element) -> Dict[str, Any]:
        """提取指令主体内容"""
        content = {}
        
        # 提取目标对象信息
        target_obj = body.find("TargetObject")
        if target_obj is not None:
            content["target"] = {
                "object_id": self._get_element_text(target_obj, "ObjectID"),
                "object_type": self._get_element_text(target_obj, "ObjectType")
            }
        
        # 提取动作信息
        action = body.find("Action")
        if action is not None:
            content["action"] = {
                "type": self._get_element_text(action, "ActionType"),
                "parameters": self._extract_parameters(action.find("Parameters"))
            }
        
        # 提取查询参数
        query_params = body.find("QueryParameters")
        if query_params is not None:
            content["query"] = self._extract_query_parameters(query_params)
        
        # 提取状态查询
        status_query = body.find("StatusQuery")
        if status_query is not None:
            content["status_query"] = {
                "query_type": self._get_element_text(status_query, "QueryType"),
                "target_components": self._get_element_text(status_query, "TargetComponents")
            }
        
        return content
    
    def _extract_parameters(self, params_element: Optional[Element]) -> Dict[str, Any]:
        """提取参数"""
        if params_element is None:
            return {}
        
        parameters = {}
        for param in params_element.findall("Parameter"):
            name = param.get("name")
            value = param.text
            if name and value:
                # 尝试转换为数值
                try:
                    if '.' in value:
                        parameters[name] = float(value)
                    else:
                        parameters[name] = int(value)
                except ValueError:
                    parameters[name] = value
        
        return parameters
    
    def _extract_query_parameters(self, query_element: Element) -> Dict[str, Any]:
        """提取查询参数"""
        query_params = {}
        
        for child in query_element:
            if len(child) > 0:  # 有子元素
                query_params[child.tag] = {}
                for sub_child in child:
                    query_params[child.tag][sub_child.tag] = sub_child.text
            else:
                query_params[child.tag] = child.text
        
        return query_params
    
    def _get_element_text(self, parent: Element, tag: str) -> Optional[str]:
        """安全获取元素文本"""
        element = parent.find(tag)
        return element.text if element is not None else None
    
    def _handle_control_command(self, command_info: Dict[str, Any]) -> str:
        """处理控制指令"""
        body = command_info.get("body", {})
        target = body.get("target", {})
        action = body.get("action", {})
        
        object_id = target.get("object_id")
        action_type = action.get("type")
        parameters = action.get("parameters", {})
        
        if not object_id or not action_type:
            return create_response_message(
                ResponseCode.BAD_REQUEST,
                "控制指令缺少目标对象或动作类型"
            )
        
        # 检查对象是否存在
        obj = self.simulation_state.get_object(object_id)
        if not obj:
            # 如果对象不存在，自动创建
            self.simulation_state.add_object(
                object_id, target.get("object_type", "UNKNOWN")
            )
            obj = self.simulation_state.get_object(object_id)
        
        # 执行动作
        result = self._execute_action(object_id, action_type, parameters)
        
        if result["success"]:
            return create_response_message(
                ResponseCode.SUCCESS,
                f"成功执行 {action_type} 动作",
                {
                    "object_id": object_id,
                    "action": action_type,
                    "result": result["data"]
                },
                command_info.get("command_id")
            )
        else:
            return create_response_message(
                ResponseCode.INTERNAL_ERROR,
                f"执行动作失败: {result['error']}",
                request_id=command_info.get("command_id")
            )
    
    def _execute_action(self, object_id: str, action_type: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """执行具体动作"""
        try:
            obj = self.simulation_state.get_object(object_id)
            
            if action_type == "MOVE":
                # 移动动作
                new_position = {
                    "x": parameters.get("x", obj["position"]["x"]),
                    "y": parameters.get("y", obj["position"]["y"]),
                    "z": parameters.get("z", obj["position"]["z"])
                }
                speed = parameters.get("speed", 1.0)
                
                self.simulation_state.update_object(object_id, {
                    "position": new_position,
                    "velocity": {"linear": speed, "angular": 0.0},
                    "status": "MOVING"
                })
                
                return {
                    "success": True,
                    "data": {
                        "new_position": new_position,
                        "speed": speed
                    }
                }
            
            elif action_type == "ROTATE":
                # 旋转动作
                new_rotation = {
                    "roll": parameters.get("roll", obj["rotation"]["roll"]),
                    "pitch": parameters.get("pitch", obj["rotation"]["pitch"]),
                    "yaw": parameters.get("yaw", obj["rotation"]["yaw"])
                }
                angular_speed = parameters.get("angular_speed", 1.0)
                
                self.simulation_state.update_object(object_id, {
                    "rotation": new_rotation,
                    "velocity": {"linear": 0.0, "angular": angular_speed},
                    "status": "ROTATING"
                })
                
                return {
                    "success": True,
                    "data": {
                        "new_rotation": new_rotation,
                        "angular_speed": angular_speed
                    }
                }
            
            elif action_type == "STOP":
                # 停止动作
                self.simulation_state.update_object(object_id, {
                    "velocity": {"linear": 0.0, "angular": 0.0},
                    "status": "STOPPED"
                })
                
                return {
                    "success": True,
                    "data": {"status": "STOPPED"}
                }
            
            elif action_type == "START":
                # 启动动作
                self.simulation_state.update_object(object_id, {
                    "status": "RUNNING"
                })
                
                return {
                    "success": True,
                    "data": {"status": "RUNNING"}
                }
            
            else:
                return {
                    "success": False,
                    "error": f"不支持的动作类型: {action_type}"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def _handle_query_command(self, command_info: Dict[str, Any]) -> str:
        """处理查询指令"""
        body = command_info.get("body", {})
        query = body.get("query", {})
        
        # 这里简化实现，返回模拟的传感器数据
        sensor_data = {
            "timestamp": datetime.now().isoformat(),
            "data": {
                "temperature": 25.5,
                "humidity": 60.0,
                "pressure": 1013.25,
                "position": {"x": 1.0, "y": 2.0, "z": 0.5}
            }
        }
        
        return create_response_message(
            ResponseCode.SUCCESS,
            "查询成功",
            sensor_data,
            command_info.get("command_id")
        )
    
    def _handle_status_command(self, command_info: Dict[str, Any]) -> str:
        """处理状态查询指令"""
        body = command_info.get("body", {})
        status_query = body.get("status_query", {})
        
        target_components = status_query.get("target_components", "ALL")
        
        if target_components == "ALL":
            status_data = {
                "simulation_status": {
                    "is_running": self.simulation_state.is_running,
                    "simulation_time": self.simulation_state.simulation_time,
                    "object_count": len(self.simulation_state.objects)
                },
                "objects": self.simulation_state.get_all_objects()
            }
        else:
            # 查询特定组件
            obj = self.simulation_state.get_object(target_components)
            if obj:
                status_data = {target_components: obj}
            else:
                return create_response_message(
                    ResponseCode.NOT_FOUND,
                    f"组件 {target_components} 不存在"
                )
        
        return create_response_message(
            ResponseCode.SUCCESS,
            "状态查询成功",
            status_data,
            command_info.get("command_id")
        )
    
    def _handle_config_command(self, command_info: Dict[str, Any]) -> str:
        """处理配置指令"""
        return create_response_message(
            ResponseCode.SUCCESS,
            "配置指令已处理（模拟）",
            request_id=command_info.get("command_id")
        )
    
    def _handle_emergency_command(self, command_info: Dict[str, Any]) -> str:
        """处理紧急指令"""
        # 紧急停止所有对象
        for object_id in self.simulation_state.objects.keys():
            self.simulation_state.update_object(object_id, {
                "velocity": {"linear": 0.0, "angular": 0.0},
                "status": "EMERGENCY_STOP"
            })
        
        return create_response_message(
            ResponseCode.SUCCESS,
            "紧急指令已执行，所有对象已停止",
            {"stopped_objects": list(self.simulation_state.objects.keys())},
            command_info.get("command_id")
        )