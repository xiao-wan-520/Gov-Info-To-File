import requests
from bs4 import BeautifulSoup
import sys
import re
from datetime import datetime

def yaan_spider(search_keyword):
    """
    雅安市人民政府网站搜索爬虫
    :param search_keyword: 搜索关键词
    :return: 搜索结果列表
    """
    # 搜索URL模板
    base_url = "https://www.yaan.gov.cn/search.html"
    
    # 请求参数
    params = {
        "q": search_keyword
    }
    
    # 请求头
    headers = {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "max-age=0",
        "connection": "keep-alive",
        "cookie": "mozi-assist={%22show%22:false%2C%22audio%22:false%2C%22speed%22:%22middle%22%2C%22zomm%22:1%2C%22cursor%22:false%2C%22pointer%22:false%2C%22bigtext%22:false%2C%22overead%22:false}; Hm_lvt_4d11e2350c196677b9e519a08a4841e2=1764567853; HMACCOUNT=A1FE98DF31FBC6F1; Hm_lvt_901228b544acbbc9f1fcc6332a966db7=1764567853; JSESSIONID=667C5561AB0AB8D4579F9FEEC55FB559; Hm_lpvt_901228b544acbbc9f1fcc6332a966db7=1764568108; Hm_lpvt_4d11e2350c196677b9e519a08a4841e2=1764568108; CT6T=501700; CT6TS=tlgHBIBZ-tNGHego2SLg6R-4nMtftKFbwFA_6Lu7pHY",
        "host": "www.yaan.gov.cn",
        "referer": "https://www.yaan.gov.cn/",
        "sec-ch-ua": '"Chromium";v="142", "Google Chrome";v="142", "Not_A Brand";v="99"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"Windows"',
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "same-origin",
        "sec-fetch-user": "?1",
        "upgrade-insecure-requests": "1",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36"
    }
    
    try:
        # 发送GET请求
        response = requests.get(base_url, params=params, headers=headers, timeout=10)
        response.raise_for_status()  # 检查请求是否成功
        
        # 保存HTML内容到文件，以便调试
        with open("yaan_debug.html", "w", encoding="utf-8") as f:
            f.write(response.text)
        
        # 解析HTML内容
        soup = BeautifulSoup(response.text, 'lxml')
        
        # 提取搜索结果
        results = []
        
        # 直接查找所有链接，不进行复杂的容器筛选
        all_links = soup.find_all('a')
        
        # 遍历链接，提取有效的搜索结果
        processed_links = set()  # 用于去重
        
        for idx, link in enumerate(all_links, 1):
            # 获取链接文本和href
            link_text = link.get_text(strip=True)
            link_href = link.get('href', '')
            
            # 跳过无效链接
            if not link_text or not link_href:
                continue
            
            # 跳过导航链接和页脚链接
            if link_text in ['中国政府网', '四川省政府网', '使用帮助', '网站地图', '网站声明', '联系我们', '旧版', '返回顶部']:
                continue
            
            # 跳过太短的链接文本
            if len(link_text) < 5:
                continue
            
            # 跳过包含特定关键词的链接（通常是导航链接）
            if any(keyword in link_text for keyword in ['首页', '政务公开', '政务服务', '互动交流', '走进雅安', '政府数据']):
                continue
            
            # 跳过包含特定URL模式的链接
            if any(pattern in link_href for pattern in ['javascript:', '#', 'mailto:', 'tel:']):
                continue
            
            # 去重
            if link_href in processed_links:
                continue
            processed_links.add(link_href)
            
            # 处理相对链接
            if link_href.startswith('/'):
                link_href = f"https://www.yaan.gov.cn{link_href}"
            
            # 获取链接的父级元素，提取更多信息
            parent = link.parent
            parent_text = parent.get_text(strip=True) if parent else ""
            
            # 提取摘要（从父级元素或链接周围的文本）
            abstract = parent_text[:150] + "..." if len(parent_text) > 150 else parent_text
            
            # 解析来源和时间
            source = "雅安市人民政府网站"
            publish_time = "无时间"
            
            # 使用正则表达式从父级文本中提取时间
            time_match = re.search(r'\d{4}-\d{2}-\d{2}', parent_text)
            if time_match:
                publish_time = time_match.group(0)
            
            # 添加结果到列表
            results.append({
                '序号': idx,
                '标题': link_text,
                '链接': link_href,
                '摘要': abstract,
                '来源': source,
                '发布时间': publish_time
            })
        
        return results
        
    except requests.RequestException as e:
        print(f"请求错误: {e}")
        return []
    except Exception as e:
        print(f"解析错误: {e}")
        import traceback
        traceback.print_exc()
        return []

