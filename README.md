# 狼人殺 Multi-Agent LLM Demo

LLM 多代理人狼人殺:真人扮一席 + 5 個 AI 一起玩繁體中文狼人殺,網頁即時呈現發言/投票/死亡,並可秀出每個 AI 的「內心想法」。

詳細決策與計畫見 `docs/`(`00-decisions.md`、`01-models-research.md`、`02-server-setup.md`、`03-implementation-plan.md`)。

## 架構

- **後端** `backend/`:Python(uv)+ FastAPI + WebSocket,手寫遊戲狀態機。LLM 走 OpenAI 相容介面。
- **前端** `frontend/`:React + Vite,純渲染後端事件。
- **模型**:可切換來源(env)。主力 `gemma4:31b`(實驗室 5090,Ollama)。

## 快速開始

### 1. 連 LLM(主力:實驗室伺服器)

```bash
# 開 SSH tunnel,把伺服器 Ollama 映到本機 11434
ssh -L 11434:localhost:11434 wireless-rsync
# 驗證
curl http://localhost:11434/v1/models
```

本機備援:本機跑 `ollama serve` + `ollama pull qwen3:8b`,改 `backend/.env` 的 `MODEL=qwen3:8b`。

### 2. 後端

```bash
cd backend
cp .env.example .env      # 首次;依需要改 MODEL / OPENAI_BASE_URL
# 純文字全 AI 跑一局(M1):
uv run python -m werewolf.runner_cli
# 起 WebSocket 伺服器(M2+):
uv run uvicorn werewolf.server:app --reload --port 8000
```

### 3. 前端

```bash
cd frontend
npm install
npm run dev               # http://localhost:5173
```

## 切換 LLM 來源

只改 `backend/.env`:
| 來源 | OPENAI_BASE_URL | MODEL |
|---|---|---|
| 實驗室 5090(tunnel) | `http://localhost:11434/v1` | `gemma4:31b` |
| 本機 Ollama | `http://localhost:11434/v1` | `qwen3:8b` |
| DeepSeek(雲端) | `https://api.deepseek.com` | `deepseek-chat`(+ API key) |
