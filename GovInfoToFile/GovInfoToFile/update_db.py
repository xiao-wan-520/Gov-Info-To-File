import sqlite3

# 连接到数据库
conn = sqlite3.connect('smart_lookout.db')
cursor = conn.cursor()

# 添加source和publish_time字段
try:
    cursor.execute('ALTER TABLE search_results ADD COLUMN source TEXT')
    cursor.execute('ALTER TABLE search_results ADD COLUMN publish_time TEXT')
    conn.commit()
    print('成功添加source和publish_time字段')
except sqlite3.OperationalError as e:
    if 'duplicate column name' in str(e):
        print('字段已存在')
    else:
        print(f'添加字段失败: {e}')

# 验证表结构
cursor.execute('PRAGMA table_info(search_results)')
rows = cursor.fetchall()

print('\n更新后的数据库表结构:')
print('字段名 | 数据类型 | 是否主键 | 默认可为空 | 默认值')
print('-' * 60)
for row in rows:
    print(f'{row[1]} | {row[2]} | {"是" if row[5] == 1 else "否"} | {"否" if row[3] == 0 else "是"} | {row[4]}')

# 关闭连接
conn.close()