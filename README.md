# XML仿真控制系统练习项目

## 项目概述
这是一个用于练习实际工程代码能力的XML格式控制仿真软件指令系统。该系统模拟了真实工程环境中通过XML格式指令控制仿真软件的场景。

## 项目目标
- 学习XML格式的指令设计和生成
- 掌握网络通信（TCP/UDP）编程
- 理解仿真软件控制流程
- 提升实际工程代码编写能力

## 项目结构
```
xml_simulation_control/
├── README.md                    # 项目说明文档
├── requirements.txt             # 依赖包列表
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
```

## 功能特性
1. **标准化XML指令格式**：定义了规范的XML指令结构
2. **多类型指令支持**：支持控制、查询、配置等多种指令类型
3. **网络通信**：支持TCP和UDP两种通信方式
4. **仿真器模拟**：内置简单的仿真软件模拟器
5. **错误处理**：完善的错误处理和日志记录
6. **扩展性**：易于扩展新的指令类型和功能

## 使用场景
- 工业自动化控制
- 机器人控制系统
- 仿真软件集成
- 测试系统开发

## 快速开始
1. 安装依赖：`pip install -r requirements.txt`
2. 运行简单演示：`python demo.py`
3. 或者使用快速启动脚本：`python quick_start.py`

## 分步骤学习
### 第一步：了解XML指令格式
```python
from xml_commands.command_generator import XMLCommandGenerator, create_robot_move_command
from xml_commands.command_types import ObjectType, ActionType

# 创建指令生成器
generator = XMLCommandGenerator(sender_id="MY_CLIENT")

# 生成机器人移动指令
move_cmd = generator.generate_control_command(
    target_object_id="ROBOT_001",
    target_object_type=ObjectType.ROBOT, 
    action_type=ActionType.MOVE,
    parameters={"x": 10.0, "y": 5.0, "z": 0.0, "speed": 2.0}
)
print(move_cmd)
```

<SimCommand>
  <Header>
    <CommandID>816e598a-6ec1-4967-860a-ab5b8d7b6f30</CommandID>
    <CommandType>CONTROL</CommandType>
    <Timestamp>2025-10-30 23:46:42.093</Timestamp>
    <SequenceNumber>1</SequenceNumber>
    <Priority>2</Priority>
  </Header>
  <Body>
    <TargetObject>
      <ObjectID>ROBOT_001</ObjectID>
      <ObjectType>ROBOT</ObjectType>
    </TargetObject>
    <Action>
      <ActionType>MOVE</ActionType>
      <Parameters>
        <Parameter name="x">10.0</Parameter>
        <Parameter name="y">5.0</Parameter>
        <Parameter name="z">0.0</Parameter>
        <Parameter name="speed">2.0</Parameter>
      </Parameters>
    </Action>
  </Body>
  <Footer>
    <Checksum>9b8b4b58</Checksum>
    <SenderID>MY_CLIENT</SenderID>
  </Footer>
</SimCommand>

### 第二步：发送指令到仿真器
```python
from communication.tcp_client import TCPClient

# 创建TCP客户端并连接
client = TCPClient("localhost", 8888)
if client.connect():
    response = client.send_command(move_cmd)
    print(f"响应: {response}")
    client.disconnect()
```

### 第三步：启动仿真服务器
```python
# 在一个终端运行
python simulator/sim_server.py

# 或者在代码中启动
from simulator.sim_server import MultiProtocolServer
server = MultiProtocolServer()
server.start()
```

## 学习路线
1. 先了解XML指令格式规范
2. 学习使用指令生成器创建XML指令
3. 掌握通信模块发送指令
4. 理解仿真器如何处理指令
5. 编写自己的控制程序

## 技术栈
- Python 3.8+
- XML处理
- Socket编程
- 多线程/异步编程
- 日志记录