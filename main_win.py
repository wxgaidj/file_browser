#!/usr/bin/python
# -*- coding: utf-8 -*-

import os
import sqlite3
import mimetypes
import math
from datetime import datetime

from fastapi import FastAPI, Request, Depends, HTTPException, Form, UploadFile, File
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader
import shutil
from urllib.parse import quote
import zipfile
import io

# ------------------------------
# 配置
# ------------------------------
DB = "file_index.db"
ROOT = r"/home/jyapp/wxg"  # 使用原始字符串，或者改为 "demo_root" 使用项目目录
PAGE_SIZE = 20
USERNAME = "admin"
PASSWORD = "admin123"

# 文件上传限制
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB，可根据需求调整
MAX_UPLOAD_FILES = 100  # 单次拖拽上传最多文件数
ALLOWED_EXTENSIONS = {'.pdf', '.doc', '.jpg', '.png'}  # None表示允许所有类型，或设置为 {'.pdf', '.doc', '.jpg', '.png', '.zip'}

# ------------------------------
# App 初始化
# ------------------------------
app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Environment(loader=FileSystemLoader("templates"))
templates.filters['datetimeformat'] = lambda ts: datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
templates.filters['urlencode'] = lambda s: quote(str(s), safe='')

# ------------------------------
# 数据库索引操作
# ------------------------------
def add_file_to_index(file_path: str, deletable: int = 1):
    """添加文件到索引，默认可删除"""
    abs_path = os.path.join(ROOT, file_path)
    if not os.path.isfile(abs_path):
        return
    stat = os.stat(abs_path)
    filename = os.path.basename(file_path)
    
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    # 先删除可能存在的旧记录
    c.execute("DELETE FROM files WHERE path=?", (file_path,))
    # 插入新记录，用户上传的文件标记为可删除（deletable=1）
    c.execute("INSERT INTO files VALUES (?, ?, ?, ?, ?)", 
              (file_path, filename, stat.st_size, int(stat.st_mtime), deletable))
    conn.commit()
    conn.close()

def add_dir_to_index(dir_path: str, deletable: int = 1):
    """添加目录到索引，默认可删除"""
    abs_path = os.path.join(ROOT, dir_path)
    if not os.path.isdir(abs_path):
        return
    dirname = os.path.basename(dir_path)
    
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    # 先删除可能存在的旧记录
    c.execute("DELETE FROM dirs WHERE path=?", (dir_path,))
    # 插入新记录，用户创建的目录标记为可删除（deletable=1）
    c.execute("INSERT INTO dirs VALUES (?, ?, ?)", (dir_path, dirname, deletable))
    conn.commit()
    conn.close()

def remove_file_from_index(file_path: str):
    """从索引中删除文件"""
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("DELETE FROM files WHERE path=?", (file_path,))
    conn.commit()
    conn.close()

def remove_dir_from_index(dir_path: str):
    """从索引中删除目录及其所有子文件和子目录"""
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    # 删除目录本身
    c.execute("DELETE FROM dirs WHERE path=?", (dir_path,))
    # 删除该目录下的所有子目录（使用LIKE匹配）
    c.execute("DELETE FROM dirs WHERE path LIKE ?", (f"{dir_path}/%",))
    # 删除该目录下的所有文件
    c.execute("DELETE FROM files WHERE path LIKE ?", (f"{dir_path}/%",))
    conn.commit()
    conn.close()

# ------------------------------
# 登录验证
# ------------------------------
def check_login(request: Request):
    """依赖，用于验证登录"""
    if not request.cookies.get("logged"):
        raise HTTPException(status_code=401)

# ------------------------------
# 高亮关键字
# ------------------------------
def highlight(text: str, keyword: str):
    if not keyword:
        return text
    return text.replace(keyword, f"<b style='color:red'>{keyword}</b>")

# ------------------------------
# 首页
# ------------------------------
@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    # 如果已登录，跳转到浏览页面
    if request.cookies.get("logged"):
        return RedirectResponse("/browse", status_code=302)
    tpl = templates.get_template("index.html")
    return tpl.render(error="")

