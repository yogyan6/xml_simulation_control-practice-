"""
高级示例：演示复杂的XML仿真控制场景
包括多客户端、异步通信、错误处理、性能测试等
"""

import sys
import os
import time
import threading
import asyncio
import random
from concurrent.futures import ThreadPoolExecutor
import json

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from xml_commands.command_generator import XMLCommandGenerator
from xml_commands.command_types import ObjectType, ActionType, Priority
from communication.tcp_client import TCPClient, TCPConnectionManager
from communication.udp_client import UDPClient
from simulator.sim_server import MultiProtocolServer

class AdvancedSimulationController:
    """高级仿真控制器"""
    
    def __init__(self, controller_id: str):
        self.controller_id = controller_id
        self.generator = XMLCommandGenerator(sender_id=controller_id)
        self.tcp_client = TCPClient()
        self.udp_client = UDPClient()
        self.is_connected = False
        self.command_queue = []
        self.results = []
        
    def connect(self) -> bool:
        """连接到仿真服务器"""
        self.is_connected = self.tcp_client.connect()
        if self.is_connected:
            self.udp_client.start()
        return self.is_connected
    
    def disconnect(self):
        """断开连接"""
        if self.tcp_client:
            self.tcp_client.disconnect()
        if self.udp_client:
            self.udp_client.stop()
        self.is_connected = False
    
    def queue_command(self, command_func, *args, **kwargs):
        """将指令加入队列"""
        self.command_queue.append((command_func, args, kwargs))
    
    def execute_queued_commands(self, use_tcp: bool = True):
        """执行队列中的所有指令"""
        results = []
        client = self.tcp_client if use_tcp else self.udp_client
        
        for command_func, args, kwargs in self.command_queue:
            try:
                cmd = command_func(*args, **kwargs)
                if use_tcp:
                    response = client.send_command(cmd)
                else:
                    success = client.send_command(cmd)
                    response = "UDP指令已发送" if success else "UDP发送失败"
                
                results.append({
                    "command": command_func.__name__,
                    "success": True,
                    "response": response
                })
            except Exception as e:
                results.append({
                    "command": command_func.__name__,
                    "success": False,
                    "error": str(e)
                })
        
        self.command_queue.clear()
        self.results.extend(results)
        return results

def demo_multi_client_scenario():
    """演示多客户端场景"""
    print("=== 多客户端协同演示 ===")
    
    # 创建多个控制器
    controllers = [
        AdvancedSimulationController(f"CONTROLLER_{i}")
        for i in range(1, 4)
    ]
    
    # 连接所有控制器
    connected_controllers = []
    for controller in controllers:
        if controller.connect():
            connected_controllers.append(controller)
            print(f"{controller.controller_id} 连接成功")
        else:
            print(f"{controller.controller_id} 连接失败")
    
    if not connected_controllers:
        print("没有控制器连接成功！")
        return
    
    try:
        # 场景：多客户端同时控制不同机器人
        robot_tasks = [
            ("ROBOT_001", 10.0, 0.0, 0.0),
            ("ROBOT_002", 0.0, 10.0, 0.0),
            ("ROBOT_003", 10.0, 10.0, 0.0)
        ]
        
        def control_robot(controller, robot_id, x, y, z):
            """控制单个机器人的函数"""
            try:
                # 启动机器人
                start_cmd = controller.generator.generate_control_command(
                    target_object_id=robot_id,
                    target_object_type=ObjectType.ROBOT,
                    action_type=ActionType.START
                )
                
                # 移动机器人
                move_cmd = controller.generator.generate_control_command(
                    target_object_id=robot_id,
                    target_object_type=ObjectType.ROBOT,
                    action_type=ActionType.MOVE,
                    parameters={"x": x, "y": y, "z": z, "speed": 2.0}
                )
                
                # 发送指令
                start_resp = controller.tcp_client.send_command(start_cmd)
                time.sleep(0.5)
                move_resp = controller.tcp_client.send_command(move_cmd)
                
                print(f"{controller.controller_id} 控制 {robot_id}: 启动={start_resp is not None}, 移动={move_resp is not None}")
                
            except Exception as e:
                print(f"{controller.controller_id} 控制 {robot_id} 失败: {e}")
        
        # 使用线程池并行执行
        with ThreadPoolExecutor(max_workers=len(connected_controllers)) as executor:
            futures = []
            for controller, (robot_id, x, y, z) in zip(connected_controllers, robot_tasks):
                future = executor.submit(control_robot, controller, robot_id, x, y, z)
                futures.append(future)
            
            # 等待所有任务完成
            for future in futures:
                future.result()
        
        time.sleep(2)
        
        # 查询所有机器人状态
        if connected_controllers:
            status_cmd = connected_controllers[0].generator.generate_status_command()
            response = connected_controllers[0].tcp_client.send_command(status_cmd)
            print(f"最终状态查询: {response}")
    
    finally:
        # 断开所有连接
        for controller in connected_controllers:
            controller.disconnect()

