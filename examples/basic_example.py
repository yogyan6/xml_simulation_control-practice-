"""
基础示例：演示XML仿真控制系统的基本使用方法
包括指令生成、TCP通信、和基本的控制流程
"""

import sys
import os
import time
import threading

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from xml_commands.command_generator import (
    XMLCommandGenerator, create_robot_move_command, 
    create_sensor_query_command, create_emergency_stop_command
)
from xml_commands.command_types import ObjectType, ActionType, Priority
from communication.tcp_client import TCPClient
from simulator.sim_server import MultiProtocolServer

def demo_command_generation():
    """演示XML指令生成"""
    print("=== XML指令生成演示 ===")
    
    # 创建指令生成器
    generator = XMLCommandGenerator(sender_id="DEMO_CLIENT")
    
    # 1. 生成机器人移动指令
    print("\n1. 机器人移动指令:")
    move_cmd = generator.generate_control_command(
        target_object_id="ROBOT_001",
        target_object_type=ObjectType.ROBOT,
        action_type=ActionType.MOVE,
        parameters={"x": 10.0, "y": 5.0, "z": 0.0, "speed": 2.0}
    )
    print(move_cmd)
    
    # 2. 生成传感器查询指令
    print("\n2. 传感器查询指令:")
    query_cmd = generator.generate_query_command(
        query_type="SENSOR_DATA",
        query_parameters={
            "SensorID": "SENSOR_001",
            "DataType": "TEMPERATURE",
            "Duration": 10
        }
    )
    print(query_cmd)
    
    # 3. 生成状态查询指令
    print("\n3. 状态查询指令:")
    status_cmd = generator.generate_status_command()
    print(status_cmd)
    
    # 4. 使用便捷函数
    print("\n4. 便捷函数生成的指令:")
    quick_move = create_robot_move_command("ROBOT_002", 15.0, 10.0, 1.0, 3.0)
    print(quick_move)
    
    return [move_cmd, query_cmd, status_cmd]

def demo_tcp_communication(commands):
    """演示TCP通信"""
    print("\n=== TCP通信演示 ===")
    
    # 创建TCP客户端
    client = TCPClient("localhost", 8888)
    
    # 连接到服务器
    print("连接到仿真服务器...")
    if client.connect():
        print("连接成功！")
        
        # 发送各种指令
        for i, cmd in enumerate(commands, 1):
            print(f"\n发送指令 {i}:")
            response = client.send_command(cmd, wait_response=True)
            print(f"响应: {response}")
            time.sleep(1)  # 等待1秒
        
        # 发送紧急停止指令
        print("\n发送紧急停止指令:")
        emergency_cmd = create_emergency_stop_command()
        response = client.send_command(emergency_cmd, wait_response=True)
        print(f"紧急停止响应: {response}")
        
        # 断开连接
        client.disconnect()
        print("已断开连接")
    else:
        print("连接失败！请确保仿真服务器正在运行。")

def start_server_in_background():
    """在后台启动仿真服务器"""
    print("启动仿真服务器...")
    server = MultiProtocolServer()
    
    def run_server():
        server.start()
        # 运行30秒后自动停止
        time.sleep(30)
        server.stop()
    
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    
    # 等待服务器启动
    time.sleep(2)
    return server