@app.post("/login")
def login(username: str = Form(...), password: str = Form(...)):
    if username == USERNAME and password == PASSWORD:
        resp = RedirectResponse("/browse", status_code=302)
        resp.set_cookie("logged", "1")
        return resp
    # 登录失败，返回首页并显示错误
    tpl = templates.get_template("index.html")
    return HTMLResponse(tpl.render(error="账号或密码错误"))

# ------------------------------
# 浏览目录（优化版：从数据库读取）
# ------------------------------
@app.get("/browse", response_class=HTMLResponse)
def browse(path: str = "", page: int = 1, request: Request = None, _: None = Depends(check_login)):
    abs_path = os.path.join(ROOT, path)
    if not os.path.isdir(abs_path):
        raise HTTPException(404, "目录不存在")
    
    # 从数据库查询当前目录下的子目录和文件
    conn = sqlite3.connect(DB, timeout=10.0)
    c = conn.cursor()
    
    # 查询子目录（只查询直接子目录）
    if path:
        # 子目录的 path 应该是 path/dirname 格式
        dir_pattern = f"{path}/%"
        c.execute("""
            SELECT name, path, deletable 
            FROM dirs 
            WHERE path LIKE ? AND path NOT LIKE ?
            ORDER BY name
        """, (dir_pattern, f"{path}/%/%"))
    else:
        # 根目录下的子目录，path 不包含 /
        c.execute("""
            SELECT name, path, deletable 
            FROM dirs 
            WHERE path NOT LIKE '%/%' AND path != '.'
            ORDER BY name
        """)
    
    dir_results = c.fetchall()
    all_dirs = [name for name, _, _ in dir_results]
    dir_deletable = {name: deletable for name, _, deletable in dir_results}
    
    # 查询文件（只查询当前目录下的文件）
    if path:
        file_pattern = f"{path}/%"
        c.execute("""
            SELECT name, path, deletable, size, mtime
            FROM files 
            WHERE path LIKE ? AND path NOT LIKE ?
            ORDER BY name
        """, (file_pattern, f"{path}/%/%"))
    else:
        # 根目录下的文件，path 不包含 /
        c.execute("""
            SELECT name, path, deletable, size, mtime
            FROM files 
            WHERE path NOT LIKE '%/%'
            ORDER BY name
        """)
    
    file_results = c.fetchall()
    all_files = [name for name, _, _, _, _ in file_results]
    file_deletable = {name: deletable for name, _, deletable, _, _ in file_results}
    file_info = {name: {'size': size, 'mtime': mtime} for name, _, _, size, mtime in file_results}
    
    conn.close()
    
    # 检查目录是否为空和是否为符号链接（只检查当前页的）
    dir_is_empty = {}
    dir_is_symlink = {}
    file_is_symlink = {}
    
    # 分页计算
    total_items = len(all_dirs) + len(all_files)
    total_pages = max(1, math.ceil(total_items / PAGE_SIZE))
    page = max(1, min(page, total_pages))  # 确保页码有效
    
    start = (page - 1) * PAGE_SIZE
    end = start + PAGE_SIZE
    
    # 合并目录和文件后分页
    all_items = [(d, 'dir') for d in all_dirs] + [(f, 'file') for f in all_files]
    page_items = all_items[start:end]
    
    dirs = [item[0] for item in page_items if item[1] == 'dir']
    files = [item[0] for item in page_items if item[1] == 'file']
    
    # 只检查当前页显示的项目（优化性能）
    for d in dirs:
        dir_abs_path = os.path.join(abs_path, d)
        try:
            dir_is_empty[d] = len(os.listdir(dir_abs_path)) == 0
        except:
            dir_is_empty[d] = False
        dir_is_symlink[d] = os.path.islink(dir_abs_path)
    
    for f in files:
        file_abs_path = os.path.join(abs_path, f)
        file_is_symlink[f] = os.path.islink(file_abs_path)
    
    tpl = templates.get_template("browse.html")
    return tpl.render(
        path=path, dirs=dirs, files=files,
        page=page, total_pages=total_pages,
        total_dirs=len(all_dirs), total_files=len(all_files),
        dir_deletable=dir_deletable, file_deletable=file_deletable,
        dir_is_empty=dir_is_empty,
        dir_is_symlink=dir_is_symlink, file_is_symlink=file_is_symlink,
        file_info=file_info
    )

