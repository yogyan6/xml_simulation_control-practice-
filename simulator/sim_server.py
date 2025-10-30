"""
仿真服务器模块
提供TCP和UDP服务，接收和处理XML格式的仿真控制指令
"""

import socket
import threading
import time
import logging
import sys
import os
from typing import Optional, Dict, Any
import signal


from simulator.command_processor import CommandProcessor
from communication.protocol import (
    MessageType, ResponseCode, ProtocolConstants,
    parse_protocol_header, create_protocol_header
)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class SimulationServer:
    """仿真服务器基类"""
    
    def __init__(self, host: str = "localhost"):
        """
        初始化仿真服务器
        
        Args:
            host: 服务器绑定的主机地址
        """
        self.host = host
        self.is_running = False
        self.command_processor = CommandProcessor()
        
        # 统计信息
        self.stats = {
            "commands_received": 0,
            "commands_processed": 0,
            "errors": 0,
            "start_time": None
        }
    
    def start(self):
        """启动服务器"""
        self.is_running = True
        self.stats["start_time"] = time.time()
        logger.info("仿真服务器已启动")
    
    def stop(self):
        """停止服务器"""
        self.is_running = False
        logger.info("仿真服务器已停止")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取服务器统计信息"""
        uptime = time.time() - self.stats["start_time"] if self.stats["start_time"] else 0
        return {
            **self.stats,
            "uptime_seconds": uptime,
            "is_running": self.is_running
        }

class TCPSimulationServer(SimulationServer):
    """TCP仿真服务器"""
    
    def __init__(self, host: str = "localhost", port: int = ProtocolConstants.DEFAULT_TCP_PORT):
        """
        初始化TCP仿真服务器
        
        Args:
            host: 服务器主机地址
            port: 服务器端口
        """
        super().__init__(host)
        self.port = port
        self.server_socket: Optional[socket.socket] = None
        self.client_threads: Dict[str, threading.Thread] = {}
        
    def start(self):
        """启动TCP服务器"""
        super().start()
        
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            
            logger.info(f"TCP仿真服务器在 {self.host}:{self.port} 上监听")
            
            # 启动接受连接的线程
            accept_thread = threading.Thread(target=self._accept_connections, daemon=True)
            accept_thread.start()
            
        except Exception as e:
            logger.error(f"启动TCP服务器失败: {e}")
            self.is_running = False
    
    def stop(self):
        """停止TCP服务器"""
        super().stop()
        
        if self.server_socket:
            self.server_socket.close()
            self.server_socket = None
        
        # 等待所有客户端线程结束
        for thread in self.client_threads.values():
            thread.join(timeout=1.0)
        
        self.client_threads.clear()
    
    def _accept_connections(self):
        """接受客户端连接"""
        while self.is_running and self.server_socket:
            try:
                client_socket, addr = self.server_socket.accept()
                logger.info(f"新客户端连接: {addr}")
                
                # 为每个客户端创建处理线程
                client_id = f"{addr[0]}:{addr[1]}"
                client_thread = threading.Thread(
                    target=self._handle_client,
                    args=(client_socket, addr),
                    daemon=True
                )
                
                self.client_threads[client_id] = client_thread
                client_thread.start()
                
            except Exception as e:
                if self.is_running:
                    logger.error(f"接受连接失败: {e}")
                break
    
    def _handle_client(self, client_socket: socket.socket, addr):
        """处理客户端连接"""
        client_id = f"{addr[0]}:{addr[1]}"
        buffer = b""
        
        try:
            while self.is_running:
                # 接收数据
                data = client_socket.recv(4096)
                if not data:
                    break
                
                buffer += data
                
                # 处理完整的消息
                while ProtocolConstants.MESSAGE_DELIMITER in buffer:
                    message_end = buffer.find(ProtocolConstants.MESSAGE_DELIMITER)
                    header_part = buffer[:message_end + len(ProtocolConstants.MESSAGE_DELIMITER)]
                    
                    try:
                        # 解析头部
                        header = parse_protocol_header(header_part)
                        
                        # 检查是否有足够的内容数据
                        content_start = message_end + len(ProtocolConstants.MESSAGE_DELIMITER)
                        if len(buffer) >= content_start + header.content_length:
                            # 提取内容
                            content = buffer[content_start:content_start + header.content_length]
                            content_str = content.decode(header.encoding)
                            
                            # 处理消息
                            response = self._process_message(header, content_str)
                            
                            # 发送响应
                            if response:
                                self._send_response(client_socket, response)
                            
                            # 移除已处理的消息
                            buffer = buffer[content_start + header.content_length:]
                        else:
                            # 数据不完整，等待更多数据
                            break
                            
                    except Exception as e:
                        logger.error(f"处理消息失败: {e}")
                        buffer = buffer[message_end + len(ProtocolConstants.MESSAGE_DELIMITER):]
                        self.stats["errors"] += 1
                        
        except Exception as e:
            logger.error(f"处理客户端 {client_id} 失败: {e}")
        finally:
            client_socket.close()
            if client_id in self.client_threads:
                del self.client_threads[client_id]
            logger.info(f"客户端 {client_id} 断开连接")
    
    def _process_message(self, header, content: str) -> Optional[str]:
        """处理接收到的消息"""
        self.stats["commands_received"] += 1
        
        try:
            if header.message_type == MessageType.COMMAND:
                # 处理XML指令
                response = self.command_processor.process_xml_command(content)
                self.stats["commands_processed"] += 1
                return response
                
            elif header.message_type == MessageType.HEARTBEAT:
                # 响应心跳
                logger.debug("收到心跳包")
                return '{"code": 200, "message": "HEARTBEAT_ACK"}'
                
            else:
                logger.warning(f"不支持的消息类型: {header.message_type}")
                return '{"code": 400, "message": "不支持的消息类型"}'
                
        except Exception as e:
            logger.error(f"处理消息失败: {e}")
            self.stats["errors"] += 1
            return f'{{"code": 500, "message": "处理失败: {str(e)}"}}'
    
    def _send_response(self, client_socket: socket.socket, response: str):
        """发送响应"""
        try:
            # 创建响应头部
            header = create_protocol_header(MessageType.RESPONSE, response)
            
            # 发送头部和内容
            message = header + response.encode('utf-8')
            client_socket.sendall(message)
            
        except Exception as e:
            logger.error(f"发送响应失败: {e}")

class UDPSimulationServer(SimulationServer):
    """UDP仿真服务器"""
    
    def __init__(self, host: str = "localhost", port: int = ProtocolConstants.DEFAULT_UDP_PORT):
        """
        初始化UDP仿真服务器
        
        Args:
            host: 服务器主机地址
            port: 服务器端口
        """
        super().__init__(host)
        self.port = port
        self.server_socket: Optional[socket.socket] = None
        self.receive_thread: Optional[threading.Thread] = None
    
    def start(self):
        """启动UDP服务器"""
        super().start()
        
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.server_socket.bind((self.host, self.port))
            
            logger.info(f"UDP仿真服务器在 {self.host}:{self.port} 上监听")
            
            # 启动接收线程
            self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
            self.receive_thread.start()
            
        except Exception as e:
            logger.error(f"启动UDP服务器失败: {e}")
            self.is_running = False
    
    def stop(self):
        """停止UDP服务器"""
        super().stop()
        
        if self.server_socket:
            self.server_socket.close()
            self.server_socket = None
        
        if self.receive_thread:
            self.receive_thread.join(timeout=1.0)
    
    def _receive_loop(self):
        """UDP接收循环"""
        while self.is_running and self.server_socket:
            try:
                # 设置短超时，以便能够及时退出循环
                self.server_socket.settimeout(1.0)
                data, addr = self.server_socket.recvfrom(ProtocolConstants.MAX_MESSAGE_SIZE)
                
                if data:
                    # 在新线程中处理消息，避免阻塞接收
                    threading.Thread(
                        target=self._handle_udp_message,
                        args=(data, addr),
                        daemon=True
                    ).start()
                    
            except socket.timeout:
                continue
            except Exception as e:
                if self.is_running:
                    logger.error(f"UDP接收失败: {e}")
                break
    
    def _handle_udp_message(self, data: bytes, addr):
        """处理UDP消息"""
        self.stats["commands_received"] += 1
        
        try:
            # 查找消息分隔符
            delimiter_pos = data.find(ProtocolConstants.MESSAGE_DELIMITER)
            
            if delimiter_pos == -1:
                logger.warning(f"从 {addr} 收到无效格式的UDP消息")
                return
            
            # 分离头部和内容
            header_part = data[:delimiter_pos + len(ProtocolConstants.MESSAGE_DELIMITER)]
            content_part = data[delimiter_pos + len(ProtocolConstants.MESSAGE_DELIMITER):]
            
            # 解析头部
            header = parse_protocol_header(header_part)
            content = content_part.decode(header.encoding)
            
            # 处理消息
            response = self._process_udp_message(header, content)
            
            # 发送响应
            if response and self.server_socket:
                self._send_udp_response(response, addr)
                
        except Exception as e:
            logger.error(f"处理UDP消息失败: {e}")
            self.stats["errors"] += 1
    
    def _process_udp_message(self, header, content: str) -> Optional[str]:
        """处理UDP消息内容"""
        try:
            if header.message_type == MessageType.COMMAND:
                # 处理XML指令
                response = self.command_processor.process_xml_command(content)
                self.stats["commands_processed"] += 1
                return response
                
            elif header.message_type == MessageType.HEARTBEAT:
                # 响应心跳
                logger.debug("收到UDP心跳包")
                return '{"code": 200, "message": "UDP_HEARTBEAT_ACK"}'
                
            else:
                logger.warning(f"不支持的UDP消息类型: {header.message_type}")
                return '{"code": 400, "message": "不支持的消息类型"}'
                
        except Exception as e:
            logger.error(f"处理UDP消息失败: {e}")
            return f'{{"code": 500, "message": "处理失败: {str(e)}"}}'
    
    def _send_udp_response(self, response: str, addr):
        """发送UDP响应"""
        try:
            # 创建响应头部
            header = create_protocol_header(MessageType.RESPONSE, response)
            
            # 发送响应
            message = header + response.encode('utf-8')
            self.server_socket.sendto(message, addr)
            
        except Exception as e:
            logger.error(f"发送UDP响应失败: {e}")

class MultiProtocolServer:
    """多协议仿真服务器"""
    
    def __init__(self, host: str = "localhost", 
                 tcp_port: int = ProtocolConstants.DEFAULT_TCP_PORT,
                 udp_port: int = ProtocolConstants.DEFAULT_UDP_PORT):
        """
        初始化多协议服务器
        
        Args:
            host: 服务器主机地址
            tcp_port: TCP端口
            udp_port: UDP端口
        """
        self.tcp_server = TCPSimulationServer(host, tcp_port)
        self.udp_server = UDPSimulationServer(host, udp_port)
        self.is_running = False
    
    def start(self):
        """启动所有服务器"""
        logger.info("启动多协议仿真服务器...")
        
        self.tcp_server.start()
        self.udp_server.start()
        self.is_running = True
        
        logger.info("多协议仿真服务器已启动")
    
    def stop(self):
        """停止所有服务器"""
        logger.info("停止多协议仿真服务器...")
        
        self.tcp_server.stop()
        self.udp_server.stop()
        self.is_running = False
        
        logger.info("多协议仿真服务器已停止")
    
    def get_combined_stats(self) -> Dict[str, Any]:
        """获取合并的统计信息"""
        tcp_stats = self.tcp_server.get_stats()
        udp_stats = self.udp_server.get_stats()
        
        return {
            "tcp": tcp_stats,
            "udp": udp_stats,
            "total": {
                "commands_received": tcp_stats["commands_received"] + udp_stats["commands_received"],
                "commands_processed": tcp_stats["commands_processed"] + udp_stats["commands_processed"],
                "errors": tcp_stats["errors"] + udp_stats["errors"],
                "is_running": self.is_running
            }
        }

def main():
    """主函数，启动仿真服务器"""
    # 创建多协议服务器
    server = MultiProtocolServer()
    
    # 设置信号处理器，优雅关闭
    def signal_handler(signum, frame):
        logger.info("收到终止信号，正在关闭服务器...")
        server.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # 启动服务器
        server.start()
        
        # 主循环
        while server.is_running:
            time.sleep(1)
            
            # 每10秒打印一次统计信息
            if int(time.time()) % 10 == 0:
                stats = server.get_combined_stats()
                logger.info(f"服务器统计: {stats['total']}")
    
    except KeyboardInterrupt:
        logger.info("用户中断，正在关闭服务器...")
    finally:
        server.stop()

if __name__ == "__main__":
    main()