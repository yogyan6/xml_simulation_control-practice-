"""
UDP客户端通信模块
用于通过UDP协议发送XML指令到仿真服务器
"""

import socket
import threading
import time
import logging
from typing import Optional, Tuple

from .protocol import (
    MessageType, ResponseCode, ProtocolConstants,
    create_protocol_header
)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class UDPClient:
    """UDP客户端类"""
    
    def __init__(self, host: str = "localhost", port: int = ProtocolConstants.DEFAULT_UDP_PORT):
        """
        初始化UDP客户端
        
        Args:
            host: 服务器主机地址
            port: 服务器端口
        """
        self.host = host
        self.port = port
        self.socket: Optional[socket.socket] = None
        self.is_running = False
        self.receive_thread: Optional[threading.Thread] = None
        
    def start(self) -> bool:
        """
        启动UDP客户端
        
        Returns:
            启动是否成功
        """
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            # UDP不需要连接，但可以设置默认目标
            self.is_running = True
            
            # 启动接收线程
            self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
            self.receive_thread.start()
            
            logger.info(f"UDP客户端已启动，目标: {self.host}:{self.port}")
            return True
            
        except Exception as e:
            logger.error(f"启动UDP客户端失败: {e}")
            return False
    
    def stop(self):
        """停止UDP客户端"""
        self.is_running = False
        
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
            self.socket = None
        
        if self.receive_thread:
            self.receive_thread.join(timeout=1.0)
        
        logger.info("UDP客户端已停止")
    
    def send_command(self, xml_command: str, 
                    target_host: Optional[str] = None,
                    target_port: Optional[int] = None) -> bool:
        """
        发送XML指令
        
        Args:
            xml_command: XML格式的指令
            target_host: 目标主机（可选，默认使用初始化时的host）
            target_port: 目标端口（可选，默认使用初始化时的port）
            
        Returns:
            发送是否成功
        """
        if not self.is_running or not self.socket:
            logger.error("UDP客户端未启动")
            return False
        
        host = target_host or self.host
        port = target_port or self.port
        
        try:
            # 创建协议头部
            header = create_protocol_header(MessageType.COMMAND, xml_command)
            
            # UDP消息包含头部和内容
            message = header + xml_command.encode('utf-8')
            
            # 检查消息大小
            if len(message) > ProtocolConstants.MAX_MESSAGE_SIZE:
                logger.error(f"消息过大: {len(message)} 字节")
                return False
            
            # 发送消息
            self.socket.sendto(message, (host, port))
            
            logger.info(f"已通过UDP发送指令到 {host}:{port}，长度: {len(xml_command)} 字符")
            return True
            
        except Exception as e:
            logger.error(f"UDP发送指令失败: {e}")
            return False
    
    def send_broadcast(self, xml_command: str, port: Optional[int] = None) -> bool:
        """
        广播发送XML指令
        
        Args:
            xml_command: XML格式的指令
            port: 目标端口
            
        Returns:
            发送是否成功
        """
        if not self.is_running or not self.socket:
            logger.error("UDP客户端未启动")
            return False
        
        try:
            # 启用广播
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            
            target_port = port or self.port
            
            # 创建协议头部
            header = create_protocol_header(MessageType.COMMAND, xml_command)
            message = header + xml_command.encode('utf-8')
            
            # 广播发送
            self.socket.sendto(message, ('<broadcast>', target_port))
            
            logger.info(f"已广播发送指令到端口 {target_port}")
            return True
            
        except Exception as e:
            logger.error(f"UDP广播发送失败: {e}")
            return False
    
    def send_heartbeat(self, target_host: Optional[str] = None,
                      target_port: Optional[int] = None) -> bool:
        """
        发送心跳包
        
        Args:
            target_host: 目标主机
            target_port: 目标端口
            
        Returns:
            发送是否成功
        """
        if not self.is_running or not self.socket:
            return False
        
        host = target_host or self.host
        port = target_port or self.port
        
        try:
            heartbeat_msg = "HEARTBEAT"
            header = create_protocol_header(MessageType.HEARTBEAT, heartbeat_msg)
            message = header + heartbeat_msg.encode('utf-8')
            
            self.socket.sendto(message, (host, port))
            logger.debug(f"心跳包已发送到 {host}:{port}")
            return True
            
        except Exception as e:
            logger.error(f"发送心跳包失败: {e}")
            return False
    
    def bind_local_port(self, local_port: int) -> bool:
        """
        绑定本地端口用于接收响应
        
        Args:
            local_port: 本地端口
            
        Returns:
            绑定是否成功
        """
        if not self.socket:
            return False
        
        try:
            self.socket.bind(('', local_port))
            logger.info(f"已绑定本地端口: {local_port}")
            return True
            
        except Exception as e:
            logger.error(f"绑定本地端口失败: {e}")
            return False
    
    def _receive_loop(self):
        """接收消息的循环"""
        while self.is_running and self.socket:
            try:
                # 设置短超时，以便能够及时退出循环
                self.socket.settimeout(1.0)
                data, addr = self.socket.recvfrom(ProtocolConstants.MAX_MESSAGE_SIZE)
                
                if data:
                    self._handle_received_data(data, addr)
                
            except socket.timeout:
                continue
            except Exception as e:
                if self.is_running:  # 只有在运行时才记录错误
                    logger.error(f"UDP接收消息失败: {e}")
                break
    
    def _handle_received_data(self, data: bytes, addr: Tuple[str, int]):
        """
        处理接收到的数据
        
        Args:
            data: 接收到的数据
            addr: 发送方地址
        """
        try:
            # 查找消息分隔符
            delimiter_pos = data.find(ProtocolConstants.MESSAGE_DELIMITER)
            
            if delimiter_pos == -1:
                logger.warning(f"从 {addr} 收到无效格式的消息")
                return
            
            # 分离头部和内容
            header_part = data[:delimiter_pos + len(ProtocolConstants.MESSAGE_DELIMITER)]
            content_part = data[delimiter_pos + len(ProtocolConstants.MESSAGE_DELIMITER):]
            
            # 解析内容
            content = content_part.decode('utf-8')
            
            logger.info(f"从 {addr} 收到UDP消息: {content[:100]}...")
            
        except Exception as e:
            logger.error(f"处理UDP消息失败: {e}")

class UDPMulticastClient(UDPClient):
    """UDP组播客户端"""
    
    def __init__(self, multicast_group: str = "224.1.1.1", 
                 port: int = ProtocolConstants.DEFAULT_UDP_PORT):
        """
        初始化UDP组播客户端
        
        Args:
            multicast_group: 组播地址
            port: 端口
        """
        super().__init__(multicast_group, port)
        self.multicast_group = multicast_group
        
    def start(self) -> bool:
        """启动组播客户端"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            
            # 设置组播TTL
            self.socket.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
            
            self.is_running = True
            
            # 启动接收线程
            self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
            self.receive_thread.start()
            
            logger.info(f"UDP组播客户端已启动，组播地址: {self.multicast_group}:{self.port}")
            return True
            
        except Exception as e:
            logger.error(f"启动UDP组播客户端失败: {e}")
            return False
    
    def join_multicast_group(self) -> bool:
        """加入组播组"""
        if not self.socket:
            return False
        
        try:
            import struct
            
            # 绑定到组播端口
            self.socket.bind(('', self.port))
            
            # 加入组播组
            mreq = struct.pack("4sl", socket.inet_aton(self.multicast_group), socket.INADDR_ANY)
            self.socket.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
            
            logger.info(f"已加入组播组: {self.multicast_group}")
            return True
            
        except Exception as e:
            logger.error(f"加入组播组失败: {e}")
            return False