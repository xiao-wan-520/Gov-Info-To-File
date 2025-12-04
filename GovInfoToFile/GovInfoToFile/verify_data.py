import sqlite3

# 连接到数据库
conn = sqlite3.connect('smart_lookout.db')
cursor = conn.cursor()

# 查询搜索结果表中的数据
cursor.execute('SELECT * FROM search_results ORDER BY id DESC LIMIT 10')
rows = cursor.fetchall()

print('搜索结果表中的最新10条数据:')
print('-' * 120)
print(f'ID | 关键词 | 标题 | 链接 | 摘要 | 封面URL | 搜索时间 | 来源 | 发布时间')
print('-' * 120)

for row in rows:
    # 格式化输出，截断过长的字段
    keyword = row[1] if row[1] else ''
    title = row[2][:20] + '...' if row[2] and len(row[2]) > 20 else row[2] if row[2] else ''
    link = row[3][:20] + '...' if row[3] and len(row[3]) > 20 else row[3] if row[3] else ''
    abstract = row[4][:20] + '...' if row[4] and len(row[4]) > 20 else row[4] if row[4] else ''
    cover_url = row[5][:20] + '...' if row[5] and len(row[5]) > 20 else row[5] if row[5] else ''
    search_time = row[6] if row[6] else ''
    source = row[7] if row[7] else ''
    publish_time = row[8] if row[8] else ''
    
    print(f'{row[0]} | {keyword} | {title} | {link} | {abstract} | {cover_url} | {search_time} | {source} | {publish_time}')

# 统计总记录数
cursor.execute('SELECT COUNT(*) FROM search_results')
total = cursor.fetchone()[0]
print(f'\n总记录数: {total}')

# 关闭连接
conn.close()