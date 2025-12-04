import sqlite3

# 连接到数据库
conn = sqlite3.connect('smart_lookout.db')
cursor = conn.cursor()

# 查询表结构
cursor.execute('PRAGMA table_info(search_results)')
rows = cursor.fetchall()

print('数据库表结构:')
print('字段名 | 数据类型 | 是否主键 | 默认可为空 | 默认值')
print('-' * 60)
for row in rows:
    print(f'{row[1]} | {row[2]} | {"是" if row[5] == 1 else "否"} | {"否" if row[3] == 0 else "是"} | {row[4]}')

# 关闭连接
conn.close()