def demo_advanced_scenario():
    """演示高级应用场景"""
    print("\n=== 高级应用场景演示 ===")
    
    generator = XMLCommandGenerator(sender_id="ADVANCED_CLIENT")
    client = TCPClient("localhost", 8888)
    
    if client.connect():
        print("执行复杂的仿真任务序列...")
        
        # 场景1：多机器人协同任务
        robots = ["ROBOT_001", "ROBOT_002", "ROBOT_003"]
        positions = [(0, 0, 0), (10, 0, 0), (5, 10, 0)]
        
        # 启动所有机器人
        for robot in robots:
            start_cmd = generator.generate_control_command(
                target_object_id=robot,
                target_object_type=ObjectType.ROBOT,
                action_type=ActionType.START,
                priority=Priority.HIGH
            )
            response = client.send_command(start_cmd)
            print(f"启动 {robot}: {response}")
        
        time.sleep(1)
        
        # 移动机器人到指定位置
        for robot, (x, y, z) in zip(robots, positions):
            move_cmd = generator.generate_control_command(
                target_object_id=robot,
                target_object_type=ObjectType.ROBOT,
                action_type=ActionType.MOVE,
                parameters={"x": x, "y": y, "z": z, "speed": 1.5},
                priority=Priority.NORMAL
            )
            response = client.send_command(move_cmd)
            print(f"移动 {robot} 到 ({x}, {y}, {z}): {response}")
        
        time.sleep(2)
        
        # 查询所有机器人状态
        status_cmd = generator.generate_status_command("ALL")
        response = client.send_command(status_cmd)
        print(f"整体状态查询: {response}")
        
        # 场景2：传感器数据采集
        sensor_cmd = create_sensor_query_command("SENSOR_001", "ALL", 5)
        response = client.send_command(sensor_cmd)
        print(f"传感器数据采集: {response}")
        
        client.disconnect()
    else:
        print("无法连接到服务器")

def interactive_demo():
    """交互式演示"""
    print("\n=== 交互式演示 ===")
    print("请选择要执行的操作:")
    print("1. 发送机器人移动指令")
    print("2. 查询系统状态")
    print("3. 发送传感器查询")
    print("4. 紧急停止")
    print("5. 退出")
    
    generator = XMLCommandGenerator(sender_id="INTERACTIVE_CLIENT")
    client = TCPClient("localhost", 8888)
    
    if not client.connect():
        print("无法连接到服务器！")
        return
    
    while True:
        try:
            choice = input("\n请输入选择 (1-5): ").strip()
            
            if choice == "1":
                robot_id = input("输入机器人ID (默认ROBOT_001): ").strip() or "ROBOT_001"
                try:
                    x = float(input("输入X坐标 (默认5.0): ") or "5.0")
                    y = float(input("输入Y坐标 (默认5.0): ") or "5.0")
                    z = float(input("输入Z坐标 (默认0.0): ") or "0.0")
                    speed = float(input("输入速度 (默认1.0): ") or "1.0")
                    
                    cmd = create_robot_move_command(robot_id, x, y, z, speed)
                    response = client.send_command(cmd)
                    print(f"响应: {response}")
                except ValueError:
                    print("输入的数值格式不正确！")
            
            elif choice == "2":
                cmd = generator.generate_status_command()
                response = client.send_command(cmd)
                print(f"系统状态: {response}")
            
            elif choice == "3":
                sensor_id = input("输入传感器ID (默认SENSOR_001): ").strip() or "SENSOR_001"
                data_type = input("输入数据类型 (默认ALL): ").strip() or "ALL"
                
                cmd = create_sensor_query_command(sensor_id, data_type)
                response = client.send_command(cmd)
                print(f"传感器数据: {response}")
            
            elif choice == "4":
                cmd = create_emergency_stop_command()
                response = client.send_command(cmd)
                print(f"紧急停止: {response}")
            
            elif choice == "5":
                break
            
            else:
                print("无效选择，请重新输入！")
                
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"发生错误: {e}")
    
    client.disconnect()
    print("演示结束")

def main():
    """主函数"""
    print("XML仿真控制系统 - 基础示例")
    print("=" * 50)
    
    # 在后台启动服务器
    server = start_server_in_background()
    
    try:
        # 1. 演示指令生成
        commands = demo_command_generation()
        
        # 2. 演示TCP通信
        demo_tcp_communication(commands)
        
        # 3. 演示高级场景
        demo_advanced_scenario()
        
        # 4. 交互式演示（可选）
        run_interactive = input("\n是否运行交互式演示？(y/n): ").strip().lower()
        if run_interactive in ['y', 'yes']:
            interactive_demo()
    
    except KeyboardInterrupt:
        print("\n演示被用户中断")
    except Exception as e:
        print(f"演示过程中发生错误: {e}")
    
    print("\n演示完成！")

if __name__ == "__main__":
    main()