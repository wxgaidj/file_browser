# 快速优化指南

## 当前系统评估

### ✅ 已实现的优化

1. **文件大小限制** - 默认 100MB，可配置
2. **文件数量限制** - 单次最多 100 个文件
3. **路径安全检查** - 防止路径遍历攻击
4. **文件名清理** - 移除危险字符
5. **空文件检查** - 拒绝上传空文件
6. **前端文件大小预检** - 上传前检查文件大小
7. **详细错误提示** - 显示失败文件和原因
8. **文件保护机制** - 初始化文件不可删除

### 📊 性能评估

#### 当前配置适用场景

| 指标 | 当前能力 | 建议场景 |
|------|---------|---------|
| 并发用户 | 5-10人 | 小团队内部使用 |
| 单文件大小 | 100MB | 文档、图片、小视频 |
| 总文件数 | < 10万 | 中小型文档库 |
| 数据库 | SQLite | 读多写少场景 |
| 响应时间 | < 200ms | 局域网访问 |

#### 性能瓶颈

1. **SQLite 并发写入** - 多人同时上传会排队
2. **内存占用** - 大文件上传占用内存
3. **单进程处理** - 无法利用多核 CPU
4. **无缓存机制** - 每次都查询数据库

## 立即可做的优化

### 1. 调整文件大小限制（1分钟）

编辑 `main_win.py`：

```python
# 根据实际需求调整
MAX_FILE_SIZE = 500 * 1024 * 1024  # 改为 500MB
MAX_UPLOAD_FILES = 200  # 改为 200 个文件
```

### 2. 限制文件类型（2分钟）

编辑 `main_win.py`：

```python
# 只允许常见文档和图片
ALLOWED_EXTENSIONS = {
    '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx',
    '.jpg', '.jpeg', '.png', '.gif', '.bmp',
    '.zip', '.rar', '.7z',
    '.txt', '.md', '.csv'
}
```

### 3. 使用 Gunicorn 多进程部署（5分钟）

```bash
# 安装 Gunicorn
pip install gunicorn

# 启动 4 个工作进程
gunicorn main_win:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8000 \
    --timeout 300
```

### 4. 配置 Nginx 反向代理（10分钟）

创建 `/etc/nginx/sites-available/filebrowser`：

```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    # 限制上传大小
    client_max_body_size 500M;
    client_body_timeout 300s;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        
        # 超时设置
        proxy_connect_timeout 300s;
        proxy_send_timeout 300s;
        proxy_read_timeout 300s;
    }
}
```

启用配置：

```bash
sudo ln -s /etc/nginx/sites-available/filebrowser /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 5. 设置系统服务（10分钟）

创建 `/etc/systemd/system/filebrowser.service`：

```ini
[Unit]
Description=File Browser Service
After=network.target

[Service]
Type=simple
User=your-username
WorkingDirectory=/path/to/project
ExecStart=/usr/bin/gunicorn main_win:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 127.0.0.1:8000 \
    --timeout 300
Restart=always
RestartSec=10

# 资源限制
MemoryLimit=2G
CPUQuota=200%

