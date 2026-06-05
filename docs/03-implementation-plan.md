# 狼人殺 Multi-Agent LLM Demo — 實作計畫

## Context(為什麼做這個)

這是大學專題,要做一個「LLM 多代理人狼人殺」可玩 demo。**6/6 交海報、6/14 正式報告(10 分鐘、無 QA)、約 6/10 前交 PPT**。預計 2-3 天做出雛形,**完成度不重要,但「10 分鐘現場 demo 必須穩」最重要**。目標:真人扮一個玩家 + 5 個 AI 一起玩繁體中文狼人殺,畫面即時呈現發言/投票/死亡,並能秀出每個 AI 的「內心想法」給評審看。

所有高層決策見 `docs/00-decisions.md`、模型研究見 `docs/01-models-research.md`、伺服器設定見 `docs/02-server-setup.md`。

## 核心原則

- **後端 FSM 是唯一真實來源**,前端只是「把事件畫出來 + 收人類輸入」的笨渲染器,遊戲邏輯絕不放前端。
- **LLM 周圍全是確定性 Python**:LLM 只產出(a)一句繁中發言、(b)一個結構化決策(目標座位/投票/救+毒)。解析失敗就 fallback 到「隨機合法選項」,**demo 永不卡死**。
- **單一 process、記憶體內單局**,無 DB、無登入、無持久化。
- **可切換 LLM 來源**:用 `openai` SDK 指向 Ollama `/v1`,靠環境變數切主力(伺服器 gemma4:31b)/ 本機(qwen3:8b)/ 雲端(DeepSeek)。

## 技術棧

- 後端:Python(**uv** 管理)+ FastAPI + WebSocket,async。LLM 走 `openai` SDK → Ollama `/v1`。
- 前端:React + Vite(JS,求快)。
- 模型:主力 `gemma4:31b`(實驗室 5090,SSH tunnel 到 localhost:11434);備援本機 `qwen3:8b`;雲端 DeepSeek(可選)。
- **不用** agent 框架,手寫有限狀態機。
- 角色:6 人 = 2 狼人 + 1 預言家 + 1 女巫 + 2 平民。
- 模式:真人扮一席 +5 AI(主)/ 純 AI 觀戰(次,同一套程式碼,人類席自動由 AI 代答)。

## 資料夾結構

```
werewolf/
├── docs/                    # 已存在
├── README.md               # 怎麼跑、env、tunnel 指令
├── .env.example            # OPENAI_BASE_URL / MODEL / OPENAI_API_KEY
├── backend/                # uv 專案
│   ├── pyproject.toml
│   └── src/werewolf/
│       ├── config.py       # 讀 env:base_url, model, key, timeout, ALL_AI, HUMAN_SEAT
│       ├── models.py       # Role/Team/Phase enum、Player/NightActions/GameState dataclass
│       ├── roles.py        # 6 人配置表、陣營判定
│       ├── win.py          # 勝負判定(好寫好測)
│       ├── llm.py          # OpenAI 相容 client、retry、timeout
│       ├── parse.py        # 穩健結構化輸出解析 + fallback
│       ├── prompts.py      # 所有繁中 prompt 模板 + 性格字串
│       ├── agent.py        # 單一 AI 回合:組 prompt→LLM→parse→決策
│       ├── engine.py       # FSM:async generator,yield 事件、await 決策提供者
│       ├── runner_cli.py   # 里程碑1:純文字跑完整局到 console
│       └── server.py       # FastAPI + /ws:橋接 engine ↔ WebSocket
└── frontend/               # Vite + React
    └── src/
        ├── App.jsx         # 持有 WebSocket + 遊戲狀態,路由事件
        ├── ws.js           # WebSocket client
        ├── state.js        # reducer:事件→狀態
        └── components/     # PlayerGrid, PhaseBanner, SpeechLog,
                            # ActionPanel, ThinkingIndicator, DebugPanel
```

## 遊戲狀態機

**Phase**:`LOBBY → NIGHT_WOLF → NIGHT_SEER → NIGHT_WITCH → DAY_ANNOUNCE →(勝負判定)→ DAY_DISCUSS → DAY_VOTE → DAY_EXECUTE →(勝負判定)→` 回 `NIGHT_WOLF`(day+1)或 `GAME_OVER`。

- 夜晚順序:狼人殺人 → 預言家查驗(結果只進預言家私有記憶,不公開)→ 女巫看今晚被殺者,決定救/毒(解藥毒藥各一次,用 `heal_used`/`poison_used` 追蹤)。
- 白天:公布昨夜死亡 → 依座位輪流發言(每人一次,後者聽得到前者)→ 投票(可並行)→ 結算出局。
- **平票規則(簡化)**:無人出局,公告「平票」。避免加賽複雜度。
- 首夜與一般夜相同(不做首日無死亡特例,簡化)。

**勝負**(在 DAY_ANNOUNCE 與 DAY_EXECUTE 檢查):狼人全滅→好人勝;存活狼 ≥ 存活好人→狼勝(2 狼很快觸發,demo 節奏快)。

**資料模型**:`Player(seat,name,role,team,alive,is_human,personality,memory[])`、`NightActions(wolf_target,seer_target,seer_result,witch_heal,witch_poison_target)`、`GameState(players,phase,day,public_log[],night,votes{},heal_used,poison_used,winner)`。

**engine 形狀**:`async def run_game(state) -> AsyncIterator[Event]`,yield 事件、`await decision_provider(state,seat,kind)`。提供者抽象掉「人 vs AI」:AI 席 → `agent.py`;人類席 → 若 ALL_AI 則退回 AI,否則發 `request_human_action` 並 park 一個 `asyncio.Future`,由 server 收到 `human_*` 時 resolve。**人類動作加 90s timeout → 逾時自動合法預設**,避免人卡住整局。

