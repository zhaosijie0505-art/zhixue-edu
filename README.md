# 智学全科 · 全科教学辅助系统

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

面向中小学教师的 AI 全科教学辅助系统：以知识图谱驱动的智能组卷为核心，覆盖国内高中及 A-Level / IB / 澳洲四州（VCE·HSC·WACE·QCE）多课程体系，贯通「教·练·测·评·辅」全链路。

![产品首页](docs/landing.png)

![登录页](docs/login.png)

## 技术栈

- **后端**：FastAPI + SQLAlchemy + PostgreSQL，JWT 鉴权
- **知识库**：MinIO 对象存储（教材/教辅/试卷资料）
- **前端**：React + Vite + TypeScript + Tailwind
- **AI**：可接 OpenAI / Anthropic / MiniMax；未配置 Key 时使用内置兜底讲解，应用照常可用
- **编排**：Docker Compose 一键拉起

## 一键启动

```bash
docker compose up --build
```

首次启动会自动：建表 → 初始化 MinIO 桶 → 注入种子数据（演示账号、班级学生、初中数学知识点与题库）。

| 服务 | 地址 |
|------|------|
| 前端（教师工作台） | http://localhost:8090 |
| 后端 API 文档 | http://localhost:8002/docs |
| MinIO 控制台 | http://localhost:9101 （minioadmin / minioadmin） |
| MinIO S3 API | http://localhost:9100 |

> 端口可在 `docker-compose.yml` 调整。

### 演示账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 教师 | `teacher` | `teacher123` |
| 管理员 | `admin` | `admin123` |

## 核心功能

1. **多体系全科** — 国内高考全科（语数英理化生政史地+信息技术）与 A-Level / IB / 澳洲四州课程体系切换
2. **题库与知识图谱** — 结构化题目、按知识点/难度/题型筛选、AI 按官方考纲生成知识点体系与批量出题
3. **智能组卷** — 按知识点 + 难度区间 + 题型配比秒级出卷，难度梯度排版
4. **AI 讲解** — 分步精解 / 通俗解释 / 苏格拉底式引导，按学科自动切换讲解人设
5. **作业与批改** — 试卷一键布置到班级，在线作答、客观题自动批改、错题本归集
6. **知识库** — 拖拽上传资料到 MinIO 对象存储，支持从文档 AI 抽题入库

> 仓库自带的种子数据仅含 30 道初中数学演示题；其余学科题库可在应用内通过「AI 生成知识点 → 批量出题」填充（需配置 LLM Key）。

## 启用真实 AI（可选）

复制 `.env.example` 为 `.env` 并填入：

```bash
LLM_PROVIDER=openai          # 或 anthropic / minimax
LLM_API_KEY=sk-xxxx
LLM_MODEL=gpt-4o-mini
```

然后 `docker compose up -d backend` 重启后端即可。

## 本地开发（不用 Docker）

```bash
# 后端
cd backend && pip install -r requirements.txt
uvicorn app.main:app --reload     # 需自行提供 Postgres / MinIO

# 前端
cd frontend && npm install && npm run dev   # http://localhost:5173，自动代理 /api 到 :8000
```

## 安全说明

- `.env` 已被 `.gitignore` 排除，请勿提交真实 API Key；参考 `.env.example` 配置
- `docker-compose.yml` 中的数据库口令、MinIO 账号、`SECRET_KEY` 均为**本地演示默认值**，生产部署务必替换

## 开源协议

本项目基于 [MIT License](LICENSE) 开源，欢迎 Issue 与 PR。
