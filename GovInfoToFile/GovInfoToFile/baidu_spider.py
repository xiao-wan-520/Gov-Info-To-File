import requests
from bs4 import BeautifulSoup
import urllib.parse
import sys

def baidu_spider(search_keyword):
    """
    百度搜索爬虫，支持动态参数
    :param search_keyword: 搜索关键词
    :return: 搜索结果列表
    """
    # 百度搜索URL模板
    base_url = "https://www.baidu.com/s"
    
    # 请求参数
    params = {
        "ie": "utf-8",
        "f": "8",
        "rsv_bp": "1",
        "tn": "85070231_62_hao_pg",
        "wd": search_keyword
    }
    
    # 请求头
    headers = {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "zh-CN,zh;q=0.9",
        "cache-control": "max-age=0",
        "connection": "keep-alive",
        "cookie": "BAIDUID_BFESS=A9CABE8C2157AEDF0F0776E8A511E4C3:FG=1; BIDUPSID=A9CABE8C2157AEDF0F0776E8A511E4C3; PSTM=1764480088; BDRCVFR[XTmgS0TA5r_]=mk3SLVN4HKm; H_PS_PSSID=63147_66095_66106_65866_66216_66212_66169_66276_66263_66393_66479_66529_66583_66591_66605_66563_66639_66663_66677_66673_66683_66599_66734; delPer=0; BD_CK_SAM=1; PSINO=1; BD_UPN=12314753; BA_HECTOR=052401a10h208401a1802585240g2i1kinl2q24; BDORZ=FFFB88E999055A3F8A630C64834BD6D0; ZFY=RgzIkMHzXsa7ErUwc:BKirm9gHXhnINbpVFZljZaLvIQ:C; H_WISE_SIDS=63147_66095_66106_65866_66216_66212_66169_66276_66263_66393_66479_66529_66583_66591_66605_66563_66639_66663_66677_66673_66683_66599_66734; H_PS_645EC=526ao6rAqAu3hpql1cqUXZqJhbpTGNBPBJVkYwcAsZlJhXpYU9mBTQKhrQZLfftCl%2F5uvpiTacMn; BDSVRTM=516",
        "host": "www.baidu.com",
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
        
        # 添加调试：保存HTML内容到文件，以便查看实际结构
        with open("baidu_debug.html", "w", encoding="utf-8") as f:
            f.write(response.text)
        
        # 解析HTML内容
        soup = BeautifulSoup(response.text, 'lxml')
        
        # 提取搜索结果
        results = []
        # 查找主要搜索结果容器
        content_left = soup.find('div', id='content_left')
        if not content_left:
            print("未找到搜索结果容器")
            return results
        
        # 查找所有搜索结果，包括普通结果和带图片的结果
        search_result_divs = content_left.find_all(['div'], class_=['result', 'result-op', 'c-container', 'new-pmd', 'result-molecule'])
        
        for idx, result_div in enumerate(search_result_divs, 1):
            # 跳过广告结果和不相关的结果
            div_class = result_div.get('class', [])
            if isinstance(div_class, list):
                div_class_str = ' '.join(div_class)
            else:
                div_class_str = div_class
            
            # 仅跳过明显是广告的结果，不跳过'result-op'（很多正常结果也有这个类）
            if 'c-ad' in div_class_str or 'op-result' in div_class_str or 'ad' in div_class_str:
                continue
            
            # 提取标题
            title = "无标题"
            # 尝试多种标题选择器
            title_selectors = [
                result_div.select_one('h3.t > a'),
                result_div.select_one('h3.c-title > a'),
                result_div.select_one('h3 > a'),
                result_div.select_one('.c-title-text'),
                result_div.select_one('.title-content-title'),
                result_div.select_one('a[href]')
            ]
            
            for selector in title_selectors:
                if selector:
                    if selector.name == 'a':
                        # 直接从a标签获取文本
                        title = selector.get_text(strip=True)
                        if not title:
                            title = ''.join(selector.stripped_strings)
                    else:
                        # 从父元素获取a标签的文本
                        a_tag = selector.find('a')
                        if a_tag:
                            title = a_tag.get_text(strip=True)
                            if not title:
                                title = ''.join(a_tag.stripped_strings)
                    if title:
                        break
            
            # 提取链接
            link = "无链接"
            # 尝试多种链接选择器
            link_selectors = [
                result_div.select_one('h3.t > a[href]'),
                result_div.select_one('h3.c-title > a[href]'),
                result_div.select_one('h3 > a[href]'),
                result_div.select_one('.c-title-text[href]'),
                result_div.select_one('.title-content-title[href]'),
                result_div.select_one('a[href]')
            ]
            
            for selector in link_selectors:
                if selector and selector.get('href'):
                    link = selector['href']
                    # 如果是相对链接，补充完整URL
                    if isinstance(link, str) and link.startswith('/'):
                        link = f"https://www.baidu.com{link}"
                    break
            
            # 提取摘要
            abstract = "无摘要"
            
            # 直接提取结果元素的所有文本，排除标题和链接
            all_text = []
            seen_texts = set()  # 用于去重
            for child in result_div.descendants:
                # 跳过不需要的元素
                if child.name in ['style', 'script', 'title', 'a', 'img']:
                    continue
                # 跳过标题相关元素
                if child.find_parents('h3'):
                    continue
                # 跳过图片相关元素
                if child.find('img'):
                    continue
                # 提取文本
                if hasattr(child, 'get_text'):
                    text = child.get_text(strip=True)
                    if text and len(text) > 5 and text not in seen_texts and text != title:
                        seen_texts.add(text)
                        all_text.append(text)
            
            # 组合文本并截取适当长度
            if all_text:
                # 清理文本并提取摘要
                combined_text = ' '.join(all_text)
                # 去除多余空格和换行符
                combined_text = ' '.join(combined_text.split())
                # 截取前150个字符作为摘要
                if len(combined_text) > 150:
                    abstract = combined_text[:150] + "..."
                else:
                    abstract = combined_text
            
            # 如果还是没找到，尝试从所有p标签中提取
            if abstract == "无摘要":
                p_tags = result_div.find_all('p')
                for p in p_tags:
                    text = p.get_text(strip=True)
                    if text and len(text) > 10 and text != title:
                        abstract = text[:150] + "..." if len(text) > 150 else text
                        break
            
            # 最后尝试从所有div标签中提取
            if abstract == "无摘要":
                div_tags = result_div.find_all('div')
                for div in div_tags:
                    text = div.get_text(strip=True)
                    if text and len(text) > 10 and text != title:
                        abstract = text[:150] + "..." if len(text) > 150 else text
                        break
            
            # 提取封面URL
            cover_url = "无封面"
            # 尝试多种图片选择器
            img_selectors = [
                result_div.select_one('img[src]:not([src^="data:"])'),
                result_div.select_one('.general_image_pic[src]'),
                result_div.select_one('.c-img[src]'),
                result_div.select_one('.img-content img[src]')
            ]
            
            for selector in img_selectors:
                if selector and selector.get('src'):
                    cover_url = selector['src']
                    # 处理相对URL
                    if isinstance(cover_url, str) and cover_url.startswith('/'):
                        cover_url = f"https://www.baidu.com{cover_url}"
                    break
            
            # 如果没找到图片，尝试查找背景图片
            if cover_url == "无封面":
                bg_img_div = result_div.find('div', style=lambda s: s and 'background-image' in s)
                if bg_img_div:
                    import re
                    bg_url_match = re.search(r'background-image:\s*url\([\'"](.*?)[\'"]\)', bg_img_div['style'])
                    if bg_url_match:
                        cover_url = bg_url_match.group(1)
                        # 处理相对URL
                        if isinstance(cover_url, str) and cover_url.startswith('/'):
                            cover_url = f"https://www.baidu.com{cover_url}"
            
            # 过滤掉无意义的结果
            if title == "无标题" and link == "无链接":
                continue
            
            results.append({
                '序号': idx,
                '标题': title,
                '链接': link,
                '摘要': abstract,
                '封面URL': cover_url
            })
        
        return results
        
    except requests.RequestException as e:
        print(f"请求错误: {e}")
        return []
    except Exception as e:
        print(f"解析错误: {e}")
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
        <title>百度搜索结果 - __SEARCH_KEYWORD__</title>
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
            .result-link { color: #006621; font-size: 14px; margin-bottom: 10px; word-break: break-all; }
            .result-abstract { color: #5f6368; line-height: 1.6; }
            .footer { text-align: center; margin-top: 40px; padding: 20px; color: #666; font-size: 14px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>百度搜索结果 - __SEARCH_KEYWORD__</h1>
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
            <div class="result-link">{result['链接']}</div>
            {f'<div class="result-cover"><img src="{result["封面URL"]}" alt="封面" style="max-width: 200px; max-height: 150px; border-radius: 4px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);"></div>' if result['封面URL'] != '无封面' else ''}
            <div class="result-abstract">{result['摘要']}</div>
        </div>
        """
        result_items += result_item
    
    # 获取当前时间
    from datetime import datetime
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # 使用字符串替换填充模板
    html_content = html_template.replace('__SEARCH_KEYWORD__', search_keyword)
    html_content = html_content.replace('__RESULT_ITEMS__', result_items)
    html_content = html_content.replace('__TOTAL_RESULTS__', str(len(results)))
    html_content = html_content.replace('__CURRENT_TIME__', current_time)
    
    # 生成文件名
    import re
    safe_keyword = re.sub(r'[^\w\u4e00-\u9fa5]', '_', search_keyword)
    html_file_path = f"baidu_search_result_{safe_keyword}.html"
    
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
        search_keyword = "成都"
        if not api_mode:
            print(f"未提供搜索关键词，使用默认关键词: {search_keyword}")

    
    if not api_mode:
        print("百度搜索爬虫")
        print("=" * 50)
        print(f"\n正在搜索: {search_keyword}")
        print("=" * 50)
    
    # 调用爬虫函数
    results = baidu_spider(search_keyword)
    
    # API模式：返回JSON格式结果
    if api_mode:
        import json
        import sys
        # 转换结果格式，去除序号字段
        json_results = []
        for result in results:
            json_result = {
                "keyword": search_keyword,
                "title": result["标题"],
                "link": result["链接"],
                "abstract": result["摘要"],
                "cover_url": result["封面URL"],
                "source": "百度"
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
                print(f"封面URL: {result['封面URL']}")
                print("-" * 50)
            if len(results) > 5:
                print(f"... 省略 {len(results) - 5} 条结果")
            
            # 生成HTML文件
            print("\n正在生成HTML文件...")
            html_file_path = generate_html(results, search_keyword)
            print(f"HTML文件已生成: {html_file_path}")
        else:
            print("未找到搜索结果")
