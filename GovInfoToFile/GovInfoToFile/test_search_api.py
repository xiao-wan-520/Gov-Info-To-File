import requests
import json

# 登录信息
login_url = 'http://127.0.0.1:5000/login'
search_url = 'http://127.0.0.1:5000/api/search'
username = 'admin'
password = 'admin888'
keyword = '四川农业大学'

# 创建会话
with requests.Session() as session:
    # 第一步：登录
    login_data = {
        'username': username,
        'password': password
    }
    
    try:
        # 发送登录请求
        login_response = session.post(login_url, data=login_data, allow_redirects=True)
        
        # 检查登录是否成功
        if '退出登录' in login_response.text:
            print('登录成功')
            
            # 第二步：测试搜索API
            search_headers = {'Content-Type': 'application/json'}
            search_data = {'keyword': keyword}
            
            search_response = session.post(search_url, headers=search_headers, data=json.dumps(search_data))
            
            # 打印响应状态码
            print(f'\n搜索API状态码: {search_response.status_code}')
            
            # 解析响应内容
            search_result = search_response.json()
            print(f'搜索API成功: {search_result.get("success")}')
            print(f'搜索API消息: {search_result.get("message", "无消息")}')
            
            # 打印结果数量
            results = search_result.get('results', [])
            print(f'搜索结果数量: {len(results)}')
            
            # 打印前10条结果，包含完整的来源信息
            print("\n搜索结果：")
            print("=" * 50)
            for i, item in enumerate(results[:10], 1):
                print(f"\n结果 {i}:")
                print(f"标题: {item.get('title')}")
                print(f"链接: {item.get('link')}")
                print(f"来源: {item.get('source', '未知来源')}")
                print(f"发布时间: {item.get('publish_time', '未知时间')}")
                print(f"摘要: {item.get('abstract', '')}")
            print("=" * 50)
            
            # 统计不同来源的结果数量
            print("\n来源统计:")
            print("=" * 50)
            source_counts = {}
            for item in results:
                source = item.get("source", "未知来源")
                source_counts[source] = source_counts.get(source, 0) + 1
            for source, count in source_counts.items():
                print(f"{source}: {count}条")
            print("=" * 50)
            
        else:
            print('登录失败')
            
    except Exception as e:
        print(f'测试失败: {str(e)}')