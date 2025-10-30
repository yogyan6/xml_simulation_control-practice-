"""
简单演示脚本 - 测试XML仿真控制系统
这个脚本演示了如何使用XML格式指令控制仿真软件
"""

import sys
import os
import time
import threading

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from xml_commands.command_generator import XMLCommandGenerator, create_robot_move_command
from xml_commands.command_types import ObjectType, ActionType, Priority
from communication.tcp_client import TCPClient
from simulator.sim_server import MultiProtocolServer

def demo_xml_generation():
    """演示XML指令生成"""
    print("=" * 60)
    print("1. XML指令生成演示")
    print("=" * 60)
    
    generator = XMLCommandGenerator(sender_id="DEMO_CLIENT")
    
    # 生成机器人移动指令
    print("生成机器人移动指令:")
    move_command = generator.generate_control_command(
        target_object_id="ROBOT_001",
        target_object_type=ObjectType.ROBOT,
        action_type=ActionType.MOVE,
        parameters={"x": 10.0, "y": 5.0, "z": 0.0, "speed": 2.0},
        priority=Priority.NORMAL
    )
    print(move_command)
    
    print("\n" + "-" * 40)
    
    # 生成状态查询指令
    print("生成状态查询指令:")
    status_command = generator.generate_status_command()
    print(status_command)
    
    print("\n" + "-" * 40)
    
    # 使用便捷函数生成指令
    print("使用便捷函数生成机器人移动指令:")
    quick_command = create_robot_move_command("ROBOT_002", 15.0, 10.0, 1.0, 1.5)
    print(quick_command)
    
    return [move_command, status_command, quick_command]

def start_test_server():
    """启动测试服务器"""
    print("\n启动仿真服务器...")
    server = MultiProtocolServer()
    
    def run_server():
        try:
            server.start()
            print("✓ 仿真服务器启动成功")
            time.sleep(30)  # 运行30秒
        except Exception as e:
            print(f"✗ 服务器启动失败: {e}")
        finally:
            server.stop()
    
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    time.sleep(2)  # 等待服务器启动
    return server

def demo_tcp_communication(commands):
    """演示TCP通信"""
    print("\n" + "=" * 60)
    print("2. TCP通信演示")
    print("=" * 60)
    
    client = TCPClient("localhost", 8888)
    
    print("连接到仿真服务器...")
    if client.connect(timeout=5.0):
        print("✓ 连接成功!")
        
        # 发送指令
        for i, command in enumerate(commands, 1):
            print(f"\n发送指令 {i}:")
            try:
                response = client.send_command(command, wait_response=True, timeout=5.0)
                if response:
                    print(f"✓ 响应: {response[:100]}...")
                else:
                    print("✗ 未收到响应")
            except Exception as e:
                print(f"✗ 发送失败: {e}")
            
            time.sleep(1)
        
        client.disconnect()
        print("\n✓ 连接已断开")
    else:
        print("✗ 连接失败! 请确保服务器正在运行")

def demo_simple_control_scenario():
    """演示简单的控制场景"""
    print("\n" + "=" * 60)
    print("3. 简单控制场景演示")
    print("=" * 60)
    
    generator = XMLCommandGenerator(sender_id="SCENARIO_CLIENT")
    client = TCPClient("localhost", 8888)
    
    if client.connect():
        print("场景: 控制机器人执行一系列动作")
        
        # 1. 启动机器人
        print("\n步骤1: 启动机器人ROBOT_001")
        start_cmd = generator.generate_control_command(
            "ROBOT_001", ObjectType.ROBOT, ActionType.START
        )
        response = client.send_command(start_cmd)
        print(f"启动结果: {response is not None}")
        
        time.sleep(1)
        
        # 2. 移动机器人
        print("\n步骤2: 移动机器人到位置(5, 5, 0)")
        move_cmd = generator.generate_control_command(
            "ROBOT_001", ObjectType.ROBOT, ActionType.MOVE,
            parameters={"x": 5.0, "y": 5.0, "z": 0.0, "speed": 1.0}
        )
        response = client.send_command(move_cmd)
        print(f"移动结果: {response is not None}")
        
        time.sleep(1)
        
        # 3. 查询状态
        print("\n步骤3: 查询机器人状态")
        status_cmd = generator.generate_status_command("ROBOT_001")
        response = client.send_command(status_cmd)
        print(f"状态查询结果: {response is not None}")
        
        time.sleep(1)
        
        # 4. 停止机器人
        print("\n步骤4: 停止机器人")
        stop_cmd = generator.generate_control_command(
            "ROBOT_001", ObjectType.ROBOT, ActionType.STOP
        )
        response = client.send_command(stop_cmd)
        print(f"停止结果: {response is not None}")
        
        client.disconnect()
        print("\n✓ 控制场景演示完成")
    else:
        print("✗ 无法连接到服务器")

