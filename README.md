# 文件浏览器系统

一个基于 FastAPI 的 Web 文件浏览器，支持文件上传、下载、删除、搜索等功能。

## 功能特性

- 🔐 用户登录认证
- 📁 目录浏览（支持分页、面包屑导航）
- 📤 文件上传（自动标记为可删除）
- 📥 文件下载
- 📦 目录打包下载（ZIP 压缩）
- 👁️ 文件预览（文本、图片、PDF）
- 🔍 高级搜索（支持文件名、扩展名、大小、日期过滤，显示完整路径）
- ➕ 新建目录（文件名验证，防止非法字符）
- 🗑️ 删除文件/目录（权限控制，初始化文件不可删除）
- 🔒 文件保护机制（初始化文件/目录标记为不可删除）
- 📊 SQLite 全文索引（自动同步增删改操作）

## 系统要求

- Python 3.8+
- SQLite 3

## Linux 安装步骤

### 1. 安装系统依赖

#### Ubuntu/Debian
```bash
sudo apt update
sudo apt install python3 python3-pip sqlite3
```

#### CentOS/RHEL
```bash
sudo yum install python3 python3-pip sqlite
```

#### Arch Linux
```bash
sudo pacman -S python python-pip sqlite
```

### 2. 克隆或下载项目

```bash
cd /path/to/your/project
```

### 3. 安装 Python 依赖

```bash
pip3 install -r requirements.txt
```

或使用虚拟环境（推荐）：

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 4. 配置项目

编辑 `main_win.py`，修改以下配置：

```python
ROOT = r"E:\temp\wxg\M20"  # 修改为你的目标目录路径
USERNAME = "admin"          # 修改登录用户名
PASSWORD = "admin123"       # 修改登录密码
```

Linux 路径示例：
```python
ROOT = "/home/user/documents"
```

### 5. 初始化索引

运行文件扫描器，建立 SQLite 索引：

```bash
python3 file_scanner.py
```

输出：
```
索引完成，所有文件和目录已标记为不可删除
```

这将在当前目录生成 `file_index.db` 数据库文件。

**重要说明：** 初始化时扫描的所有文件和目录会被标记为"不可删除"，只有通过 Web 界面上传的文件和创建的目录才可以删除。这是一个安全保护机制。

### 6. 启动服务

```bash
python3 main_win.py
```

服务将在 `http://0.0.0.0:8000` 启动。

访问地址：
- 本地访问：`http://localhost:8000`
- 局域网访问：`http://your-ip:8000`

### 7. 登录使用

默认账号：
- 用户名：`admin`
- 密码：`admin123`

## Windows 安装步骤

### 1. 安装 Python

