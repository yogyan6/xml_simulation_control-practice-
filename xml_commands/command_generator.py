"""
XML指令生成器
负责根据指令类型和参数生成标准化的XML格式指令
"""

import os
import hashlib
import uuid
from datetime import datetime
from typing import Dict, Any, Optional
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom import minidom

from .command_types import (
    CommandType, ActionType, Priority, ObjectType,
    CommandHeader, TargetObject, Action, CommandFooter,
    SimulationCommand, PARAMETER_TEMPLATES
)

class XMLCommandGenerator:
    """XML指令生成器"""
    
    def __init__(self, sender_id: str = "DEFAULT_SENDER"):
        """
        初始化生成器
        
        Args:
            sender_id: 发送方标识
        """
        self.sender_id = sender_id
        self.sequence_counter = 0
        
    def _generate_command_id(self) -> str:
        """生成唯一的指令ID"""
        return str(uuid.uuid4())
    
    def _generate_timestamp(self) -> str:
        """生成时间戳"""
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    
    def _calculate_checksum(self, data: str) -> str:
        """计算校验和"""
        return hashlib.md5(data.encode('utf-8')).hexdigest()[:8]
    
    def _get_next_sequence(self) -> int:
        """获取下一个序列号"""
        self.sequence_counter += 1
        return self.sequence_counter
    
    def _create_header_element(self, header: CommandHeader) -> Element:
        """创建指令头部XML元素"""
        header_elem = Element("Header")
        
        SubElement(header_elem, "CommandID").text = header.command_id
        SubElement(header_elem, "CommandType").text = header.command_type.value
        SubElement(header_elem, "Timestamp").text = header.timestamp
        SubElement(header_elem, "SequenceNumber").text = str(header.sequence_number)
        SubElement(header_elem, "Priority").text = str(header.priority.value)
        
        return header_elem
    
    def _create_target_object_element(self, target_obj: TargetObject) -> Element:
        """创建目标对象XML元素"""
        target_elem = Element("TargetObject")
        
        SubElement(target_elem, "ObjectID").text = target_obj.object_id
        SubElement(target_elem, "ObjectType").text = target_obj.object_type.value
        
        return target_elem
    
    def _create_action_element(self, action: Action) -> Element:
        """创建动作XML元素"""
        action_elem = Element("Action")
        
        SubElement(action_elem, "ActionType").text = action.action_type.value
        
        if action.parameters:
            params_elem = SubElement(action_elem, "Parameters")
            for key, value in action.parameters.items():
                param_elem = SubElement(params_elem, "Parameter")
                param_elem.set("name", key)
                param_elem.text = str(value)
        
        return action_elem
    
    def _create_query_element(self, query_params: Dict[str, Any]) -> Element:
        """创建查询参数XML元素"""
        query_elem = Element("QueryParameters")
        
        for key, value in query_params.items():
            if isinstance(value, dict):
                sub_elem = SubElement(query_elem, key)
                for sub_key, sub_value in value.items():
                    SubElement(sub_elem, sub_key).text = str(sub_value)
            else:
                SubElement(query_elem, key).text = str(value)
        
        return query_elem
    
    def _create_footer_element(self, footer: CommandFooter) -> Element:
        """创建指令尾部XML元素"""
        footer_elem = Element("Footer")
        
        SubElement(footer_elem, "Checksum").text = footer.checksum
        SubElement(footer_elem, "SenderID").text = footer.sender_id
        
        return footer_elem
    
    def generate_control_command(self, 
                               target_object_id: str,
                               target_object_type: ObjectType,
                               action_type: ActionType,
                               parameters: Optional[Dict[str, Any]] = None,
                               priority: Priority = Priority.NORMAL) -> str:
        """
        生成控制指令
        
        Args:
            target_object_id: 目标对象ID
            target_object_type: 目标对象类型
            action_type: 动作类型
            parameters: 动作参数
            priority: 优先级
            
        Returns:
            格式化的XML指令字符串
        """
        # 创建指令头部
        header = CommandHeader(
            command_id=self._generate_command_id(),
            command_type=CommandType.CONTROL,
            timestamp=self._generate_timestamp(),
            sequence_number=self._get_next_sequence(),
            priority=priority
        )
        
        # 创建目标对象
        target_obj = TargetObject(
            object_id=target_object_id,
            object_type=target_object_type
        )
        
        # 创建动作
        if parameters is None:
            parameters = PARAMETER_TEMPLATES.get(action_type.value.lower(), {})
        
        action = Action(
            action_type=action_type,
            parameters=parameters
        )
        
        # 生成XML
        return self._build_xml(header, target_obj, action)
    
    def generate_query_command(self,
                             query_type: str,
                             query_parameters: Dict[str, Any],
                             priority: Priority = Priority.NORMAL) -> str:
        """
        生成查询指令
        
        Args:
            query_type: 查询类型
            query_parameters: 查询参数
            priority: 优先级
            
        Returns:
            格式化的XML指令字符串
        """
        header = CommandHeader(
            command_id=self._generate_command_id(),
            command_type=CommandType.QUERY,
            timestamp=self._generate_timestamp(),
            sequence_number=self._get_next_sequence(),
            priority=priority
        )
        
        return self._build_xml(header, query_parameters=query_parameters)
    
    def generate_status_command(self,
                              target_components: str = "ALL",
                              priority: Priority = Priority.NORMAL) -> str:
        """
        生成状态查询指令
        
        Args:
            target_components: 目标组件
            priority: 优先级
            
        Returns:
            格式化的XML指令字符串
        """
        header = CommandHeader(
            command_id=self._generate_command_id(),
            command_type=CommandType.STATUS,
            timestamp=self._generate_timestamp(),
            sequence_number=self._get_next_sequence(),
            priority=priority
        )
        
        query_params = {
            "QueryType": "STATUS",
            "TargetComponents": target_components
        }
        
        return self._build_xml(header, query_parameters=query_params)
    
    def _build_xml(self, 
                   header: CommandHeader,
                   target_obj: Optional[TargetObject] = None,
                   action: Optional[Action] = None,
                   query_parameters: Optional[Dict[str, Any]] = None) -> str:
        """
        构建完整的XML指令
        
        Args:
            header: 指令头部
            target_obj: 目标对象
            action: 动作
            query_parameters: 查询参数
            
        Returns:
            格式化的XML字符串
        """
        # 创建根元素
        root = Element("SimCommand")
        
        # 添加头部
        root.append(self._create_header_element(header))
        
        # 添加主体
        body = SubElement(root, "Body")
        
        if target_obj and action:
            # 控制指令
            body.append(self._create_target_object_element(target_obj))
            body.append(self._create_action_element(action))
        elif query_parameters:
            # 查询指令
            body.append(self._create_query_element(query_parameters))
        
        # 生成XML字符串用于校验和计算
        temp_xml = tostring(root, encoding='unicode')
        
        # 创建尾部（包含校验和）
        footer = CommandFooter(
            checksum=self._calculate_checksum(temp_xml),
            sender_id=self.sender_id
        )
        
        # 添加尾部
        root.append(self._create_footer_element(footer))
        
        # 格式化输出
        xml_str = tostring(root, encoding='unicode')
        dom = minidom.parseString(xml_str)
        return dom.toprettyxml(indent="  ")[23:]  # 移除XML声明

