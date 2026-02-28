# 🔥 AI Heat Daily

AI 驱动的 Twitter 热点聚合平台 - 智能追踪、精准过滤、实时热点

![](https://img.shields.io/badge/Python-3.11+-blue.svg)
![](https://img.shields.io/badge/FastAPI-0.109+-green.svg)
![](https://img.shields.io/badge/Claude-AI-purple.svg)
![](https://img.shields.io/badge/Playwright-Browser-red.svg)

## ✨ 核心特性

- **🤖 AI 智能分析**：使用 Claude AI 自动判断推文重要性，过滤噪音
- **🌐 浏览器自动化**：通过 Playwright 连接预登录浏览器，避免 API 限制
- **⏰ 定时任务**：每天自动抓取和分析，无需手动操作
- **🎯 关键词配置**：灵活配置关注的关键词和分类
- **📊 数据可视化**：Cyberpunk 风格的现代化前端界面
- **💾 本地存储**：SQLite 数据库，数据完全掌控

## 🏗️ 系统架构

```
┌─────────────────┐
│  前端 Web UI    │  Cyberpunk 风格，实时数据展示
│  (HTML+JS)      │
└────────┬────────┘
         │ REST API
┌────────▼────────────────────────┐
│      FastAPI 后端服务           │
├─────────────────────────────────┤
│ • 关键词管理                    │
│ • 抓取结果查询                  │
│ • 定时任务调度                  │
└────┬──────────┬─────────────────┘
     │          │
     ▼          ▼
┌─────────┐  ┌──────────┐
│Playwright│  │Claude AI │  智能分析推文
│浏览器抓取│  │ 评分筛选 │  提取摘要和标签
└─────────┘  └──────────┘
     │          │
     └────┬─────┘
          ▼
     ┌─────────┐
     │ SQLite  │  本地数据存储
     └─────────┘
```

## 🚀 快速开始

### 前置要求

- Python 3.11+
- Chrome/Chromium 浏览器
- Anthropic API Key

### 1. 安装依赖

```bash
cd backend
pip install -r requirements.txt

# 安装 Playwright 浏览器驱动
playwright install chromium
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```ini
# Anthropic Claude API
ANTHROPIC_API_KEY=your_api_key_here

# 数据库
DATABASE_URL=sqlite:///./ai_heat_daily.db

# 浏览器设置（二选一）
# 方案1：连接到预登录的浏览器（推荐）
BROWSER_CDP_URL=http://localhost:9222

# 方案2：使用持久化上下文
BROWSER_USER_DATA_DIR=./browser_profile

# 定时任务设置
SCRAPE_CRON_HOUR=2        # 每天凌晨 2 点执行
SCRAPE_CRON_MINUTE=0

# 抓取设置
MAX_TWEETS_PER_KEYWORD=50  # 每个关键词最多抓取推文数
AI_IMPORTANCE_THRESHOLD=6   # AI 评分阈值（≥6 才保存）
```

### 3. 启动浏览器（重要！）

**方案 1：使用 CDP 连接（推荐）**

```bash
# 启动 Chrome 并开启远程调试端口
chrome --remote-debugging-port=9222 --user-data-dir="/path/to/profile"

# 或者 Chromium
chromium --remote-debugging-port=9222 --user-data-dir="/path/to/profile"
```

然后**手动访问 Twitter 并登录**，保持浏览器开启。

**方案 2：使用持久化上下文**

首次运行时程序会自动打开浏览器，手动登录 Twitter 后，登录状态会被保存。

### 4. 启动后端服务

```bash
cd backend
python -m app.main
```

服务将在 `http://localhost:8000` 启动。

### 5. 访问前端界面

打开浏览器访问：`http://localhost:8000`

## 📖 使用指南

### 添加关键词

1. 点击 "Add Keyword" 按钮
2. 输入关键词（如 "Claude AI", "GPT-5"）
3. 设置分类（如 "AI", "Tech", "Crypto"）
4. 保存

### 手动触发抓取

点击 "Trigger Scan" 按钮，立即对所有启用的关键词执行抓取任务。

### 查看热点推文

- 推文按 AI 重要性评分排序
- 可按关键词和评分筛选
- 点击 "VIEW TWEET" 跳转到原始推文

### 自动定时任务

系统会在每天凌晨 2 点（可配置）自动执行抓取任务。

## 🎨 前端界面

- **Cyberpunk 风格**：深色主题 + 霓虹色调 + 数据终端美学
- **响应式设计**：支持桌面和移动设备
- **实时数据**：自动刷新统计数据
- **交互动画**：扫描线、网格背景、发光效果

## 🔧 API 文档

启动服务后访问：`http://localhost:8000/docs`

### 主要接口

#### 关键词管理

- `POST /api/keywords` - 创建关键词
- `GET /api/keywords` - 获取关键词列表
- `PUT /api/keywords/{id}` - 更新关键词
- `DELETE /api/keywords/{id}` - 删除关键词

#### 推文查询

- `GET /api/tweets` - 获取推文列表（支持筛选和分页）
- `GET /api/tweets/trending` - 获取热门推文
- `GET /api/tweets/by-keyword/{keyword}` - 按关键词查询
- `GET /api/tweets/{id}` - 获取推文详情

#### 任务管理

- `POST /api/tasks/trigger` - 手动触发抓取任务
- `GET /api/tasks/status` - 查看任务状态
- `GET /api/tasks/history` - 查看历史任务

## 💡 AI 分析机制

每条推文都会经过 Claude AI 的智能分析：

1. **相关性判断**：是否与关键词高度相关
2. **价值评估**：是否包含有价值的信息（新闻、趋势、见解）
3. **垃圾过滤**：排除广告、营销、无关内容
4. **重要性评分**：1-10 分（≥6 分才保存）
5. **内容提取**：生成摘要、提取标签

### 评分标准

- **9-10 分**：重大新闻/突破性信息，必须关注
- **7-8 分**：有价值的见解/趋势，值得关注
- **5-6 分**：一般信息，可能有参考价值
- **3-4 分**：相关但价值有限
- **1-2 分**：低价值或无关内容

## 📊 数据库结构

### 主要表

- **keywords** - 关键词配置
- **scrape_tasks** - 抓取任务记录
- **tweets** - 推文数据
- **ai_analysis** - AI 分析结果

### 数据关系

```
keywords (1) ←→ (N) scrape_tasks
keywords (1) ←→ (N) tweets
tweets (1) ←→ (1) ai_analysis
```

## ⚙️ 配置说明

### 浏览器连接

**为什么需要预登录浏览器？**

- Twitter 的搜索页面需要登录才能查看完整内容
- 使用预登录浏览器可以避免复杂的登录逻辑和验证码
- 降低被检测为机器人的风险

**如何启动带调试端口的 Chrome？**

Linux/Mac:
```bash
google-chrome --remote-debugging-port=9222 --user-data-dir="/tmp/chrome-profile"
```

Windows:
```bash
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\temp\chrome-profile"
```

### AI 分析成本

- 每条推文分析约消耗 500-1500 tokens
- 每 1M tokens 约 $3-15（根据模型）
- 每天分析 500 条推文，月成本约 $15-75
- 可通过调整 `AI_IMPORTANCE_THRESHOLD` 降低成本

### 定时任务

修改 `.env` 中的 `SCRAPE_CRON_HOUR` 和 `SCRAPE_CRON_MINUTE` 来调整执行时间。

## 🐛 故障排查

### 1. 浏览器连接失败

**错误**：`连接浏览器失败`

**解决**：
- 确认 Chrome 已启动并开启调试端口 9222
- 检查 `.env` 中的 `BROWSER_CDP_URL` 配置
- 尝试访问 `http://localhost:9222` 确认调试端口开启

### 2. Twitter 抓取失败

**错误**：`搜索推文失败`

**解决**：
- 确认浏览器已登录 Twitter
- 检查 Twitter 页面结构是否变化
- 查看浏览器控制台的错误信息

### 3. AI 分析失败

**错误**：`推文分析失败`

**解决**：
- 检查 `ANTHROPIC_API_KEY` 是否正确
- 确认 API 额度是否充足
- 查看后端日志的详细错误信息

### 4. 前端无法加载数据

**错误**：前端显示空白或加载失败

**解决**：
- 确认后端服务已启动
- 打开浏览器开发者工具查看网络请求
- 检查 API 接口是否正常响应

## 🚢 部署指南

### Docker 部署（推荐）

```bash
# 构建镜像
docker build -t ai-heat-daily .

# 运行容器
docker run -d \
  -p 8000:8000 \
  -v $(pwd)/data:/app/data \
  -e ANTHROPIC_API_KEY=your_key \
  ai-heat-daily
```

### 云服务器部署

1. 使用 systemd 管理服务
2. 配置 Nginx 反向代理
3. 设置 HTTPS 证书
4. 定期备份数据库

## 📝 开发计划

- [ ] 支持更多数据源（Reddit, Hacker News, 微博）
- [ ] 用户系统和权限管理
- [ ] 邮件/Telegram 通知
- [ ] 数据可视化图表
- [ ] AI 生成日报/周报
- [ ] RESTful API 对外开放

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 现代化的 Web 框架
- [Playwright](https://playwright.dev/) - 强大的浏览器自动化工具
- [Anthropic Claude](https://www.anthropic.com/) - 智能 AI 分析
- [Tailwind CSS](https://tailwindcss.com/) - 实用的 CSS 框架

---

Made with ❤️ by AI Heat Daily Team
