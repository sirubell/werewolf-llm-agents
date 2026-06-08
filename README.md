# 狼人殺 Multi-Agent LLM Demo

讓多個大型語言模型互相欺騙、推理,玩一場繁體中文狼人殺,並把每個 AI 的「內心話」攤開給你看。
真人可扮一席與 AI 同場,也可純 AI 觀戰;網頁即時呈現發言、投票、死亡與內心盤算。

> NYCU 專題(主題:AI Agent)。指導老師:魏澤人教授。組員:黃品程、王景誠、李柏緯。

## 功能特色

- **真人 + AI 同場**:你扮一個座位,其餘由 AI 操控;也可切「純 AI 觀戰」全自動跑。
- **思維透視**:同一個 AI 的「公開發言 vs 內心盤算」並排,直接看見它說謊與真實意圖的落差。
- **多代理人**:每個 agent 各有私有記憶(預言家查驗、狼隊名單)與性格;狼隊夜間私下協商刀口;每天私下反思並寫回記憶。
- **線上 AI 守門**:發言公開前由一個 guard agent 檢查、改寫「語意洩漏」(狼自曝、內心獨白照唸)。
- **穩健輸出**:結構化 XML 標籤 `<thought>` / `<speech>` + 分層 fallback(解析救援 → 重試 → 中性墊檔),不可靠的 LLM 也不卡死。
- **可調局面**:人數與職業(狼人 / 預言家 / 女巫 / 獵人 / 守衛 / 平民)在 Lobby 自由配置。
- **可切模型**:只改 `backend/.env` 即可切換 DeepSeek / Gemini / Groq / 本機或實驗室 Ollama。
- **離線 demo**:無後端也能用 `?mock=1` 播放一場真實範例對局。

## 需求

- [uv](https://docs.astral.sh/uv/)(管理後端 Python 環境)、Python 3.12+
- Node.js 20.19+(或 22.12+)、npm(前端 Vite 8)
- 一個 LLM 來源:雲端 API key(DeepSeek / Gemini / Groq…)**或** 本機 / 實驗室 Ollama

## 開伺服器(最快)

首次先設定 LLM 來源(見下方「設定 LLM 來源」):

```bash
cp backend/.env.example backend/.env   # 編輯填入你的來源與 key
```

開兩個終端:

```bash
# 終端 1:後端
cd backend && uv run uvicorn werewolf.server:app --reload --port 8000

# 終端 2:前端(第一次先 npm install)
cd frontend && npm install && npm run dev
```

- 開瀏覽器 **http://localhost:5173** 即可遊玩(Lobby 選「真人模式」或「純 AI 觀戰」)。
- 沒有後端也能看 demo:**http://localhost:5173/?mock=1**(播放範例對局)。
- 改 `backend/.env` 後即使帶 `--reload` 也要**手動重啟後端**(env 在 import 時才讀)。

純文字、無前端跑完整一局(除錯用):

```bash
cd backend && uv run python -m werewolf.runner_cli
```

## 設定 LLM 來源

LLM 一律走 OpenAI 相容介面,**只改 `backend/.env` 這三行**,不用動程式:

| 來源 | `OPENAI_BASE_URL` | `MODEL` | `OPENAI_API_KEY` |
|---|---|---|---|
| **DeepSeek**(便宜、中文強) | `https://api.deepseek.com` | `deepseek-chat` | `sk-…`(platform.deepseek.com) |
| **Gemini**(有免費額度) | `https://generativelanguage.googleapis.com/v1beta/openai/` | `gemini-2.5-flash` | aistudio.google.com |
| **Groq**(快、有免費額度) | `https://api.groq.com/openai/v1` | `llama-3.3-70b-versatile` | console.groq.com |
| **本機 Ollama** | `http://localhost:11434/v1` | `gemma3:27b` / `qwen3:8b` | `ollama`(任意非空) |
| **實驗室 Ollama**(需 tunnel) | `http://localhost:11434/v1` | `gemma3:27b` | `ollama` |

其他可調的環境變數(見 `backend/.env.example`):`LLM_TIMEOUT`、`REQUEST_RETRIES`、`ALL_AI`(純 AI 觀戰)、`HUMAN_SEAT`、`HUMAN_TIMEOUT`。

### 用本機 / 實驗室 Ollama(選用)

雲端來源可跳過此步。要用實驗室 GPU 上的 Ollama 時,先開 SSH tunnel 把它映到本機:

```bash
ssh -L 11434:localhost:11434 wireless-rsync
curl http://localhost:11434/v1/models     # 驗證
```

本機跑則安裝 [Ollama](https://ollama.com) 後 `ollama serve` + `ollama pull gemma3:27b`(或 `qwen3:8b`)。

## 怎麼玩

- **真人模式**:在 Lobby 填名字、選座位與職業配置 → 輪到你時會跳出發言框 / 投票 / 夜晚行動;逾時(`HUMAN_TIMEOUT`)自動採合法預設。
- **純 AI 觀戰**:Lobby 選觀戰模式,全程自動進行,適合 demo。
- **離線範例**:`?mock=1` 或首頁「播放範例(Mock)」按鈕,不需後端。
- **快捷鍵**:`空白鍵` / `⏸` 暫停事件流;`D` 切換思維透視(顯示每個 AI 的內心話)。

## 專案結構

```
werewolf/
├── backend/                 # FastAPI + WebSocket + 手寫遊戲狀態機 + LLM agent
│   └── src/werewolf/        #   engine / agent / llm / parse / prompts / roles / win / server …
├── frontend/                # React + Vite 前端(純渲染後端事件)
│   └── src/                 #   App.jsx · state.js · components/ · mock/
└── docs/                    # 設計決策、模擬數據、海報與 PPT 素材
```

## 技術棧

| 層 | 技術 |
|---|---|
| 後端 | Python 3.12 · uv · FastAPI · WebSocket · `openai` SDK · OpenCC(簡轉繁) |
| 前端 | React 19 · Vite 8(JS,`useReducer` 驅動,無額外狀態庫) |
| LLM | 任何 OpenAI 相容來源(DeepSeek / Gemini / Groq / Ollama) |
| 架構 | 後端狀態機為遊戲核心;前端只渲染事件;LLM 只在葉節點被呼叫,失敗即 fallback |

## 文件

`docs/` 內有完整脈絡,建議入口:

- `05-handoff.md` — 全局地圖(架構、檔案職責、WebSocket 協定、已知問題)
- `00-decisions.md` / `03-implementation-plan.md` — 設計決策與實作計畫
- `08-sim-results*.md` — 批次模擬數據(狼人比例掃描、AI 守門 A/B)
- `09-poster.md` / `10-ppt.md` / `11-poster-build.md` — 海報與簡報(含講稿、製作方式)

## 安全

- `backend/.env`(含 API key)已 `.gitignore`,**請勿提交**;範本見 `backend/.env.example`。
- 螢幕錄影等大型素材(`*.mov`)不入庫。