# 便捷函数
def create_robot_move_command(robot_id: str, x: float, y: float, z: float, speed: float = 1.0) -> str:
    """创建机器人移动指令的便捷函数"""
    generator = XMLCommandGenerator()
    params = {"x": x, "y": y, "z": z, "speed": speed}
    return generator.generate_control_command(
        target_object_id=robot_id,
        target_object_type=ObjectType.ROBOT,
        action_type=ActionType.MOVE,
        parameters=params
    )

def create_sensor_query_command(sensor_id: str, data_type: str = "all", duration: int = 5) -> str:
    """创建传感器查询指令的便捷函数"""
    generator = XMLCommandGenerator()
    params = {
        "SensorID": sensor_id,
        "SensorType": "GENERIC",
        "DataType": data_type,
        "TimeRange": {
            "Duration": duration
        },
        "SampleRate": 10
    }
    return generator.generate_query_command("SENSOR_DATA", params)

def create_emergency_stop_command(target_id: str = "ALL") -> str:
    """创建紧急停止指令的便捷函数"""
    generator = XMLCommandGenerator()
    return generator.generate_control_command(
        target_object_id=target_id,
        target_object_type=ObjectType.SIMULATION,
        action_type=ActionType.STOP,
        priority=Priority.EMERGENCY
    )