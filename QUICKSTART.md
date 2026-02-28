# 🚀 快速启动指南

## 前置要求

- Python 3.9+
- Chrome/Chromium 浏览器
- Anthropic API Key（[获取地址](https://console.anthropic.com/)）
- Twitter 账号

## 一键启动（推荐）

```bash
# 1. 克隆仓库
cd ai_heat_daily

# 2. 安装依赖
cd backend
pip install -r requirements.txt
playwright install chromium

# 3. 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入你的 ANTHROPIC_API_KEY
nano .env  # 或使用其他编辑器

# 4. 启动带调试端口的 Chrome（新终端窗口）
# Linux/Mac:
google-chrome --remote-debugging-port=9222 --user-data-dir="/tmp/chrome-profile"

# Windows:
# "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\temp\chrome-profile"

# 5. 在 Chrome 中手动访问 https://twitter.com 并登录

# 6. 启动后端服务（原终端窗口）
python -m app.main

# 7. 访问前端
# 打开浏览器访问: http://localhost:8000
```

## 详细步骤

### 1. 配置 API Key

编辑 `backend/.env` 文件：

```ini
# 必须配置
ANTHROPIC_API_KEY=sk-ant-xxxxx

# 可选配置
BROWSER_CDP_URL=http://localhost:9222
MAX_TWEETS_PER_KEYWORD=50
AI_IMPORTANCE_THRESHOLD=6
SCRAPE_CRON_HOUR=2
SCRAPE_CRON_MINUTE=0
```

### 2. 启动浏览器的两种方式

#### 方式 1：CDP 连接（推荐）

1. 启动 Chrome 调试端口：
```bash
google-chrome --remote-debugging-port=9222 --user-data-dir="/tmp/chrome-profile"
```

2. 访问 Twitter 并登录，保持浏览器打开

3. 服务会自动连接到这个浏览器实例

#### 方式 2：持久化上下文

修改 `backend/.env`：
```ini
# 注释掉 CDP URL
# BROWSER_CDP_URL=http://localhost:9222

# 使用持久化上下文
BROWSER_USER_DATA_DIR=./browser_profile
```

首次运行时，程序会自动打开浏览器，手动登录 Twitter 后，登录状态会被保存。

### 3. 测试抓取功能

服务启动后：

1. 访问 http://localhost:8000
2. 点击 "Add Keyword" 添加关键词（如 "Claude AI"）
3. 点击 "Trigger Scan" 手动触发抓取
4. 等待几分钟，查看结果

## 验证清单

- [ ] Python 依赖安装成功
- [ ] Playwright 浏览器安装成功
- [ ] .env 文件配置正确
- [ ] Chrome 调试端口启动（9222）
- [ ] Twitter 已登录
- [ ] 后端服务启动成功（端口 8000）
- [ ] 前端页面可访问
- [ ] 添加测试关键词成功
- [ ] 触发抓取任务成功
- [ ] AI 分析结果正确显示

## 常见问题

### 1. 浏览器连接失败

**错误**：`连接浏览器失败`

**解决**：
```bash
# 确认 Chrome 已启动
lsof -i :9222

# 或
netstat -tuln | grep 9222

# 确认可以访问调试端口
curl http://localhost:9222/json/version
```

### 2. API Key 无效

**错误**：`未找到 ANTHROPIC_API_KEY`

**解决**：
- 确认 `.env` 文件存在
- 确认 API Key 格式正确（以 `sk-ant-` 开头）
- 确认 API Key 有效且有余额

### 3. Twitter 抓取失败

**错误**：`搜索推文失败`

**解决**：
- 确认已登录 Twitter
- 检查网络连接
- 尝试手动访问 Twitter 搜索页面
- 查看浏览器控制台错误

### 4. 端口被占用

**错误**：`Address already in use`

**解决**：
```bash
# 查找占用 8000 端口的进程
lsof -i :8000

# 杀死进程
kill -9 <PID>
```

## 生产环境部署

### 使用 systemd 服务

创建 `/etc/systemd/system/ai-heat-daily.service`：

```ini
[Unit]
Description=AI Heat Daily Service
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/ai_heat_daily/backend
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/python -m app.main
Restart=always

[Install]
WantedBy=multi-user.target
```

启动服务：
```bash
sudo systemctl daemon-reload
sudo systemctl enable ai-heat-daily
sudo systemctl start ai-heat-daily
sudo systemctl status ai-heat-daily
```

### 使用 Docker

```bash
# 构建镜像
docker build -t ai-heat-daily .

# 运行容器
docker run -d \
  --name ai-heat-daily \
  -p 8000:8000 \
  -v $(pwd)/data:/app/data \
  -e ANTHROPIC_API_KEY=your_key \
  ai-heat-daily
```

### 使用 Nginx 反向代理

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 性能优化建议

1. **降低 AI 成本**：
   - 调高 `AI_IMPORTANCE_THRESHOLD`（如设为 7 或 8）
   - 减少 `MAX_TWEETS_PER_KEYWORD`
   - 使用更便宜的模型（修改 analyzer.py 中的 model）

2. **提高抓取速度**：
   - 并行处理多个关键词
   - 调整滚动次数和延迟

3. **数据库优化**：
   - 定期清理旧数据
   - 添加索引
   - 使用 PostgreSQL 替代 SQLite

## 获取帮助

- 查看日志：`tail -f /tmp/ai_heat_daily.log`
- API 文档：http://localhost:8000/docs
- GitHub Issues：提交问题和建议

## 下一步

- [ ] 配置定时任务（默认每天凌晨 2 点）
- [ ] 添加更多关键词
- [ ] 配置通知（邮件/Telegram）
- [ ] 备份数据库
- [ ] 监控服务状态

---

祝使用愉快！🎉
