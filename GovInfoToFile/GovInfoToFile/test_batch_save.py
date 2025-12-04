import requests
import json

# 测试批量保存功能
def test_batch_save():
    # 创建会话
    session = requests.Session()
    
    # 先登录 - 使用正确的登录URL和密码
    login_url = 'http://localhost:5000/login'
    login_data = {
        'username': 'admin',
        'password': 'admin888'  # 正确的密码
    }
    
    try:
        login_response = session.post(login_url, data=login_data, allow_redirects=False)
        print('登录响应状态码:', login_response.status_code)
        
        # 检查是否登录成功（通过session或者重定向）
        if login_response.status_code == 302:  # 登录成功通常会重定向
            print('登录成功！')
        else:
            print('登录响应内容:', login_response.text)
            print('登录失败，无法测试批量保存功能')
            return
        
        # 准备测试数据 - 单个保存测试
        print('\n=== 测试单个保存 ===')
        single_data = {
            "keyword": "测试关键词",
            "title": "测试标题1",
            "link": "http://example.com/1",
            "abstract": "测试摘要1",
            "cover_url": "http://example.com/cover1.jpg",
            "source": "百度",
            "publish_time": "2023-01-01"
        }
        
        save_url = 'http://localhost:5000/api/save_result'
        headers = {'Content-Type': 'application/json'}
        
        # 测试单个保存
        single_response = session.post(save_url, headers=headers, data=json.dumps(single_data))
        print('单个保存响应状态码:', single_response.status_code)
        print('单个保存响应内容:', single_response.text)
        
        # 测试批量保存
        print('\n=== 测试批量保存 ===')
        batch_data = [
            {
                "keyword": "测试关键词",
                "title": "测试标题2",
                "link": "http://example.com/2",
                "abstract": "测试摘要2",
                "cover_url": "http://example.com/cover2.jpg",
                "source": "雅安市人民政府网站",
                "publish_time": "2023-01-02"
            },
            {
                "keyword": "测试关键词",
                "title": "测试标题3",
                "link": "http://example.com/3",
                "abstract": "测试摘要3",
                "cover_url": "http://example.com/cover3.jpg",
                "source": "百度",
                "publish_time": "2023-01-03"
            }
        ]
        
        batch_response = session.post(save_url, headers=headers, data=json.dumps(batch_data))
        print('批量保存响应状态码:', batch_response.status_code)
        print('批量保存响应内容:', batch_response.text)
        
    except Exception as e:
        print(f'测试失败: {e}')
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_batch_save()