从 [python.org](https://www.python.org/downloads/) 下载并安装 Python 3.8+

### 2. 安装依赖

```cmd
pip install -r requirements.txt
```

### 3. 配置路径

编辑 `main_win.py`，确保使用原始字符串：

```python
ROOT = r"E:\temp\wxg\M20"  # Windows 路径需要使用 r"" 或 "\\"
```

### 4. 初始化索引

```cmd
python file_scanner.py
```

### 5. 启动服务

```cmd
python main_win.py
```

## 项目结构

```
.
├── main_win.py           # 主程序（Windows 优化版）
├── main.py               # 主程序（通用版）
├── file_scanner.py       # 文件索引扫描器
├── file_index.db         # SQLite 数据库（自动生成）
├── requirements.txt      # Python 依赖
├── templates/            # Jinja2 模板
│   ├── index.html       # 登录页面
│   ├── browse.html      # 浏览页面
│   └── search.html      # 搜索页面
├── static/              # 静态资源目录
└── README.md            # 项目说明
```

## 配置说明

在 `main_win.py` 中可配置：

```python
DB = "file_index.db"      # 数据库文件路径
ROOT = r"E:\temp\wxg\M20" # 文件根目录
PAGE_SIZE = 20            # 每页显示数量
USERNAME = "admin"        # 登录用户名
PASSWORD = "admin123"     # 登录密码
```

## 使用说明

### 浏览文件
- 登录后自动进入浏览页面
- 点击目录名进入子目录
- 点击面包屑导航快速跳转到任意层级

### 上传文件
- 在浏览页面点击"上传文件"
- 选择文件后点击"上传"
- 文件会自动添加到索引，并标记为可删除

### 新建目录
- 在浏览页面输入目录名
- 点击"创建"按钮
- 目录会自动添加到索引，并标记为可删除
- 目录名不能包含非法字符：`/ \ : * ? " < > |`

### 打包下载
- 每个目录旁有"📦 打包下载"按钮
- 点击后会将该目录及所有子文件打包成 ZIP 下载
- 在目录浏览页面顶部可以"打包下载当前目录"
- ZIP 文件在内存中生成，不占用服务器磁盘空间

### 删除操作
- 只有通过 Web 界面上传的文件和创建的目录才显示"删除"按钮
- 初始化时扫描的文件和目录显示"🔒 初始文件/目录"标记，无法删除
- 点击"删除"按钮后需要确认
- 删除操作会同时从文件系统和索引中移除
- 删除目录会删除其所有内容

### 搜索文件
- 点击"搜索"进入搜索页面
- 支持关键词、扩展名、大小、日期等条件
- 搜索结果显示完整路径
- 可以直接"打开所在目录"快速定位文件
- 搜索结果支持分页（智能分页显示）

### 重建索引

如果文件系统有外部修改，需要重建索引：

```bash
python3 file_scanner.py
```

**注意：** 重建索引会将所有文件和目录重新标记为"不可删除"。如果你想保留之前上传文件的可删除状态，请不要重建索引。

## 高级功能

### 文件保护机制

系统使用 `deletable` 字段来标识文件和目录是否可删除：
- `deletable=0`：初始化时扫描的文件/目录，不可删除
- `deletable=1`：通过 Web 界面上传/创建的文件/目录，可删除

这个机制可以保护重要的初始文件不被误删。

### 特殊字符处理

- 文件名和目录名中的特殊字符（如 `/`、`[`、`]`、空格等）会自动进行 URL 编码
- 创建目录时会验证文件名，禁止使用非法字符
- 支持中文文件名和目录名

### 性能优化

- 浏览页面支持分页，每页默认显示 20 个项目
- 搜索结果支持分页，避免一次加载过多数据
- ZIP 打包使用内存缓冲，不占用磁盘空间
- 索引操作自动同步，无需手动刷新

## 后台运行（Linux）

### 使用 nohup
```bash
nohup python3 main_win.py > app.log 2>&1 &
```

### 使用 systemd

创建服务文件 `/etc/systemd/system/filebrowser.service`：

```ini
[Unit]
Description=File Browser Service
After=network.target

[Service]
Type=simple
User=your-username
WorkingDirectory=/path/to/project
ExecStart=/usr/bin/python3 /path/to/project/main_win.py
Restart=always

[Install]
WantedBy=multi-user.target
```

启动服务：
```bash
sudo systemctl daemon-reload
sudo systemctl start filebrowser
sudo systemctl enable filebrowser
```

## 安全建议

1. 修改默认用户名和密码
2. 使用 HTTPS（配置反向代理如 Nginx）
3. 限制访问 IP（防火墙规则）
4. 定期备份数据库
5. 不要将 ROOT 设置为系统关键目录

## 故障排查

### 端口被占用
修改 `main_win.py` 中的端口：
```python
uvicorn.run("main_win:app", host="0.0.0.0", port=8080, reload=True)
```

### 路径错误
Windows 路径必须使用原始字符串：
```python
ROOT = r"C:\Users\Documents"  # 正确
ROOT = "C:\Users\Documents"   # 错误（\U 会被转义）
```

### 索引不更新
手动重建索引：
```bash
python3 file_scanner.py
```

### 权限问题
确保 Python 进程有读写 ROOT 目录的权限：
```bash
chmod -R 755 /path/to/root
```

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
