"""
通信测试模块：测试TCP和UDP通信的可靠性和性能
"""

import sys
import os
import time
import threading
import unittest
from unittest.mock import patch, MagicMock

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from xml_commands.command_generator import XMLCommandGenerator
from xml_commands.command_types import ObjectType, ActionType, Priority
from communication.tcp_client import TCPClient
from communication.udp_client import UDPClient
from communication.protocol import MessageType, ResponseCode
from simulator.sim_server import MultiProtocolServer

class CommunicationTester:
    """通信测试器"""
    
    def __init__(self):
        self.generator = XMLCommandGenerator(sender_id="TEST_CLIENT")
        self.test_results = []
    
    def test_tcp_connection(self, host="localhost", port=8888):
        """测试TCP连接"""
        print(f"测试TCP连接到 {host}:{port}...")
        
        client = TCPClient(host, port)
        
        # 测试连接
        start_time = time.time()
        connected = client.connect(timeout=5.0)
        connection_time = time.time() - start_time
        
        result = {
            "test": "TCP连接",
            "success": connected,
            "connection_time": connection_time,
            "details": f"连接耗时: {connection_time:.3f}秒"
        }
        
        if connected:
            result["details"] += ", 连接成功"
            client.disconnect()
        else:
            result["details"] += ", 连接失败"
        
        self.test_results.append(result)
        return connected
    
    def test_tcp_command_sending(self, host="localhost", port=8888, command_count=10):
        """测试TCP指令发送"""
        print(f"测试TCP发送 {command_count} 个指令...")
        
        client = TCPClient(host, port)
        
        if not client.connect():
            result = {
                "test": "TCP指令发送",
                "success": False,
                "details": "无法连接到服务器"
            }
            self.test_results.append(result)
            return False
        
        try:
            successful_sends = 0
            total_time = 0
            
            for i in range(command_count):
                # 生成测试指令
                cmd = self.generator.generate_control_command(
                    target_object_id=f"TEST_ROBOT_{i:03d}",
                    target_object_type=ObjectType.ROBOT,
                    action_type=ActionType.MOVE,
                    parameters={"x": i * 1.0, "y": i * 0.5, "z": 0.0, "speed": 1.0}
                )
                
                # 发送指令并测量时间
                start_time = time.time()
                response = client.send_command(cmd, wait_response=True, timeout=5.0)
                send_time = time.time() - start_time
                
                total_time += send_time
                
                if response:
                    successful_sends += 1
                
                # 避免发送过快
                time.sleep(0.1)
            
            success_rate = successful_sends / command_count
            avg_time = total_time / command_count
            
            result = {
                "test": "TCP指令发送",
                "success": success_rate > 0.8,  # 80%成功率算通过
                "success_rate": success_rate,
                "avg_response_time": avg_time,
                "details": f"成功率: {success_rate:.1%}, 平均响应时间: {avg_time:.3f}秒"
            }
            
            self.test_results.append(result)
            return result["success"]
        
        finally:
            client.disconnect()
    
    def test_udp_communication(self, host="localhost", port=8889, command_count=5):
        """测试UDP通信"""
        print(f"测试UDP发送 {command_count} 个指令...")
        
        client = UDPClient(host, port)
        
        if not client.start():
            result = {
                "test": "UDP通信",
                "success": False,
                "details": "UDP客户端启动失败"
            }
            self.test_results.append(result)
            return False
        
        try:
            successful_sends = 0
            
            for i in range(command_count):
                # 生成测试指令
                cmd = self.generator.generate_control_command(
                    target_object_id=f"UDP_TEST_ROBOT_{i}",
                    target_object_type=ObjectType.ROBOT,
                    action_type=ActionType.START
                )
                
                # 发送UDP指令
                success = client.send_command(cmd)
                
                if success:
                    successful_sends += 1
                
                time.sleep(0.2)
            
            success_rate = successful_sends / command_count
            
            result = {
                "test": "UDP通信",
                "success": success_rate > 0.8,
                "success_rate": success_rate,
                "details": f"成功率: {success_rate:.1%}"
            }
            
            self.test_results.append(result)
            return result["success"]
        
        finally:
            client.stop()
    
    def test_concurrent_connections(self, connection_count=5):
        """测试并发连接"""
        print(f"测试 {connection_count} 个并发TCP连接...")
        
        def test_single_connection(client_id):
            """单个连接测试"""
            client = TCPClient("localhost", 8888)
            success = False
            
            try:
                if client.connect():
                    # 发送一个测试指令
                    cmd = self.generator.generate_status_command()
                    response = client.send_command(cmd)
                    success = response is not None
                    
            except Exception as e:
                print(f"客户端 {client_id} 发生错误: {e}")
            finally:
                client.disconnect()
            
            return success
        
        # 使用线程模拟并发连接
        threads = []
        results = []
        
        def worker(client_id):
            result = test_single_connection(client_id)
            results.append(result)
        
        start_time = time.time()
        
        for i in range(connection_count):
            thread = threading.Thread(target=worker, args=(i,))
            threads.append(thread)
            thread.start()
        
        # 等待所有线程完成
        for thread in threads:
            thread.join()
        
        total_time = time.time() - start_time
        success_count = sum(results)
        success_rate = success_count / connection_count
        
        result = {
            "test": "并发连接",
            "success": success_rate > 0.8,
            "success_rate": success_rate,
            "total_time": total_time,
            "details": f"成功率: {success_rate:.1%}, 总耗时: {total_time:.3f}秒"
        }
        
        self.test_results.append(result)
        return result["success"]
    
    def test_large_command(self):
        """测试大型指令"""
        print("测试发送大型XML指令...")
        
        client = TCPClient("localhost", 8888)
        
        if not client.connect():
            result = {
                "test": "大型指令",
                "success": False,
                "details": "无法连接到服务器"
            }
            self.test_results.append(result)
            return False
        
        try:
            # 创建一个包含大量参数的指令
            large_parameters = {f"param_{i}": f"value_{i}" * 100 for i in range(50)}
            
            cmd = self.generator.generate_control_command(
                target_object_id="LARGE_TEST_ROBOT",
                target_object_type=ObjectType.ROBOT,
                action_type=ActionType.MOVE,
                parameters=large_parameters
            )
            
            # 测量指令大小
            cmd_size = len(cmd.encode('utf-8'))
            
            start_time = time.time()
            response = client.send_command(cmd, wait_response=True, timeout=10.0)
            send_time = time.time() - start_time
            
            success = response is not None
            
            result = {
                "test": "大型指令",
                "success": success,
                "command_size": cmd_size,
                "send_time": send_time,
                "details": f"指令大小: {cmd_size} 字节, 发送时间: {send_time:.3f}秒"
            }
            
            self.test_results.append(result)
            return success
        
        finally:
            client.disconnect()
    
    def test_error_scenarios(self):
        """测试错误场景"""
        print("测试错误处理场景...")
        
        # 测试1: 连接到不存在的端口
        client = TCPClient("localhost", 9999)
        connected = client.connect(timeout=2.0)
        
        error_test_1 = {
            "test": "错误场景-无效端口",
            "success": not connected,  # 应该连接失败
            "details": "连接到不存在的端口应该失败"
        }
        self.test_results.append(error_test_1)
        
        # 测试2: 发送无效XML
        client = TCPClient("localhost", 8888)
        if client.connect():
            try:
                invalid_xml = "<invalid><xml>not closed"
                response = client.send_command(invalid_xml, timeout=3.0)
                
                # 应该收到错误响应
                error_test_2 = {
                    "test": "错误场景-无效XML",
                    "success": response is not None,  # 应该有响应，即使是错误响应
                    "details": f"无效XML响应: {response}"
                }
                self.test_results.append(error_test_2)
                
            finally:
                client.disconnect()
        
        return True
    
    def run_all_tests(self):
        """运行所有测试"""
        print("=" * 50)
        print("开始通信测试...")
        print("=" * 50)
        
        # 清空之前的结果
        self.test_results = []
        
        # 运行各项测试
        tests = [
            ("TCP连接测试", self.test_tcp_connection),
            ("TCP指令发送测试", lambda: self.test_tcp_command_sending(command_count=5)),
            ("UDP通信测试", self.test_udp_communication),
            ("并发连接测试", lambda: self.test_concurrent_connections(connection_count=3)),
            ("大型指令测试", self.test_large_command),
            ("错误场景测试", self.test_error_scenarios)
        ]
        
        for test_name, test_func in tests:
            print(f"\\n执行: {test_name}")
            try:
                test_func()
            except Exception as e:
                print(f"测试 {test_name} 发生异常: {e}")
                self.test_results.append({
                    "test": test_name,
                    "success": False,
                    "details": f"异常: {str(e)}"
                })
            
            time.sleep(1)  # 测试间隔
    
    def print_test_summary(self):
        """打印测试总结"""
        print("\\n" + "=" * 50)
        print("测试结果总结")
        print("=" * 50)
        
        total_tests = len(self.test_results)
        successful_tests = sum(1 for result in self.test_results if result["success"])
        
        print(f"总测试数: {total_tests}")
        print(f"成功测试: {successful_tests}")
        print(f"失败测试: {total_tests - successful_tests}")
        print(f"成功率: {successful_tests/total_tests:.1%}")
        
        print("\\n详细结果:")
        for result in self.test_results:
            status = "✓" if result["success"] else "✗"
            print(f"  {status} {result['test']}: {result['details']}")
        
        return successful_tests == total_tests