def demo_performance_test():
    """演示性能测试"""
    print("\n=== 性能测试演示 ===")
    
    controller = AdvancedSimulationController("PERF_TEST")
    if not controller.connect():
        print("无法连接到服务器进行性能测试")
        return
    
    try:
        # 测试1：大批量指令发送
        print("测试1: 发送100个指令的性能...")
        start_time = time.time()
        
        for i in range(100):
            cmd = controller.generator.generate_control_command(
                target_object_id=f"ROBOT_{i:03d}",
                target_object_type=ObjectType.ROBOT,
                action_type=ActionType.MOVE,
                parameters={
                    "x": random.uniform(0, 100),
                    "y": random.uniform(0, 100),
                    "z": 0.0,
                    "speed": random.uniform(0.5, 3.0)
                }
            )
            controller.tcp_client.send_command(cmd, wait_response=False)
        
        elapsed_time = time.time() - start_time
        print(f"发送100个指令耗时: {elapsed_time:.2f}秒, 平均每个指令: {elapsed_time/100*1000:.1f}毫秒")
        
        # 测试2：并发发送
        print("\n测试2: 并发发送性能...")
        
        def send_batch_commands(batch_id, count):
            """发送一批指令"""
            batch_controller = AdvancedSimulationController(f"BATCH_{batch_id}")
            if batch_controller.connect():
                start = time.time()
                for i in range(count):
                    cmd = batch_controller.generator.generate_control_command(
                        target_object_id=f"BATCH_{batch_id}_ROBOT_{i}",
                        target_object_type=ObjectType.ROBOT,
                        action_type=ActionType.START
                    )
                    batch_controller.tcp_client.send_command(cmd, wait_response=False)
                
                elapsed = time.time() - start
                print(f"批次 {batch_id}: {count}个指令, 耗时 {elapsed:.2f}秒")
                batch_controller.disconnect()
        
        # 启动多个并发批次
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = []
            for batch_id in range(5):
                future = executor.submit(send_batch_commands, batch_id, 20)
                futures.append(future)
            
            for future in futures:
                future.result()
    
    finally:
        controller.disconnect()

def demo_error_handling():
    """演示错误处理"""
    print("\n=== 错误处理演示 ===")
    
    controller = AdvancedSimulationController("ERROR_TEST")
    
    # 测试连接错误
    print("1. 测试连接到不存在的服务器...")
    controller.tcp_client.host = "nonexistent.server"
    controller.tcp_client.port = 9999
    
    if not controller.connect():
        print("   预期的连接失败 ✓")
    
    # 重新连接到正确的服务器
    controller.tcp_client.host = "localhost"
    controller.tcp_client.port = 8888
    
    if controller.connect():
        print("2. 测试发送无效XML...")
        try:
            # 发送无效的XML
            invalid_xml = "<InvalidXML><NotClosed>"
            response = controller.tcp_client.send_command(invalid_xml)
            print(f"   无效XML响应: {response}")
        except Exception as e:
            print(f"   捕获到预期错误: {e}")
        
        print("3. 测试不支持的指令类型...")
        try:
            # 创建包含不支持指令的XML
            unsupported_cmd = """<?xml version="1.0" encoding="UTF-8"?>
            <SimCommand>
                <Header>
                    <CommandType>UNSUPPORTED_TYPE</CommandType>
                    <CommandID>test_001</CommandID>
                    <Timestamp>2024-01-01 12:00:00</Timestamp>
                    <SequenceNumber>1</SequenceNumber>
                    <Priority>2</Priority>
                </Header>
                <Body>
                    <TestData>Invalid</TestData>
                </Body>
            </SimCommand>"""
            
            response = controller.tcp_client.send_command(unsupported_cmd)
            print(f"   不支持指令响应: {response}")
            
        except Exception as e:
            print(f"   处理不支持指令时发生错误: {e}")
        
        controller.disconnect()

