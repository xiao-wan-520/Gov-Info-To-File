import requests
import json

# 测试登录
login_url = 'http://127.0.0.1:5000/login'
search_url = 'http://127.0.0.1:5000/api/search'

session = requests.Session()

# 模拟登录
login_data = {
    'username': 'admin',
    'password': 'admin888'
}

# 发送GET请求获取登录页面
response = session.get(login_url)

# 发送POST请求登录
response = session.post(login_url, data=login_data)

if response.status_code == 200:
    print('登录成功')
    
    # 测试搜索功能
    search_data = {
        'keyword': '成都'
    }
    
    search_response = session.post(search_url, json=search_data)
    print(f'搜索请求状态码: {search_response.status_code}')
    print(f'搜索响应内容: {search_response.text}')
    
    # 解析JSON响应
    try:
        result = search_response.json()
        if result.get('success'):
            print(f'搜索成功，找到 {len(result.get("results", []))} 条结果')
            for i, item in enumerate(result.get("results", [])[:3]):  # 只显示前3条
                print(f'\n结果 {i+1}:')
                print(f'标题: {item.get("title")}')
                print(f'链接: {item.get("link")}')
        else:
            print(f'搜索失败: {result.get("message")}')
    except json.JSONDecodeError:
        print('搜索响应不是有效的JSON')
else:
    print(f'登录失败，状态码: {response.status_code}')