def generate_html(results, search_keyword):
    """
    生成HTML文件，保存搜索结果
    :param results: 搜索结果列表
    :param search_keyword: 搜索关键词
    :return: HTML文件路径
    """
    # HTML模板
    html_template = '''
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>雅安市人民政府网站搜索结果 - __SEARCH_KEYWORD__</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { font-family: 'Microsoft YaHei', Arial, sans-serif; background-color: #f5f5f5; color: #333; }
            .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
            h1 { text-align: center; color: #333; margin-bottom: 30px; padding: 20px; background-color: #fff; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
            .result-item { background-color: #fff; margin-bottom: 20px; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); transition: transform 0.2s, box-shadow 0.2s; }
            .result-item:hover { transform: translateY(-2px); box-shadow: 0 4px 8px rgba(0,0,0,0.15); }
            .result-number { font-weight: bold; color: #1a73e8; margin-bottom: 8px; }
            .result-title { font-size: 18px; margin-bottom: 10px; }
            .result-title a { color: #1a73e8; text-decoration: none; }
            .result-title a:hover { text-decoration: underline; }
            .result-meta { color: #006621; font-size: 14px; margin-bottom: 10px; }
            .result-abstract { color: #5f6368; line-height: 1.6; margin-bottom: 10px; }
            .footer { text-align: center; margin-top: 40px; padding: 20px; color: #666; font-size: 14px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>雅安市人民政府网站搜索结果 - __SEARCH_KEYWORD__</h1>
            <div class="results">
                __RESULT_ITEMS__
            </div>
            <div class="footer">
                <p>共找到 __TOTAL_RESULTS__ 条结果</p>
                <p>生成时间: __CURRENT_TIME__</p>
            </div>
        </div>
    </body>
    </html>
    '''
    
    # 生成结果项
    result_items = ""
    for result in results:
        result_item = f"""
        <div class="result-item">
            <div class="result-number">序号: {result['序号']}</div>
            <div class="result-title"><a href="{result['链接']}" target="_blank">{result['标题']}</a></div>
            <div class="result-meta">{result['来源']} | {result['发布时间']}</div>
            <div class="result-abstract">{result['摘要']}</div>
        </div>
        """
        result_items += result_item
    
    # 获取当前时间
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # 使用字符串替换填充模板
    html_content = html_template.replace('__SEARCH_KEYWORD__', search_keyword)
    html_content = html_content.replace('__RESULT_ITEMS__', result_items)
    html_content = html_content.replace('__TOTAL_RESULTS__', str(len(results)))
    html_content = html_content.replace('__CURRENT_TIME__', current_time)
    
    # 生成文件名
    safe_keyword = re.sub(r'[^\w\u4e00-\u9fa5]', '_', search_keyword)
    html_file_path = f"yaan_search_result_{safe_keyword}.html"
    
    # 写入文件
    with open(html_file_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    return html_file_path

if __name__ == "__main__":
    # 检查是否是API模式
    api_mode = "--api" in sys.argv
    
    # 从命令行参数获取搜索关键词
    search_keyword = None
    for arg in sys.argv[1:]:
        if arg != "--api":
            search_keyword = arg
            break
    
    # 如果没有提供关键词，使用默认值
    if not search_keyword:
        search_keyword = "四川农业大学"
        if not api_mode:
            print(f"未提供搜索关键词，使用默认关键词: {search_keyword}")

    
    if not api_mode:
        print("雅安市人民政府网站搜索爬虫")
        print("=" * 50)
        print(f"\n正在搜索: {search_keyword}")
        print("=" * 50)
    
    # 调用爬虫函数
    results = yaan_spider(search_keyword)
    
    # API模式：返回JSON格式结果
    if api_mode:
        import json
        # 转换结果格式，去除序号字段
        json_results = []
        for result in results:
            json_result = {
                "keyword": search_keyword,
                "title": result["标题"],
                "link": result["链接"],
                "abstract": result["摘要"],
                "source": result["来源"],
                "publish_time": result["发布时间"]
            }
            json_results.append(json_result)
        # 使用sys.stdout.buffer.write配合UTF-8编码，解决Windows控制台GBK编码问题
        json_str = json.dumps(json_results, ensure_ascii=False)
        sys.stdout.buffer.write((json_str + '\n').encode('utf-8'))
        sys.stdout.buffer.flush()
    # 普通模式：输出结果和生成HTML
    else:
        # 输出结果
        if results:
            print(f"共找到 {len(results)} 条结果:\n")
            # 只输出前5条结果，避免输出过多
            for result in results[:5]:
                print(f"序号: {result['序号']}")
                print(f"标题: {result['标题']}")
                print(f"链接: {result['链接']}")
                print(f"摘要: {result['摘要']}")
                print(f"来源: {result['来源']}")
                print(f"发布时间: {result['发布时间']}")
                print("-" * 50)
            if len(results) > 5:
                print(f"... 省略 {len(results) - 5} 条结果")
            
            # 生成HTML文件
            print("\n正在生成HTML文件...")
            html_file_path = generate_html(results, search_keyword)
            print(f"HTML文件已生成: {html_file_path}")
        else:
            print("未找到搜索结果")