def demo_udp_communication():
    """演示UDP通信"""
    print("\n=== UDP通信演示 ===")
    
    udp_client = UDPClient("localhost", 8889)
    
    if udp_client.start():
        print("UDP客户端启动成功")
        
        generator = XMLCommandGenerator(sender_id="UDP_CLIENT")
        
        # 发送各种UDP指令
        commands = [
            generator.generate_control_command(
                "UDP_ROBOT_001", ObjectType.ROBOT, ActionType.START
            ),
            generator.generate_status_command(),
            generator.generate_query_command("HEARTBEAT", {})
        ]
        
        for i, cmd in enumerate(commands, 1):
            print(f"发送UDP指令 {i}...")
            success = udp_client.send_command(cmd)
            print(f"发送结果: {'成功' if success else '失败'}")
            time.sleep(1)
        
        # 测试广播
        print("测试UDP广播...")
        broadcast_cmd = generator.generate_control_command(
            "BROADCAST_TARGET", ObjectType.SIMULATION, ActionType.STOP,
            priority=Priority.HIGH
        )
        
        success = udp_client.send_broadcast(broadcast_cmd)
        print(f"广播结果: {'成功' if success else '失败'}")
        
        udp_client.stop()
    else:
        print("UDP客户端启动失败")

def demo_command_queue_system():
    """演示指令队列系统"""
    print("\n=== 指令队列系统演示 ===")
    
    controller = AdvancedSimulationController("QUEUE_TEST")
    
    if not controller.connect():
        print("无法连接到服务器")
        return
    
    try:
        # 将多个指令加入队列
        print("构建指令队列...")
        
        # 添加机器人启动指令
        controller.queue_command(
            controller.generator.generate_control_command,
            "QUEUE_ROBOT_001", ObjectType.ROBOT, ActionType.START
        )
        
        # 添加移动指令
        controller.queue_command(
            controller.generator.generate_control_command,
            "QUEUE_ROBOT_001", ObjectType.ROBOT, ActionType.MOVE,
            {"x": 15.0, "y": 15.0, "z": 0.0, "speed": 1.5}
        )
        
        # 添加状态查询
        controller.queue_command(
            controller.generator.generate_status_command
        )
        
        # 添加停止指令
        controller.queue_command(
            controller.generator.generate_control_command,
            "QUEUE_ROBOT_001", ObjectType.ROBOT, ActionType.STOP
        )
        
        print(f"队列中有 {len(controller.command_queue)} 个指令")
        
        # 执行队列中的所有指令
        print("执行队列指令 (TCP)...")
        tcp_results = controller.execute_queued_commands(use_tcp=True)
        
        print("TCP执行结果:")
        for result in tcp_results:
            status = "✓" if result["success"] else "✗"
            print(f"  {status} {result['command']}: {result.get('response', result.get('error'))}")
        
        # 重新添加指令用于UDP测试
        controller.queue_command(
            controller.generator.generate_control_command,
            "UDP_ROBOT_001", ObjectType.ROBOT, ActionType.START
        )
        
        print("\n执行队列指令 (UDP)...")
        udp_results = controller.execute_queued_commands(use_tcp=False)
        
        print("UDP执行结果:")
        for result in udp_results:
            status = "✓" if result["success"] else "✗"
            print(f"  {status} {result['command']}: {result.get('response', result.get('error'))}")
    
    finally:
        controller.disconnect()

def main():
    """主函数"""
    print("XML仿真控制系统 - 高级示例")
    print("=" * 50)
    
    # 启动仿真服务器
    print("启动仿真服务器...")
    server = MultiProtocolServer()
    
    def run_server():
        server.start()
        time.sleep(60)  # 运行60秒
        server.stop()
    
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    
    # 等待服务器启动
    time.sleep(3)
    
    try:
        # 运行各种演示
        demo_multi_client_scenario()
        demo_performance_test()
        demo_error_handling()
        demo_udp_communication()
        demo_command_queue_system()
        
        print("\n=== 高级演示完成 ===")
        
        # 显示服务器统计信息
        stats = server.get_combined_stats()
        print("\\n服务器最终统计:")
        print(json.dumps(stats, indent=2, ensure_ascii=False))
    
    except KeyboardInterrupt:
        print("\\n演示被用户中断")
    except Exception as e:
        print(f"演示过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        server.stop()
        print("服务器已停止")

if __name__ == "__main__":
    main()