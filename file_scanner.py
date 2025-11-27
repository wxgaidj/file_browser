#!/usr/bin/python
# -*- coding: utf-8 -*-

import os, sqlite3

ROOT = r"/home/jyapp/wxg"
DB = "file_index.db"

conn = sqlite3.connect(DB)
c = conn.cursor()

# 创建文件表和目录表，添加 deletable 字段（0=不可删除，1=可删除）
c.execute("DROP TABLE IF EXISTS files")
c.execute("""CREATE TABLE files(
    path TEXT PRIMARY KEY,
    name TEXT,
    size INT,
    mtime INT,
    deletable INT DEFAULT 0
)""")
c.execute("CREATE INDEX IF NOT EXISTS idx_files_path ON files(path)")
c.execute("CREATE INDEX IF NOT EXISTS idx_files_name ON files(name)")

c.execute("DROP TABLE IF EXISTS dirs")
c.execute("""CREATE TABLE dirs(
    path TEXT PRIMARY KEY,
    name TEXT,
    deletable INT DEFAULT 0
)""")
c.execute("CREATE INDEX IF NOT EXISTS idx_dirs_path ON dirs(path)")
c.execute("CREATE INDEX IF NOT EXISTS idx_dirs_name ON dirs(name)")

conn.commit()

# 统计信息
total_dirs = 0
total_files = 0
symlink_dirs = 0
symlink_files = 0

# followlinks=True 会跟随符号链接
for root, dirs, files in os.walk(ROOT, followlinks=True):
    rel_root = os.path.relpath(root, ROOT)
    
    # 保存目录，初始化时标记为不可删除（deletable=0）
    # 检查是否已存在（避免符号链接循环导致重复）
    c.execute("SELECT 1 FROM dirs WHERE path=?", (rel_root,))
    if not c.fetchone():
        c.execute("INSERT INTO dirs VALUES (?, ?, ?)", (rel_root, os.path.basename(root), 0))
        total_dirs += 1
        # 检查是否为符号链接
        if os.path.islink(os.path.join(ROOT, rel_root)):
            symlink_dirs += 1
    
    # 保存文件，初始化时标记为不可删除（deletable=0）
    for f in files:
        full_path = os.path.join(root, f)
        rel_path = os.path.relpath(full_path, ROOT)
        
        # 检查是否已存在（避免符号链接循环导致重复）
        c.execute("SELECT 1 FROM files WHERE path=?", (rel_path,))
        if not c.fetchone():
            try:
                stat = os.stat(full_path)
                c.execute("INSERT INTO files VALUES (?, ?, ?, ?, ?)", 
                         (rel_path, f, stat.st_size, int(stat.st_mtime), 0))
                total_files += 1
                # 检查是否为符号链接
                if os.path.islink(full_path):
                    symlink_files += 1
            except Exception as e:
                print(f"警告：无法访问文件 {full_path}: {e}")

conn.commit()
conn.close()

print("=" * 60)
print("索引完成！")
print("=" * 60)
print(f"总目录数: {total_dirs} (其中符号链接: {symlink_dirs})")
print(f"总文件数: {total_files} (其中符号链接: {symlink_files})")
print("所有文件和目录已标记为不可删除")
print("=" * 60)
