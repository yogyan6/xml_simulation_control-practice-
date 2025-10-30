"""
通信协议定义模块
定义通信的标准格式和协议
"""

from enum import Enum
from dataclasses import dataclass
from typing import Optional, Dict, Any

class MessageType(Enum):
    """消息类型"""
    COMMAND = "COMMAND"
    RESPONSE = "RESPONSE"
    ACK = "ACK"
    NACK = "NACK"
    ERROR = "ERROR"
    HEARTBEAT = "HEARTBEAT"

class ResponseCode(Enum):
    """响应码"""
    SUCCESS = 200
    ACCEPTED = 202
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    NOT_FOUND = 404
    INTERNAL_ERROR = 500
    SERVICE_UNAVAILABLE = 503

@dataclass
class CommunicationHeader:
    """通信消息头部"""
    message_type: MessageType
    content_length: int
    encoding: str = "utf-8"
    protocol_version: str = "1.0"

@dataclass
class ResponseMessage:
    """响应消息结构"""
    response_code: ResponseCode
    message: str
    data: Optional[Dict[str, Any]] = None
    request_id: Optional[str] = None

class ProtocolConstants:
    """协议常量"""
    # 消息分隔符
    MESSAGE_DELIMITER = b"\\r\\n\\r\\n"
    
    # 超时设置（秒）
    DEFAULT_TIMEOUT = 30
    HEARTBEAT_INTERVAL = 60
    
    # 消息大小限制
    MAX_MESSAGE_SIZE = 1024 * 1024  # 1MB
    
    # 重试设置
    MAX_RETRIES = 3
    RETRY_DELAY = 1.0
    
    # 默认端口
    DEFAULT_TCP_PORT = 8888
    DEFAULT_UDP_PORT = 8889

def create_protocol_header(message_type: MessageType, content: str) -> bytes:
    """
    创建协议头部
    
    Args:
        message_type: 消息类型
        content: 消息内容
        
    Returns:
        协议头部字节串
    """
    header_dict = {
        "Type": message_type.value,
        "Content-Length": str(len(content.encode('utf-8'))),
        "Encoding": "utf-8",
        "Protocol-Version": "1.0"
    }
    
    header_lines = [f"{key}: {value}" for key, value in header_dict.items()]
    header_str = "\\r\\n".join(header_lines) + "\\r\\n\\r\\n"
    
    return header_str.encode('utf-8')

def parse_protocol_header(header_bytes: bytes) -> CommunicationHeader:
    """
    解析协议头部
    
    Args:
        header_bytes: 头部字节串
        
    Returns:
        通信头部对象
    """
    header_str = header_bytes.decode('utf-8')
    lines = header_str.strip().split('\\r\\n')
    
    header_dict = {}
    for line in lines:
        if ':' in line:
            key, value = line.split(':', 1)
            header_dict[key.strip()] = value.strip()
    
    return CommunicationHeader(
        message_type=MessageType(header_dict.get('Type', 'COMMAND')),
        content_length=int(header_dict.get('Content-Length', '0')),
        encoding=header_dict.get('Encoding', 'utf-8'),
        protocol_version=header_dict.get('Protocol-Version', '1.0')
    )

def create_response_message(code: ResponseCode, message: str, 
                          data: Optional[Dict[str, Any]] = None,
                          request_id: Optional[str] = None) -> str:
    """
    创建响应消息
    
    Args:
        code: 响应码
        message: 响应消息
        data: 附加数据
        request_id: 请求ID
        
    Returns:
        JSON格式的响应消息
    """
    import json
    
    response = {
        "code": code.value,
        "message": message,
        "timestamp": __import__('datetime').datetime.now().isoformat(),
    }
    
    if data:
        response["data"] = data
    if request_id:
        response["request_id"] = request_id
    
    return json.dumps(response, ensure_ascii=False, indent=2)