# ------------------------------
# 查看文件（文本/图片/PDF）
# ------------------------------
@app.get("/view")
def view(path: str, request: Request = None, _: None = Depends(check_login)):
    abs_path = os.path.join(ROOT, path)
    if not os.path.isfile(abs_path):
        raise HTTPException(404)
    mime, _ = mimetypes.guess_type(abs_path)
    if mime:
        if mime.startswith("text"):
            with open(abs_path, "r", encoding="utf8", errors="ignore") as f:
                return HTMLResponse(f"<pre>{f.read()}</pre>")
        elif mime.startswith("image"):
            return FileResponse(abs_path)
        elif mime == "application/pdf":
            return HTMLResponse(f'<embed src="/download?path={path}" type="application/pdf" width="100%" height="100%">')
    return FileResponse(abs_path)

# ------------------------------
# 下载文件
# ------------------------------
@app.get("/download")
def download(path: str, request: Request = None, _: None = Depends(check_login)):
    abs_path = os.path.join(ROOT, path)
    if not os.path.isfile(abs_path):
        raise HTTPException(404)
    return FileResponse(abs_path)

# ------------------------------
# 打包下载目录
# ------------------------------
@app.get("/download_zip")
def download_zip(path: str = "", request: Request = None, _: None = Depends(check_login)):
    abs_path = os.path.join(ROOT, path)
    if not os.path.isdir(abs_path):
        raise HTTPException(404, "目录不存在")
    
    # 创建内存中的 ZIP 文件
    zip_buffer = io.BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        # 遍历目录下的所有文件和目录
        for root, dirs, files in os.walk(abs_path):
            # 添加空目录
            for dir_name in dirs:
                dir_path = os.path.join(root, dir_name)
                # 检查是否为空目录
                if not os.listdir(dir_path):
                    # 计算相对路径
                    arcname = os.path.relpath(dir_path, abs_path)
                    # 在 ZIP 中创建空目录（目录名后加 /）
                    zip_file.writestr(arcname + '/', '')
            
            # 添加文件
            for file in files:
                file_path = os.path.join(root, file)
                # 计算相对路径（相对于要打包的目录）
                arcname = os.path.relpath(file_path, abs_path)
                try:
                    zip_file.write(file_path, arcname)
                except Exception as e:
                    # 跳过无法读取的文件
                    print(f"无法打包文件 {file_path}: {e}")
                    continue
    
    # 重置缓冲区指针到开始位置
    zip_buffer.seek(0)
    
    # 生成 ZIP 文件名
    dir_name = os.path.basename(abs_path) if path else "root"
    zip_filename = f"{dir_name}.zip"
    
    # 返回 ZIP 文件
    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={quote(zip_filename)}"}
    )

# ------------------------------
# 搜索文件/目录（分页、高亮、高级搜索）
# ------------------------------
@app.get("/search", response_class=HTMLResponse)
def search(
    q: str = "", ext: str = "", min_size: int = 0, max_size: int = 0,
    date_from: str = "", date_to: str = "", page: int = 1,
    request: Request = None, _: None = Depends(check_login)
):
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    # 搜索目录
    dir_sql = "SELECT path,name FROM dirs WHERE 1=1"
    dir_params = []
    if q:
        dir_sql += " AND name LIKE ?"
        dir_params.append(f"%{q}%")
    c.execute(dir_sql, dir_params)
    dir_results = c.fetchall()

    # 搜索文件
    file_sql = "SELECT path,name,size,mtime FROM files WHERE 1=1"
    file_params = []
    if q:
        file_sql += " AND name LIKE ?"
        file_params.append(f"%{q}%")
    if ext:
        file_sql += " AND name LIKE ?"
        file_params.append(f"%.{ext}")
    if min_size > 0:
        file_sql += " AND size>=?"
        file_params.append(min_size)
    if max_size > 0:
        file_sql += " AND size<=?"
        file_params.append(max_size)
    if date_from:
        file_sql += " AND mtime>=?"
        file_params.append(int(datetime.fromisoformat(date_from).timestamp()))
    if date_to:
        file_sql += " AND mtime<=?"
        file_params.append(int(datetime.fromisoformat(date_to).timestamp()))
    c.execute(file_sql, file_params)
    file_results = c.fetchall()
    conn.close()

    # 分页
    total = len(file_results)
    pages = max(1, math.ceil(total / PAGE_SIZE))
    start = (page - 1) * PAGE_SIZE
    items = file_results[start:start + PAGE_SIZE]
    
    # 为每个文件计算父目录路径
    items_with_parent = []
    for path, name, size, mtime in items:
        parent_dir = os.path.dirname(path).replace('\\', '/')  # Windows 路径兼容
        items_with_parent.append((path, name, size, mtime, parent_dir))

    tpl = templates.get_template("search.html")
    return tpl.render(
        q=q, ext=ext, min_size=min_size, max_size=max_size,
        date_from=date_from, date_to=date_to,
        dir_results=dir_results, items=items_with_parent, page=page, pages=pages,
        total_files=total,
        highlight=lambda t: highlight(t, q)
    )

