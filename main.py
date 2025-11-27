from fastapi import FastAPI, Request, Depends, HTTPException, Form
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader
import os, sqlite3, mimetypes, math
from datetime import datetime

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Environment(loader=FileSystemLoader("templates"))
templates.filters['datetimeformat'] = lambda ts: datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")

DB = "file_index.db"
ROOT = "E:\temp\wxg\M20"
PAGE_SIZE = 20
USERNAME = "admin"
PASSWORD = "admin123"

# 登录依赖
def check_login(request: Request):
    if not request.cookies.get("logged"):
        raise HTTPException(status_code=401)
    return request  # 返回 request 以便函数使用

# 高亮关键字
def highlight(text, keyword):
    if not keyword:
        return text
    return text.replace(keyword, f"<b style='color:red'>{keyword}</b>")

# 首页
@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    tpl = templates.get_template("index.html")
    return tpl.render()

# 登录
@app.post("/login")
def login(username: str = Form(...), password: str = Form(...)):
    if username == USERNAME and password == PASSWORD:
        resp = RedirectResponse("/", status_code=302)
        resp.set_cookie("logged", "1")
        return resp
    raise HTTPException(401, "Bad credentials")

# 浏览目录
@app.get("/browse", response_class=HTMLResponse)
def browse(path: str = "", request: Request = Depends(check_login)):
    abs_path = os.path.join(ROOT, path)
    if not os.path.isdir(abs_path):
        raise HTTPException(404, "Not found")
    items = os.listdir(abs_path)
    dirs = [i for i in items if os.path.isdir(os.path.join(abs_path, i))]
    files = [i for i in items if os.path.isfile(os.path.join(abs_path, i))]
    tpl = templates.get_template("browse.html")
    return tpl.render(path=path, dirs=dirs, files=files)

# 查看文件
@app.get("/view")
def view(path: str, request: Request = Depends(check_login)):
    abs_path = os.path.join(ROOT, path)
    if not os.path.isfile(abs_path):
        raise HTTPException(404)
    mime, _ = mimetypes.guess_type(abs_path)
    if mime and mime.startswith("text"):
        with open(abs_path, "r", encoding="utf8", errors="ignore") as f:
            return HTMLResponse(f"<pre>{f.read()}</pre>")
    if mime and mime.startswith("image"):
        return FileResponse(abs_path)
    if mime == "application/pdf":
        return HTMLResponse(f'<embed src="/download?path={path}" type="application/pdf" width="100%" height="100%">')
    return FileResponse(abs_path)

# 下载文件
@app.get("/download")
def download(path: str, request: Request = Depends(check_login)):
    abs_path = os.path.join(ROOT, path)
    if not os.path.isfile(abs_path):
        raise HTTPException(404)
    return FileResponse(abs_path)

# 搜索文件/目录
@app.get("/search", response_class=HTMLResponse)
def search(q: str = "", ext: str = "", min_size: int = 0, max_size: int = 0,
           date_from: str = "", date_to: str = "", page: int = 1,
           request: Request = Depends(check_login)):

    conn = sqlite3.connect(DB)
    c = conn.cursor()

    # 搜索目录表
    dir_sql = "SELECT path,name FROM dirs WHERE 1=1"
    dir_params = []
    if q:
        dir_sql += " AND name LIKE ?"
        dir_params.append(f"%{q}%")
    c.execute(dir_sql, dir_params)
    dir_results = c.fetchall()

    # 搜索文件表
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

    # 文件分页
    total = len(file_results)
    pages = max(1, math.ceil(total / PAGE_SIZE))
    start = (page - 1) * PAGE_SIZE
    items = file_results[start:start + PAGE_SIZE]

    tpl = templates.get_template("search.html")
    return tpl.render(
        q=q, ext=ext, min_size=min_size, max_size=max_size,
        date_from=date_from, date_to=date_to,
        dir_results=dir_results, items=items, page=page, pages=pages,
        highlight=lambda t: highlight(t, q)
    )