def interactive_demo():
    """交互式演示"""
    print("\n" + "=" * 60)
    print("4. 交互式演示 (可选)")
    print("=" * 60)
    
    run_interactive = input("是否运行交互式演示? (y/n): ").strip().lower()
    if run_interactive not in ['y', 'yes']:
        return
    
    generator = XMLCommandGenerator(sender_id="INTERACTIVE_CLIENT")
    client = TCPClient("localhost", 8888)
    
    if not client.connect():
        print("✗ 无法连接到服务器")
        return
    
    print("\n交互式控制面板:")
    print("输入指令来控制仿真系统")
    print("可用指令: move, start, stop, status, quit")
    
    while True:
        try:
            cmd_input = input("\n> ").strip().lower()
            
            if cmd_input == "quit":
                break
            elif cmd_input == "move":
                robot_id = input("机器人ID (默认ROBOT_001): ") or "ROBOT_001"
                try:
                    x = float(input("X坐标: ") or "0")
                    y = float(input("Y坐标: ") or "0")
                    z = float(input("Z坐标: ") or "0")
                    
                    cmd = create_robot_move_command(robot_id, x, y, z)
                    response = client.send_command(cmd)
                    print(f"移动指令响应: {response is not None}")
                except ValueError:
                    print("坐标输入格式错误")
                    
            elif cmd_input == "start":
                robot_id = input("机器人ID (默认ROBOT_001): ") or "ROBOT_001"
                cmd = generator.generate_control_command(
                    robot_id, ObjectType.ROBOT, ActionType.START
                )
                response = client.send_command(cmd)
                print(f"启动指令响应: {response is not None}")
                
            elif cmd_input == "stop":
                robot_id = input("机器人ID (默认ROBOT_001): ") or "ROBOT_001"
                cmd = generator.generate_control_command(
                    robot_id, ObjectType.ROBOT, ActionType.STOP
                )
                response = client.send_command(cmd)
                print(f"停止指令响应: {response is not None}")
                
            elif cmd_input == "status":
                cmd = generator.generate_status_command()
                response = client.send_command(cmd)
                print(f"状态查询响应: {response is not None}")
                
            else:
                print("未知指令. 可用: move, start, stop, status, quit")
                
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"错误: {e}")
    
    client.disconnect()
    print("交互式演示结束")

def main():
    """主函数"""
    print("XML仿真控制系统 - 简单演示")
    print("这是一个用于练习实际工程代码能力的项目")
    print("演示如何通过XML格式指令控制仿真软件")
    
    try:
        # 启动服务器
        server = start_test_server()
        
        # 1. 演示XML指令生成
        commands = demo_xml_generation()
        
        # 2. 演示TCP通信
        demo_tcp_communication(commands)
        
        # 3. 演示控制场景
        demo_simple_control_scenario()
        
        # 4. 可选的交互式演示
        interactive_demo()
        
        print("\n" + "=" * 60)
        print("演示完成!")
        print("=" * 60)
        print("项目特点:")
        print("- 标准化XML指令格式")
        print("- TCP/UDP双协议支持") 
        print("- 完整的仿真器模拟")
        print("- 丰富的示例代码")
        print("- 良好的错误处理")
        print("\n学习建议:")
        print("1. 查看 xml_commands/ 了解指令生成")
        print("2. 查看 communication/ 了解网络通信")
        print("3. 查看 simulator/ 了解指令处理")
        print("4. 查看 examples/ 了解完整应用")
        print("\n开始您的工程代码练习之旅吧! 🚀")
        
    except KeyboardInterrupt:
        print("\n演示被用户中断")
    except Exception as e:
        print(f"\n演示过程中发生错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()