[Install]
WantedBy=multi-user.target
```

启动服务：

```bash
sudo systemctl daemon-reload
sudo systemctl start filebrowser
sudo systemctl enable filebrowser
sudo systemctl status filebrowser
```

## 根据使用人数的优化方案

### 场景 1：小团队（< 5人）

**当前配置已足够**，建议：

```python
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
MAX_UPLOAD_FILES = 100
```

**可选优化：**
- 使用 Nginx 反向代理
- 设置定期备份

**预期性能：**
- 响应时间：< 100ms
- 并发上传：2-3人
- 稳定性：高

### 场景 2：中型团队（5-20人）

**需要优化**，建议：

```python
MAX_FILE_SIZE = 500 * 1024 * 1024  # 500MB
MAX_UPLOAD_FILES = 200
```

**必要优化：**
1. 使用 Gunicorn 多进程（4-8 workers）
2. 配置 Nginx 反向代理
3. 增加服务器内存（建议 4GB+）
4. 设置系统服务自动重启

**可选优化：**
- 使用 Redis 缓存搜索结果
- 定期清理临时文件
- 监控磁盘空间

**预期性能：**
- 响应时间：< 200ms
- 并发上传：5-8人
- 稳定性：中高

### 场景 3：大型团队（> 20人）

**需要重构**，建议：

**架构升级：**
1. 迁移到 PostgreSQL 数据库
2. 使用对象存储（MinIO/S3）
3. 实现用户认证系统
4. 添加文件上传队列（Celery）
5. 使用 Redis 缓存
6. 负载均衡（多台服务器）

**不建议继续使用当前架构**

## 监控和维护

### 1. 磁盘空间监控

```bash
# 创建监控脚本 check_disk.sh
#!/bin/bash
THRESHOLD=80
USAGE=$(df -h /path/to/ROOT | tail -1 | awk '{print $5}' | sed 's/%//')

if [ $USAGE -gt $THRESHOLD ]; then
    echo "警告：磁盘使用率 ${USAGE}% 超过阈值 ${THRESHOLD}%"
    # 发送邮件或通知
fi
```

### 2. 数据库备份

```bash
# 创建备份脚本 backup.sh
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backup"

# 备份数据库
cp file_index.db "$BACKUP_DIR/file_index_$DATE.db"

# 保留最近7天
find $BACKUP_DIR -name "file_index_*.db" -mtime +7 -delete

echo "备份完成: file_index_$DATE.db"
```

添加到 crontab：

```bash
# 每天凌晨2点备份
0 2 * * * /path/to/backup.sh
```

### 3. 日志轮转

```bash
# 创建 /etc/logrotate.d/filebrowser
/path/to/project/app.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
    create 0644 your-username your-username
}
```

### 4. 性能监控

```bash
# 查看进程资源占用
ps aux | grep gunicorn

# 查看端口连接数
netstat -an | grep :8000 | wc -l

# 查看数据库大小
du -sh file_index.db

# 查看文件总数
find /path/to/ROOT -type f | wc -l
```

## 故障排查

### 问题 1：上传失败

**可能原因：**
- 文件过大
- 磁盘空间不足
- 权限问题
- 超时

**解决方法：**
```bash
# 检查磁盘空间
df -h

# 检查权限
ls -la /path/to/ROOT

# 查看日志
tail -f app.log

# 增加超时时间
# 在 Nginx 配置中增加 proxy_read_timeout
```

### 问题 2：响应缓慢

**可能原因：**
- 并发用户过多
- 数据库查询慢
- 文件数量过多

**解决方法：**
```bash
# 增加 worker 数量
gunicorn --workers 8 ...

# 重建索引
python file_scanner.py

# 检查数据库大小
sqlite3 file_index.db "VACUUM;"
```

### 问题 3：数据库锁定

**可能原因：**
- 多人同时写入
- 长时间查询

**解决方法：**
```bash
# 检查锁定进程
lsof file_index.db

# 重启服务
sudo systemctl restart filebrowser

# 考虑迁移到 PostgreSQL
```

## 总结

### 当前系统评分

| 项目 | 评分 | 说明 |
|------|------|------|
| 功能完整性 | ⭐⭐⭐⭐⭐ | 功能齐全 |
| 安全性 | ⭐⭐⭐⭐ | 已有基本防护 |
| 性能 | ⭐⭐⭐ | 适合小团队 |
| 可扩展性 | ⭐⭐ | 需要重构才能扩展 |
| 易用性 | ⭐⭐⭐⭐⭐ | 界面友好 |

### 建议

1. **< 5人使用** - 当前配置完全够用，做好备份即可
2. **5-20人使用** - 按照"中型团队"方案优化
3. **> 20人使用** - 建议重构或使用商业方案

### 下一步

1. ✅ 根据实际使用人数调整配置
2. ✅ 设置定期备份
3. ✅ 配置监控和告警
4. ✅ 准备扩容方案
5. ✅ 定期检查和维护
