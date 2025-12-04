from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, make_response
import sqlite3
import os
import sys
import datetime
import subprocess
import json
import csv
from io import StringIO
from werkzeug.security import generate_password_hash, check_password_hash

# 创建Flask应用
app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # 用于会话加密

# 数据库配置
DATABASE = 'smart_lookout.db'

# 初始化数据库

def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # 创建用户表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # 创建搜索结果表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS search_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        keyword TEXT NOT NULL,
        title TEXT NOT NULL,
        link TEXT NOT NULL,
        abstract TEXT,
        cover_url TEXT,
        source TEXT,
        publish_time TEXT,
        search_time DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    
    # 创建AI报告表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS ai_reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT,
        content TEXT NOT NULL,
        generated_by INTEGER,
        generated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (generated_by) REFERENCES users(id)
    )
    ''')

    
    # 检查是否已有管理员用户
    cursor.execute('SELECT * FROM users WHERE username = ?', ('admin',))
    if not cursor.fetchone():
        # 创建默认管理员用户，密码为admin888
        hashed_password = generate_password_hash('admin888')
        cursor.execute('INSERT INTO users (username, password) VALUES (?, ?)', ('admin', hashed_password))
    
    conn.commit()
    conn.close()

# 登录路由
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()
        
        if user and check_password_hash(user[2], password):
            session['user_id'] = user[0]
            session['username'] = user[1]
            return redirect(url_for('index'))
        else:
            flash('用户名或密码错误')
    
    return render_template('login.html')

# 登出路由
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# 后台主页路由
@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html', username=session['username'])


# 数据仓库路由
@app.route('/data_warehouse')
def data_warehouse():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('data_warehouse.html')

# AI报告路由
@app.route('/ai_report')
def ai_report():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('ai_report.html')

# API: 百度搜索爬虫对接
@app.route('/api/search', methods=['POST'])
def api_search():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'})
    
    data = request.get_json()
    keyword = data.get('keyword', '').strip()
    
    if not keyword:
        return jsonify({'success': False, 'message': '请输入搜索关键字'})
    
    try:
        all_results = []
        
        # 1. 调用百度爬虫脚本
        baidu_result = subprocess.run(
            [sys.executable, 'baidu_spider.py', keyword, '--api'],
            capture_output=True,
            text=False,  # 使用二进制模式，避免解码问题
            cwd=os.path.dirname(os.path.abspath(__file__))
        )
        
        if baidu_result.returncode == 0:
            # 解析百度爬虫输出
            baidu_output = baidu_result.stdout.decode('utf-8', errors='replace')
            baidu_output = baidu_output.strip()
            if baidu_output:
                try:
                    baidu_results = json.loads(baidu_output)
                    if isinstance(baidu_results, list):
                        all_results.extend(baidu_results)
                except json.JSONDecodeError:
                    # 如果解析失败，尝试找到第一个{和最后一个}来提取JSON
                    start_idx = baidu_output.find('{')
                    end_idx = baidu_output.rfind('}') + 1
                    if start_idx != -1 and end_idx != -1:
                        json_part = baidu_output[start_idx:end_idx]
                        try:
                            baidu_results = json.loads(json_part)
                            if isinstance(baidu_results, list):
                                all_results.extend(baidu_results)
                        except json.JSONDecodeError:
                            pass
        
        # 2. 调用雅安市人民政府网站爬虫脚本
        yaan_result = subprocess.run(
            [sys.executable, 'yaan_spider.py', '--api', keyword],
            capture_output=True,
            text=False,
            cwd=os.path.dirname(os.path.abspath(__file__))
        )
        
        if yaan_result.returncode == 0:
            # 解析雅安市人民政府网站爬虫输出
            yaan_output = yaan_result.stdout.decode('utf-8', errors='replace')
            yaan_output = yaan_output.strip()
            if yaan_output:
                try:
                    yaan_results = json.loads(yaan_output)
                    if isinstance(yaan_results, list):
                        all_results.extend(yaan_results)
                except json.JSONDecodeError:
                    pass
        
        return jsonify({'success': True, 'results': all_results})
    except Exception as e:
        return jsonify({'success': False, 'message': f'搜索失败: {str(e)}'})

# API: 保存单个搜索结果
@app.route('/api/save_result', methods=['POST'])
def api_save_result():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'})
    
    data = request.get_json()
    
    # 检查是否是批量保存（数组）
    if isinstance(data, list):
        # 批量保存逻辑
        if len(data) == 0:
            return jsonify({'success': False, 'message': '没有需要保存的数据'})
        
        try:
            conn = sqlite3.connect(DATABASE)
            cursor = conn.cursor()
            
            # 开始事务
            conn.execute('BEGIN TRANSACTION')
            
            saved_count = 0
            for item in data:
                keyword = item.get('keyword', '')
                title = item.get('title', '')
                link = item.get('link', '')
                abstract = item.get('abstract', '')
                cover_url = item.get('cover_url', '')
                source = item.get('source', '')
                publish_time = item.get('publish_time', '')
                
                if all([keyword, title, link]):
                    cursor.execute('''
                    INSERT INTO search_results (keyword, title, link, abstract, cover_url, source, publish_time)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (keyword, title, link, abstract, cover_url, source, publish_time))
                    saved_count += 1
            
            # 提交事务
            conn.commit()
            conn.close()
            
            return jsonify({'success': True, 'message': f'成功保存 {saved_count} 条记录'})
        except Exception as e:
            return jsonify({'success': False, 'message': f'批量保存失败: {str(e)}'})
    else:
        # 单条保存逻辑
        keyword = data.get('keyword', '')
        title = data.get('title', '')
        link = data.get('link', '')
        abstract = data.get('abstract', '')
        cover_url = data.get('cover_url', '')
        source = data.get('source', '')
        publish_time = data.get('publish_time', '')
        
        if not all([keyword, title, link]):
            return jsonify({'success': False, 'message': '缺少必要字段'})
        
        try:
            conn = sqlite3.connect(DATABASE)
            cursor = conn.cursor()
            
            # 插入数据
            cursor.execute('''
            INSERT INTO search_results (keyword, title, link, abstract, cover_url, source, publish_time)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (keyword, title, link, abstract, cover_url, source, publish_time))
            
            conn.commit()
            conn.close()
            
            return jsonify({'success': True, 'message': '保存成功'})
        except Exception as e:
            return jsonify({'success': False, 'message': f'保存失败: {str(e)}'})

# API: 数据仓库 - 获取数据列表
@app.route('/api/data_warehouse', methods=['GET'])
def api_data_warehouse():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'})
    
    # 获取请求参数
    page = int(request.args.get('page', 1))
    keyword = request.args.get('keyword', '').strip()
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    
    # 设置每页数据量
    per_page = 10
    offset = (page - 1) * per_page
    
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # 构建查询条件
        conditions = []
        params = []
        
        if keyword:
            conditions.append("(keyword LIKE ? OR title LIKE ? OR abstract LIKE ?)")
            keyword_param = f"%{keyword}%"
            params.extend([keyword_param, keyword_param, keyword_param])
        
        if start_date:
            conditions.append("search_time >= ?")
            params.append(start_date)
        
        if end_date:
            conditions.append("search_time <= ?")
            params.append(f"{end_date} 23:59:59")
        
        # 构建查询语句
        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
        
        # 查询总数据量
        cursor.execute(f"SELECT COUNT(*) FROM search_results{where_clause}", params)
        total_count = cursor.fetchone()[0]
        
        # 查询数据
        cursor.execute(f"SELECT id, keyword, title, link, abstract, cover_url, search_time FROM search_results{where_clause} ORDER BY search_time DESC LIMIT ? OFFSET ?", params + [per_page, offset])
        results = cursor.fetchall()
        
        # 查询今日新增
        cursor.execute("SELECT COUNT(*) FROM search_results WHERE DATE(search_time) = DATE('now')")
        today_count = cursor.fetchone()[0]
        
        # 查询关键词数量
        cursor.execute("SELECT COUNT(DISTINCT keyword) FROM search_results")
        unique_keywords = cursor.fetchone()[0]
        
        conn.close()
        
        # 格式化结果
        formatted_results = []
        for result in results:
            formatted_results.append({
                'id': result[0],
                'keyword': result[1],
                'title': result[2],
                'link': result[3],
                'abstract': result[4],
                'cover_url': result[5],
                'search_time': result[6]
            })
        
        # 计算总页数
        total_pages = (total_count + per_page - 1) // per_page
        
        return jsonify({
            'success': True,
            'results': formatted_results,
            'pagination': {
                'current_page': page,
                'total_pages': total_pages,
                'total_count': total_count,
                'per_page': per_page
            },
            'stats': {
                'total_count': total_count,
                'today_count': today_count,
                'unique_keywords': unique_keywords
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'获取数据失败: {str(e)}'})

# API: 数据仓库 - 删除单个数据
@app.route('/api/data_warehouse/<int:id>', methods=['DELETE'])
def api_delete_data(id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'})
    
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # 删除数据
        cursor.execute("DELETE FROM search_results WHERE id = ?", (id,))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': '删除成功'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'删除失败: {str(e)}'})

# API: 数据仓库 - 删除选中数据
@app.route('/api/data_warehouse/delete_selected', methods=['POST'])
def api_delete_selected_data():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'})
    
    data = request.get_json()
    ids = data.get('ids', [])
    
    if not ids or not isinstance(ids, list):
        return jsonify({'success': False, 'message': '请选择要删除的数据'})
    
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # 删除数据
        placeholders = ', '.join(['?'] * len(ids))
        cursor.execute(f"DELETE FROM search_results WHERE id IN ({placeholders})", ids)
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': f'成功删除 {len(ids)} 条数据'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'删除失败: {str(e)}'})

# API: 生成AI报告
@app.route('/api/generate_report', methods=['POST'])
def api_generate_report():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'})
    
    data = request.get_json()
    data_ids = data.get('data_ids', [])
    title = data.get('title', 'AI报告')
    description = data.get('description', '')
    
    if not data_ids or not isinstance(data_ids, list):
        return jsonify({'success': False, 'message': '请选择要分析的数据'})
    
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # 查询选中的数据
        placeholders = ', '.join(['?'] * len(data_ids))
        cursor.execute(f"SELECT keyword, title, abstract FROM search_results WHERE id IN ({placeholders}) ORDER BY search_time DESC", data_ids)
        selected_data = cursor.fetchall()
        
        if not selected_data:
            return jsonify({'success': False, 'message': '未找到选中的数据'})
        
        # 简单的AI报告生成逻辑（模拟AI分析）
        report_content = f"# {title}\n\n"
        report_content += f"## 报告描述\n{description}\n\n"
        report_content += f"## 数据概览\n"
        report_content += f"- 分析数据条数: {len(selected_data)}\n"
        
        # 统计关键词
        keywords = {}
        for item in selected_data:
            keyword = item[0]
            keywords[keyword] = keywords.get(keyword, 0) + 1
        
        report_content += f"- 涉及关键词: {len(keywords)}\n"
        report_content += "\n## 关键词分布\n"
        for keyword, count in sorted(keywords.items(), key=lambda x: x[1], reverse=True):
            report_content += f"- {keyword}: {count}条数据\n"
        
        # 数据摘要
        report_content += "\n## 数据摘要\n"
        for i, item in enumerate(selected_data, 1):
            report_content += f"### {i}. {item[1]}\n"
            report_content += f"关键词: {item[0]}\n"
            report_content += f"摘要: {item[2]}\n\n"
        
        # 生成结论
        report_content += "## 分析结论\n"
        report_content += "1. 数据涵盖多个关键词，反映了不同主题的信息需求\n"
        report_content += "2. 可以进一步深入分析各个关键词的相关度和趋势\n"
        report_content += "3. 建议关注高频关键词的最新动态和发展趋势\n\n"
        
        report_content += f"## 报告生成时间\n{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        
        # 保存报告到数据库
        cursor.execute('''
        INSERT INTO ai_reports (title, description, content, generated_by)
        VALUES (?, ?, ?, ?)
        ''', (title, description, report_content, session['user_id']))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': '报告生成成功',
            'report_content': report_content
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'生成报告失败: {str(e)}'})

# API: 导出PDF
@app.route('/api/export_pdf', methods=['POST'])
def api_export_pdf():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'})
    
    data = request.get_json()
    title = data.get('title', 'AI报告')
    content = data.get('content', '')
    
    if not content:
        return jsonify({'success': False, 'message': '报告内容不能为空'})
    
    try:
        # 简单的PDF生成逻辑（使用字符串模拟）
        # 在实际项目中，可以使用reportlab、fpdf等库生成PDF
        pdf_content = f"PDF文档: {title}\n\n{content}"
        
        # 设置响应头
        response = make_response(pdf_content)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename={title}_{datetime.now().strftime("%Y%m%d%H%M%S")}.pdf'
        
        return response
    except Exception as e:
        return jsonify({'success': False, 'message': f'导出PDF失败: {str(e)}'})

# API: 获取历史报告
@app.route('/api/history_reports', methods=['GET'])
def api_history_reports():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'})
    
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # 查询历史报告
        cursor.execute("SELECT id, title, description, generated_at FROM ai_reports ORDER BY generated_at DESC")
        reports = cursor.fetchall()
        
        conn.close()
        
        # 格式化结果
        formatted_reports = []
        for report in reports:
            formatted_reports.append({
                'id': report[0],
                'title': report[1],
                'description': report[2],
                'created_at': report[3]
            })
        
        return jsonify({
            'success': True,
            'reports': formatted_reports
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'获取历史报告失败: {str(e)}'})

# API: 查看报告详情
@app.route('/api/view_report/<int:report_id>', methods=['GET'])
def api_view_report(report_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'})
    
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # 查询报告详情
        cursor.execute("SELECT id, title, description, content, generated_at FROM ai_reports WHERE id = ?", (report_id,))
        report = cursor.fetchone()
        
        conn.close()
        
        if not report:
            return jsonify({'success': False, 'message': '报告不存在'})
        
        return jsonify({
            'success': True,
            'report': {
                'id': report[0],
                'title': report[1],
                'description': report[2],
                'content': report[3],
                'created_at': report[4]
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'查看报告失败: {str(e)}'})

# API: 下载报告PDF
@app.route('/api/download_pdf/<int:report_id>', methods=['GET'])
def api_download_pdf(report_id):
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': '请先登录'})
    
    try:
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # 查询报告详情
        cursor.execute("SELECT title, content FROM ai_reports WHERE id = ?", (report_id,))
        report = cursor.fetchone()
        
        conn.close()
        
        if not report:
            return jsonify({'success': False, 'message': '报告不存在'})
        
        title, content = report
        
        # 简单的PDF生成逻辑
        pdf_content = f"PDF文档: {title}\n\n{content}"
        
        # 设置响应头
        response = make_response(pdf_content)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename=report_{report_id}_{datetime.now().strftime("%Y%m%d")}.pdf'
        
        return response
    except Exception as e:
        return jsonify({'success': False, 'message': f'下载PDF失败: {str(e)}'})

if __name__ == '__main__':
    # 初始化数据库
    init_db()
    # 启动应用
    app.run(debug=True)