def start_test_server():
    """启动测试服务器"""
    print("启动测试服务器...")
    server = MultiProtocolServer()
    
    def run_server():
        server.start()
        time.sleep(120)  # 运行2分钟
        server.stop()
    
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    
    # 等待服务器启动
    time.sleep(3)
    return server

def main():
    """主函数"""
    print("XML仿真控制系统 - 通信测试")
    
    # 启动测试服务器
    server = start_test_server()
    
    try:
        # 创建测试器并运行测试
        tester = CommunicationTester()
        tester.run_all_tests()
        
        # 打印结果
        all_passed = tester.print_test_summary()
        
        if all_passed:
            print("\\n🎉 所有测试通过！")
        else:
            print("\\n⚠️  部分测试失败，请检查详细结果")
        
        # 显示服务器统计
        stats = server.get_combined_stats()
        print("\\n服务器统计信息:")
        print(f"  TCP处理指令: {stats['tcp']['commands_processed']}")
        print(f"  UDP处理指令: {stats['udp']['commands_processed']}")
        print(f"  总错误数: {stats['total']['errors']}")
    
    except KeyboardInterrupt:
        print("\\n测试被用户中断")
    except Exception as e:
        print(f"测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        server.stop()
        print("测试服务器已停止")

if __name__ == "__main__":
    main()