# ------------------------------
# 上传文件
# ------------------------------
@app.post("/upload")
async def upload_file(path: str = Form(""), file: UploadFile = File(...), _: None = Depends(check_login)):
    try:
        # 安全检查
        validate_path_security(path)
        validate_file_extension(file.filename)
        
        abs_path = os.path.join(ROOT, path)
        if not os.path.isdir(abs_path):
            raise HTTPException(404, "目录不存在")
        
        # 读取并检查文件大小
        content = await file.read()
        file_size = len(content)
        
        if file_size > MAX_FILE_SIZE:
            raise HTTPException(413, f"文件过大，最大允许 {MAX_FILE_SIZE // 1024 // 1024}MB")
        
        if file_size == 0:
            raise HTTPException(400, "文件为空")
        
        # 清理文件名
        filename = validate_filename(file.filename)
        file_path = os.path.join(abs_path, filename)
        
        # 写入文件
        with open(file_path, "wb") as f:
            f.write(content)
        
        # 添加到索引
        rel_path = os.path.join(path, filename) if path else filename
        add_file_to_index(rel_path)
        
        return RedirectResponse(f"/browse?path={path}", status_code=302)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"上传失败: {str(e)}")

# ------------------------------
# 辅助函数：验证文件
# ------------------------------
def validate_filename(filename: str) -> str:
    """验证并清理文件名"""
    import re
    # 移除路径分隔符和危险字符
    filename = filename.replace('\\', '/').split('/')[-1]
    # 限制文件名长度
    if len(filename) > 255:
        name, ext = os.path.splitext(filename)
        filename = name[:255-len(ext)] + ext
    return filename

def validate_file_extension(filename: str):
    """验证文件扩展名"""
    if ALLOWED_EXTENSIONS is None:
        return True
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"不允许的文件类型: {ext}")

def validate_path_security(path: str):
    """验证路径安全性，防止路径遍历攻击"""
    if '..' in path or path.startswith('/') or path.startswith('\\'):
        raise HTTPException(403, "非法路径")
    
    abs_path = os.path.abspath(os.path.join(ROOT, path))
    root_abs = os.path.abspath(ROOT)
    if not abs_path.startswith(root_abs):
        raise HTTPException(403, "路径越界")

