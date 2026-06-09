# 智学 · 智能出题 SaaS

面向中小学教师的 AI 教学助手：以知识图谱驱动的智能组卷为核心，覆盖「教·练·测·评·辅」全链路。

- **后端**：FastAPI + SQLAlchemy + PostgreSQL，JWT 鉴权
- **知识库**：MinIO 对象存储（教材/教辅/试卷资料）
- **前端**：React + Vite + TypeScript + Tailwind（Linear / Vercel 极简风）
- **AI 讲解**：可接 OpenAI / Anthropic；未配置 Key 时使用内置兜底讲解，应用照常可用
- **编排**：Docker Compose 一键拉起

## 一键启动

```bash
docker compose up --build
```

首次启动会自动：建表 → 初始化 MinIO 桶 → 注入种子数据（教师账号、班级学生、初中数学知识点与题库）。

| 服务 | 地址 |
|------|------|
| 前端（教师工作台） | http://localhost:8090 |
| 后端 API 文档 | http://localhost:8002/docs |
| MinIO 控制台 | http://localhost:9101 （minioadmin / minioadmin） |
| MinIO S3 API | http://localhost:9100 |

> 端口可在 `docker-compose.yml` 调整（本机 8000/8080/9000/9001 已被占用，故默认改用 8002/8090/9100/9101）。

## 演示账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 教师 | `teacher` | `teacher123` |
| 管理员 | `admin` | `admin123` |

## 核心功能

1. **教学管理** — 班级 / 学生 / 分层分组
2. **题库与知识图谱** — 结构化题目、按知识点/难度/题型筛选、录入
3. **智能组卷** — 按知识点 + 难度区间 + 题型配比秒级出卷，难度梯度排版
4. **AI 讲解** — 分步精解 / 通俗解释 / 苏格拉底式引导，三种讲法切换
5. **作业管理** — 试卷一键布置到班级，跟踪状态
6. **知识库** — 拖拽上传资料到 MinIO 对象存储

## 启用真实 AI 讲解（可选）

复制 `.env.example` 为 `.env` 并填入：

```bash
LLM_PROVIDER=openai          # 或 anthropic
LLM_API_KEY=sk-xxxx
LLM_MODEL=gpt-4o-mini
```

然后 `docker compose up -d backend` 重启后端即可。

## 本地开发（不用 Docker）

```bash
# 后端
cd backend && pip install -r requirements.txt
uvicorn app.main:app --reload     # 需自行提供 Postgres / MinIO，或改用本地配置

# 前端
cd frontend && npm install && npm run dev   # http://localhost:5173，自动代理 /api 到 :8000
```

## 配套文档

- `PRD.html` — 产品需求文档
- `TRD.html` — 技术方案文档
