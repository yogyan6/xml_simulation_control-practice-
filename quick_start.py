"""
快速启动脚本
帮助用户快速开始使用XML仿真控制系统
"""

import sys
import os
import subprocess
import time

def install_dependencies():
    """安装项目依赖"""
    print("正在安装项目依赖...")
    
    try:
        # 获取requirements.txt路径
        script_dir = os.path.dirname(os.path.abspath(__file__))
        requirements_path = os.path.join(script_dir, "requirements.txt")
        
        if os.path.exists(requirements_path):
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", requirements_path])
            print("✓ 依赖安装完成")
            return True
        else:
            print("⚠️  requirements.txt 文件不存在")
            return False
            
    except subprocess.CalledProcessError as e:
        print(f"✗ 依赖安装失败: {e}")
        return False

def run_basic_example():
    """运行基础示例"""
    print("\\n启动基础示例...")
    
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        example_path = os.path.join(script_dir, "examples", "basic_example.py")
        
        if os.path.exists(example_path):
            subprocess.run([sys.executable, example_path])
        else:
            print("✗ 基础示例文件不存在")
            
    except Exception as e:
        print(f"✗ 运行基础示例失败: {e}")

def run_server():
    """运行仿真服务器"""
    print("\\n启动仿真服务器...")
    
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        server_path = os.path.join(script_dir, "simulator", "sim_server.py")
        
        if os.path.exists(server_path):
            subprocess.run([sys.executable, server_path])
        else:
            print("✗ 服务器文件不存在")
            
    except Exception as e:
        print(f"✗ 运行服务器失败: {e}")

def run_tests():
    """运行通信测试"""
    print("\\n启动通信测试...")
    
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        test_path = os.path.join(script_dir, "examples", "test_communication.py")
        
        if os.path.exists(test_path):
            subprocess.run([sys.executable, test_path])
        else:
            print("✗ 测试文件不存在")
            
    except Exception as e:
        print(f"✗ 运行测试失败: {e}")

def show_menu():
    """显示主菜单"""
    print("\\n" + "=" * 50)
    print("XML仿真控制系统 - 快速启动")
    print("=" * 50)
    print("1. 安装依赖包")
    print("2. 运行基础示例")
    print("3. 运行高级示例")
    print("4. 启动仿真服务器")
    print("5. 运行通信测试")
    print("6. 查看项目结构")
    print("7. 查看使用说明")
    print("0. 退出")
    print("=" * 50)

def show_project_structure():
    """显示项目结构"""
    print("\\n项目结构:")
    print("""
xml_simulation_control/
├── README.md                    # 项目说明文档
├── requirements.txt             # 依赖包列表
├── quick_start.py              # 快速启动脚本
├── xml_commands/                # XML指令生成模块
│   ├── __init__.py
│   ├── command_generator.py     # 指令生成器
│   └── command_types.py         # 指令类型定义
├── communication/               # 通信模块
│   ├── __init__.py
│   ├── tcp_client.py           # TCP客户端
│   ├── udp_client.py           # UDP客户端
│   └── protocol.py             # 通信协议
├── simulator/                   # 仿真器模拟模块
│   ├── __init__.py
│   ├── sim_server.py           # 仿真服务器
│   └── command_processor.py    # 指令处理器
├── templates/                   # XML模板文件
│   ├── control_template.xml
│   ├── sensor_template.xml
│   └── status_template.xml
└── examples/                    # 示例和测试代码
    ├── basic_example.py
    ├── advanced_example.py
    └── test_communication.py
    """)

def show_usage_guide():
    """显示使用说明"""
    print("\\n使用说明:")
    print("""
1. 基础使用流程:
   - 首先安装依赖包 (选项1)
   - 运行基础示例了解基本功能 (选项2)
   - 查看代码学习API使用方法

2. 进阶使用:
   - 启动仿真服务器 (选项4)
   - 在另一个终端运行高级示例 (选项3)
   - 运行通信测试验证系统稳定性 (选项5)

3. 开发自己的应用:
   - 参考examples中的代码
   - 使用xml_commands模块生成XML指令
   - 使用communication模块发送指令
   - 根据需要扩展功能

4. 核心组件:
   - XMLCommandGenerator: 生成标准XML指令
   - TCPClient/UDPClient: 发送指令到仿真器
   - SimulationServer: 接收和处理指令
   - CommandProcessor: 解析和执行指令

5. 学习建议:
   - 从basic_example.py开始学习
   - 理解XML指令格式
   - 掌握TCP/UDP通信流程
   - 扩展到实际工程应用
    """)

def run_advanced_example():
    """运行高级示例"""
    print("\\n启动高级示例...")
    
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        example_path = os.path.join(script_dir, "examples", "advanced_example.py")
        
        if os.path.exists(example_path):
            subprocess.run([sys.executable, example_path])
        else:
            print("✗ 高级示例文件不存在")
            
    except Exception as e:
        print(f"✗ 运行高级示例失败: {e}")

def main():
    """主函数"""
    while True:
        show_menu()
        
        try:
            choice = input("\\n请选择操作 (0-7): ").strip()
            
            if choice == "0":
                print("退出程序")
                break
            elif choice == "1":
                install_dependencies()
            elif choice == "2":
                run_basic_example()
            elif choice == "3":
                run_advanced_example()
            elif choice == "4":
                run_server()
            elif choice == "5":
                run_tests()
            elif choice == "6":
                show_project_structure()
            elif choice == "7":
                show_usage_guide()
            else:
                print("无效选择，请重新输入")
                
        except KeyboardInterrupt:
            print("\\n\\n用户中断，退出程序")
            break
        except Exception as e:
            print(f"发生错误: {e}")
        
        if choice != "6" and choice != "7":  # 查看信息的选项不需要暂停
            input("\\n按回车键继续...")

if __name__ == "__main__":
    main()