# ------------------------------
# AJAX 上传文件（支持文件夹）
# ------------------------------
@app.post("/upload_ajax")
async def upload_file_ajax(
    path: str = Form(""), 
    relative_path: str = Form(""),
    file: UploadFile = File(...), 
    _: None = Depends(check_login)
):
    try:
        # 安全检查
        validate_path_security(path)
        validate_file_extension(file.filename)
        
        # 读取文件内容并检查大小
        content = await file.read()
        file_size = len(content)
        
        if file_size > MAX_FILE_SIZE:
            return {
                "status": "error", 
                "message": f"文件过大，最大允许 {MAX_FILE_SIZE // 1024 // 1024}MB"
            }
        
        if file_size == 0:
            return {"status": "error", "message": "文件为空"}
        
        # 处理相对路径，创建必要的子目录
        if relative_path and '/' in relative_path:
            # 验证相对路径安全性
            validate_path_security(relative_path)
            
            # 提取目录部分
            dir_parts = relative_path.rsplit('/', 1)[0]
            target_dir = os.path.join(ROOT, path, dir_parts)
            
            # 创建目录（如果不存在）
            if not os.path.exists(target_dir):
                os.makedirs(target_dir)
                
                # 将创建的所有父目录添加到索引
                current = path
                for part in dir_parts.split('/'):
                    if part:
                        current = os.path.join(current, part) if current else part
                        # 检查是否已在索引中
                        conn = sqlite3.connect(DB)
                        c = conn.cursor()
                        c.execute("SELECT 1 FROM dirs WHERE path=?", (current,))
                        if not c.fetchone():
                            add_dir_to_index(current, deletable=1)
                        conn.close()
            
            # 保存文件
            filename = validate_filename(os.path.basename(relative_path))
            file_path = os.path.join(target_dir, filename)
        else:
            # 直接保存到当前目录
            abs_path = os.path.join(ROOT, path)
            if not os.path.isdir(abs_path):
                raise HTTPException(404, "目录不存在")
            filename = validate_filename(file.filename)
            file_path = os.path.join(abs_path, filename)
        
        # 写入文件（使用流式写入，节省内存）
        with open(file_path, "wb") as f:
            f.write(content)
        
        # 添加到索引
        rel_path = os.path.join(path, relative_path) if path else relative_path
        add_file_to_index(rel_path, deletable=1)
        
        return {
            "status": "success", 
            "filename": relative_path or file.filename,
            "size": file_size
        }
    
    except HTTPException as e:
        return {"status": "error", "message": e.detail}
    except Exception as e:
        return {"status": "error", "message": f"上传失败: {str(e)}"}

# ------------------------------
# 新建目录
# ------------------------------
@app.post("/mkdir")
def make_directory(path: str = Form(""), dirname: str = Form(...), _: None = Depends(check_login)):
    # 验证目录名，禁止非法字符
    invalid_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
    for char in invalid_chars:
        if char in dirname:
            raise HTTPException(400, f"目录名不能包含非法字符: {' '.join(invalid_chars)}")
    
    abs_path = os.path.join(ROOT, path, dirname)
    if os.path.exists(abs_path):
        raise HTTPException(400, "目录已存在")
    os.makedirs(abs_path)
    
    # 添加到索引
    rel_path = os.path.join(path, dirname) if path else dirname
    add_dir_to_index(rel_path)
    
    return RedirectResponse(f"/browse?path={path}", status_code=302)

# ------------------------------
# 删除文件
# ------------------------------
@app.post("/delete_file")
def delete_file(path: str = Form(...), _: None = Depends(check_login)):
    abs_path = os.path.join(ROOT, path)
    if not os.path.isfile(abs_path):
        raise HTTPException(404, "文件不存在")
    
    # 检查是否可删除
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT deletable FROM files WHERE path=?", (path,))
    result = c.fetchone()
    conn.close()
    
    if result and result[0] == 0:
        raise HTTPException(403, "此文件为初始化文件，不允许删除")
    
    # 先从索引中删除
    remove_file_from_index(path)
    # 再删除实际文件
    os.remove(abs_path)
    
    parent_path = os.path.dirname(path)
    return RedirectResponse(f"/browse?path={parent_path}", status_code=302)

# ------------------------------
# 删除目录
# ------------------------------
@app.post("/delete_dir")
def delete_directory(path: str = Form(...), _: None = Depends(check_login)):
    abs_path = os.path.join(ROOT, path)
    if not os.path.isdir(abs_path):
        raise HTTPException(404, "目录不存在")
    
    # 检查是否可删除
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT deletable FROM dirs WHERE path=?", (path,))
    result = c.fetchone()
    conn.close()
    
    if result and result[0] == 0:
        raise HTTPException(403, "此目录为初始化目录，不允许删除")
    
    # 先从索引中删除（包括所有子文件和子目录）
    remove_dir_from_index(path)
    # 再删除实际目录
    shutil.rmtree(abs_path)
    
    parent_path = os.path.dirname(path)
    return RedirectResponse(f"/browse?path={parent_path}", status_code=302)

# ------------------------------
# Windows 友好启动
# ------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main_win:app", host="0.0.0.0", port=8000, reload=True)
