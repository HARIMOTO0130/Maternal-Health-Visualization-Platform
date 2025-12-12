import socketio
import time
import json
import os

# 测试OpenAI集成的Socket.IO客户端
sio = socketio.Client()

# 配置信息
SERVER_URL = os.getenv('SOCKET_SERVER_URL', 'http://localhost:8081')
TIMEOUT = 30  # 增加超时时间以确保有足够时间接收OpenAI响应

# 连接事件处理
def on_connect():
    print('✅ 成功连接到服务器')
    # 发送一个包含医疗关键词的测试消息，用于测试OpenAI集成
    test_message = {
        'type': 'user_message',
        'content': '我今年35岁，血压140/90，BMI 28，请问我的子痫前期风险高吗？',
        'timestamp': time.time(),
        'metadata': {'test_type': 'openai_integration'}
    }
    sio.emit('send_message', test_message)
    print(f'📤 发送测试消息: {test_message["content"]}')

# 接收消息事件处理
def on_receive_message(data):
    print('📥 收到助手响应:')
    # 美化输出JSON
    print(json.dumps(data, ensure_ascii=False, indent=2))
    
    # 验证响应是否包含OpenAI相关标记
    if 'openai_processed' in data and data['openai_processed']:
        print('✅ OpenAI集成测试通过')
    else:
        print('⚠️ 响应中未检测到OpenAI处理标记')
    
    # 断开连接
    sio.disconnect()

# 连接错误处理
def on_connect_error(data):
    print(f'❌ 连接错误: {data}')

# 断开连接处理
def on_disconnect():
    print('🔌 已断开与服务器的连接')

# 注册事件处理器
print('正在连接到服务器...')
sio.on('connect', on_connect)
sio.on('receive_message', on_receive_message)
sio.on('connect_error', on_connect_error)
sio.on('disconnect', on_disconnect)

# 连接到后端服务进行OpenAI集成测试
try:
    print(f'尝试连接到服务器: {SERVER_URL}')
    sio.connect(SERVER_URL, wait_timeout=TIMEOUT)
    # 保持连接，直到收到响应或超时
    sio.wait()
except Exception as e:
    print(f'❌ OpenAI集成测试失败: {e}')
    exit(1)
