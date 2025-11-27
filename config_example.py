# 文件浏览器配置示例
# 复制此文件为 config.py 并根据需要修改

# ==================== 基础配置 ====================

# 数据库文件路径
DB = "file_index.db"

# 文件根目录（Windows 使用 r"" 原始字符串）
ROOT = r"E:\temp\wxg\M20"  # Windows
# ROOT = "/home/user/documents"  # Linux

# 每页显示数量
PAGE_SIZE = 20

# ==================== 登录配置 ====================

# 登录用户名和密码（强烈建议修改！）
USERNAME = "admin"
PASSWORD = "admin123"

# ==================== 文件上传限制 ====================

# 单个文件最大大小（字节）
# 100MB = 100 * 1024 * 1024
# 500MB = 500 * 1024 * 1024
# 1GB = 1024 * 1024 * 1024
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB

# 单次拖拽上传最多文件数
MAX_UPLOAD_FILES = 100

# 允许的文件扩展名（None 表示允许所有类型）
# 示例：只允许文档和图片
# ALLOWED_EXTENSIONS = {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.jpg', '.png', '.gif', '.zip', '.rar'}
ALLOWED_EXTENSIONS = None  # 允许所有类型

# ==================== 服务器配置 ====================

# 服务器监听地址
HOST = "0.0.0.0"  # 0.0.0.0 表示监听所有网卡，127.0.0.1 表示只允许本地访问

# 服务器端口
PORT = 8000

# 是否启用热重载（生产环境建议设为 False）
RELOAD = True

# ==================== 安全配置 ====================

# 是否启用路径安全检查（防止路径遍历攻击）
ENABLE_PATH_SECURITY = True

# 是否启用文件类型检查
ENABLE_FILE_TYPE_CHECK = True

# ==================== 性能配置 ====================

# SQLite 连接超时（秒）
DB_TIMEOUT = 10.0

# 文件上传超时（秒）
UPLOAD_TIMEOUT = 300

# ==================== 多人使用场景配置 ====================

# 小团队（< 5人）
# MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
# MAX_UPLOAD_FILES = 100

# 中型团队（5-20人）
# MAX_FILE_SIZE = 500 * 1024 * 1024  # 500MB
# MAX_UPLOAD_FILES = 200
# 建议使用 Nginx 反向代理和 Gunicorn 多进程部署

# 大型团队（> 20人）
# 建议迁移到 PostgreSQL 数据库
# 使用对象存储（如 MinIO）
# 实现用户认证和权限管理系统

# ==================== 日志配置 ====================

# 是否启用日志
ENABLE_LOGGING = True

# 日志文件路径
LOG_FILE = "app.log"

# 日志级别（DEBUG, INFO, WARNING, ERROR, CRITICAL）
LOG_LEVEL = "INFO"

# 日志文件最大大小（字节）
LOG_MAX_SIZE = 10 * 1024 * 1024  # 10MB

# 保留的日志文件数量
LOG_BACKUP_COUNT = 5

# ==================== 备份配置 ====================

# 是否启用自动备份
ENABLE_AUTO_BACKUP = False

# 备份目录
BACKUP_DIR = "/backup"

# 备份保留天数
BACKUP_RETENTION_DAYS = 7
