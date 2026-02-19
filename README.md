# AI 视频配音秀

基于 Qwen3-TTS 的 AI 视频配音应用。

## 后端 (FastAPI)

```bash
cd backend

# 1. 安装 Python 依赖
pip3 install -r requirements.txt

# 2. 安装 FFmpeg（视频处理需要）
brew install ffmpeg

# 3. 配置环境变量
cp .env.example .env
# 编辑 .env 填入 API Key

# 4. 启动服务 (http://localhost:8000)
python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 前端 (Next.js)

```bash
cd frontend

# 安装依赖
bun install

# 启动开发服务器 (默认 http://localhost:3000)
bun dev
```