## Agent 層

單一 AI 回合:組 context(system:角色規則+性格+繁中+長度限制;user:精簡公開 log + 該 agent 私有記憶 + 具體提問 + 輸出格式)→ LLM(發言 temp≈0.8、決策≈0.3、小 max_tokens)→ parse。

**結構化輸出(最大風險,重點防禦)**:用「標籤行」格式(本地模型比巢狀 JSON 更聽話),同時拿到隱藏思考與公開發言:
```
思考: <一句內心話,不公開>
發言: <2-3句繁中,公開>
```
決策類:`選擇: <座位號>` / `投票: <座位號>` / 女巫 `救人:是/否` `毒人:座位號或無`。
`parse.py`:先試 `json.loads` → 失敗則 regex 抓 `選擇:\s*(\d)` 等 → 抓第一個對應「存活合法席」的數字 → 都失敗則隨機合法目標 + 記 `parse_fallback`。**永遠回傳合法決策**。

**性格**:開局洗牌分配短字串(冷靜邏輯派/衝動帶風向/謹慎話少/愛開玩笑/強勢指揮/膽小跟風…),只改語氣不改規則,讓 demo 有生命力。

## WebSocket 協定(單一 `/ws`,JSON,皆有 `type`)

Server→Client:`game_state`(快照)、`phase_change`、`ai_thinking{seat,name}`、`player_spoke{seat,name,text}`、`death_announce{deaths}`、`vote_result{tally,executed}`、`request_human_action{kind,options,context}`、`debug_thought{seat,name,phase,thought,raw?}`、`game_over{winner,roles}`、`error`。
Client→Server:`start_game{mode,human_name?,human_seat?}`、`human_speech{text}`、`human_vote{target}`、`human_night_action{...}`。

## 前端(React+Vite,狀態驅動)

`state.js` reducer 把每個事件映射成 UI 狀態。元件:PhaseBanner(第N天+夜/討論/投票)、PlayerGrid(6 卡:存活/死亡灰化、揭露時顯示角色、高亮當前發言/思考者)、SpeechLog(滾動 feed,系統公告與發言不同樣式)、ThinkingIndicator(「X 思考中…」)、ActionPanel(依 `request_human_action.kind` 切換:發言框/投票鈕/夜晚行動)、GameOver overlay(勝方+全角色揭露)。一份 `styles.css`、深色主題、用 `useReducer` 不另引狀態庫。

**Debug 內心話視窗**(評審 wow 點,幾乎零成本):agent 本來就產 `思考:`,engine 一併發 `debug_thought`,`DebugPanel` 用開關顯示各席隱藏推理。**絕不在公開 SpeechLog 顯示**。

## 建置順序(隨時有可跑成品)

- **M0 Scaffold(~30min)**:`uv init backend`、`uv add fastapi "uvicorn[standard]" openai python-dotenv pydantic`;`npm create vite frontend`;寫 `.env.example`。
- **M1 純文字全 AI 局(最高優先,~半天)**:models/roles/win/llm/parse/prompts/agent/engine/runner_cli。console 跑完整 6 人局。**這就是整個遊戲核心,跑通=專題基本完成**。經 SSH tunnel 接 Ollama 測。
- **M2 WebSocket(~2-3h)**:server.py 包同一個 `run_game`,改成廣播事件。用 websocat/簡易 HTML 測事件流。
- **M3 前端觀戰(~半天)**:PlayerGrid/PhaseBanner/SpeechLog/Thinking/GameOver,瀏覽器跑全 AI 端到端 → 已是可 demo 成品。
- **M4 真人入局(~半天,主 demo 路徑)**:request_human_action + Future park + ActionPanel + timeout。
- **M5 收尾**:DebugPanel、性格調校、日夜主題、發言長度壓縮、來源切換測試。

**風險與砍件線**:#1 本地模型結構化輸出 → parse 分層 fallback(M1 就做穩);#2 延遲 → 短 max_tokens+裁剪 context+每天每人只發言一次+2 狼快結束;#3 人類卡住 → timeout 自動預設;#4 demo 網路 → env 切本機 qwen3:8b + **錄備用影片**。✂️ 時間不夠可砍:DebugPanel、性格(用通用)、女巫(改 5 人局)、真人模式(退回全 AI 觀戰即完整 demo)。

## 驗證

- **M1**:`ssh -L 11434:localhost:11434 wireless-rsync` 後 `uv run python -m werewolf.runner_cli`;`curl localhost:11434/v1/models` 有模型;跑 5 局都到 GAME_OVER 不崩。對 `win.py`/`parse.py`(含壞字串)寫單元測試。
- **M2**:`websocat ws://localhost:8000/ws` 送 `{"type":"start_game","mode":"all_ai"}`,事件以 `game_over` 收尾。
- **M3**:瀏覽器跑全 AI,死亡灰化、feed 填入、結束揭露角色。
- **M4**:扮人類席,確認 request 在對的階段到、投票/發言生效、逾時自動解決。
- **M5/demo 前**:整局計時 < 8 分鐘留 buffer;測來源切換(關 tunnel→本機 qwen3:8b 仍能跑完);錄備用影片。

## 開發工具(Claude Code Plugin,選用,需你自己 `/plugin` 裝)

- **Context7**:即時正確的 FastAPI/React/openai SDK 文件,減少寫錯 API。
- **frontend-design(官方)**:UI 賣相(poster/評審會看)。
- LSP(Pyright / TypeScript)行有餘力再加。

## 後續

計畫核可後,我會把本檔複製一份到 `docs/03-implementation-plan.md` 供新對話接續,然後從 M0 開始實作。
