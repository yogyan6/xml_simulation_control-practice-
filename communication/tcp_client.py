"""
TCP客户端通信模块
用于通过TCP协议发送XML指令到仿真服务器
"""

import socket
import threading
import time
import logging
from typing import Optional, Callable, Dict, Any

from .protocol import (
    MessageType, ResponseCode, CommunicationHeader, ResponseMessage,
    ProtocolConstants, create_protocol_header, parse_protocol_header,
    create_response_message
)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TCPClient:
    """TCP客户端类"""
    
    def __init__(self, host: str = "localhost", port: int = ProtocolConstants.DEFAULT_TCP_PORT):
        """
        初始化TCP客户端
        
        Args:
            host: 服务器主机地址
            port: 服务器端口
        """
        self.host = host
        self.port = port
        self.socket: Optional[socket.socket] = None
        self.is_connected = False
        self.is_running = False
        self.response_callbacks: Dict[str, Callable] = {}
        self.receive_thread: Optional[threading.Thread] = None
        
    def connect(self, timeout: float = ProtocolConstants.DEFAULT_TIMEOUT) -> bool:
        """
        连接到服务器
        
        Args:
            timeout: 连接超时时间
            
        Returns:
            连接是否成功
        """
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(timeout)
            self.socket.connect((self.host, self.port))
            
            self.is_connected = True
            self.is_running = True
            
            # 启动接收线程
            self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
            self.receive_thread.start()
            
            logger.info(f"成功连接到 {self.host}:{self.port}")
            return True
            
        except Exception as e:
            logger.error(f"连接失败: {e}")
            self.is_connected = False
            return False
    
    def disconnect(self):
        """断开连接"""
        self.is_running = False
        self.is_connected = False
        
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
            self.socket = None
        
        if self.receive_thread:
            self.receive_thread.join(timeout=1.0)
        
        logger.info("已断开连接")
    
    def send_command(self, xml_command: str, wait_response: bool = True, 
                    timeout: float = ProtocolConstants.DEFAULT_TIMEOUT) -> Optional[str]:
        """
        发送XML指令
        
        Args:
            xml_command: XML格式的指令
            wait_response: 是否等待响应
            timeout: 超时时间
            
        Returns:
            服务器响应（如果wait_response=True）
        """
        if not self.is_connected:
            logger.error("未连接到服务器")
            return None
        
        try:
            # 创建协议头部
            header = create_protocol_header(MessageType.COMMAND, xml_command)
            
            # 发送头部和内容
            message = header + xml_command.encode('utf-8')
            self.socket.sendall(message)
            
            logger.info(f"已发送指令，长度: {len(xml_command)} 字符")
            
            if wait_response:
                return self._wait_for_response(timeout)
            
            return "指令已发送"
            
        except Exception as e:
            logger.error(f"发送指令失败: {e}")
            return None
    
    def send_heartbeat(self) -> bool:
        """
        发送心跳包
        
        Returns:
            发送是否成功
        """
        if not self.is_connected:
            return False
        
        try:
            heartbeat_msg = "HEARTBEAT"
            header = create_protocol_header(MessageType.HEARTBEAT, heartbeat_msg)
            message = header + heartbeat_msg.encode('utf-8')
            
            self.socket.sendall(message)
            logger.debug("心跳包已发送")
            return True
            
        except Exception as e:
            logger.error(f"发送心跳包失败: {e}")
            return False
    
    def _receive_loop(self):
        """接收消息的循环"""
        buffer = b""
        
        while self.is_running and self.is_connected:
            try:
                # 设置短超时，以便能够及时退出循环
                self.socket.settimeout(1.0)
                data = self.socket.recv(4096)
                
                if not data:
                    logger.warning("服务器断开连接")
                    break
                
                buffer += data
                
                # 处理完整的消息
                while ProtocolConstants.MESSAGE_DELIMITER in buffer:
                    message_end = buffer.find(ProtocolConstants.MESSAGE_DELIMITER)
                    header_part = buffer[:message_end + len(ProtocolConstants.MESSAGE_DELIMITER)]
                    
                    try:
                        # 解析头部
                        header = parse_protocol_header(header_part)
                        
                        # 检查是否有足够的数据
                        content_start = message_end + len(ProtocolConstants.MESSAGE_DELIMITER)
                        if len(buffer) >= content_start + header.content_length:
                            # 提取内容
                            content = buffer[content_start:content_start + header.content_length]
                            content_str = content.decode(header.encoding)
                            
                            # 处理消息
                            self._handle_received_message(header, content_str)
                            
                            # 移除已处理的消息
                            buffer = buffer[content_start + header.content_length:]
                        else:
                            # 数据不完整，等待更多数据
                            break
                            
                    except Exception as e:
                        logger.error(f"解析消息失败: {e}")
                        buffer = buffer[message_end + len(ProtocolConstants.MESSAGE_DELIMITER):]
                
            except socket.timeout:
                continue
            except Exception as e:
                logger.error(f"接收消息失败: {e}")
                break
        
        self.is_connected = False
    
    def _handle_received_message(self, header: CommunicationHeader, content: str):
        """
        处理接收到的消息
        
        Args:
            header: 消息头部
            content: 消息内容
        """
        logger.info(f"收到消息类型: {header.message_type.value}")
        
        if header.message_type == MessageType.RESPONSE:
            self._handle_response(content)
        elif header.message_type == MessageType.ACK:
            logger.info("收到确认消息")
        elif header.message_type == MessageType.ERROR:
            logger.error(f"收到错误消息: {content}")
    
    def _handle_response(self, content: str):
        """处理响应消息"""
        try:
            import json
            response_data = json.loads(content)
            logger.info(f"收到响应: {response_data}")
        except json.JSONDecodeError:
            logger.warning(f"响应格式不是JSON: {content}")
    
    def _wait_for_response(self, timeout: float) -> Optional[str]:
        """
        等待响应（简单实现）
        
        Args:
            timeout: 超时时间
            
        Returns:
            响应内容
        """
        # 这里简化实现，实际项目中应该使用更复杂的响应匹配机制
        time.sleep(0.1)  # 给服务器一点处理时间
        return "响应已接收（模拟）"

class TCPConnectionManager:
    """TCP连接管理器"""
    
    def __init__(self):
        self.clients: Dict[str, TCPClient] = {}
    
    def create_client(self, name: str, host: str = "localhost", 
                     port: int = ProtocolConstants.DEFAULT_TCP_PORT) -> TCPClient:
        """
        创建TCP客户端
        
        Args:
            name: 客户端名称
            host: 服务器主机
            port: 服务器端口
            
        Returns:
            TCP客户端实例
        """
        client = TCPClient(host, port)
        self.clients[name] = client
        return client
    
    def get_client(self, name: str) -> Optional[TCPClient]:
        """获取指定名称的客户端"""
        return self.clients.get(name)
    
    def disconnect_all(self):
        """断开所有客户端连接"""
        for client in self.clients.values():
            client.disconnect()
        self.clients.clear()

# 全局连接管理器实例
connection_manager = TCPConnectionManager()