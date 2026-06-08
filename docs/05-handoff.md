# 交接文件(新對話請先讀這份)

> 給「換一個對話接手」用的全局地圖。先讀這份 → 再看 `06-improvements.md`(待辦)與 `07-presentation.md`(demo/報告)。
> 專題:LLM 多代理人狼人殺,繁體中文,真人 + AI 同場。時程見 `00-decisions.md`。

> **海報 = 已定稿(2026-06-06)**:研討會海報用程式(python-pptx + LibreOffice)在助教 template 上生成,成品 `docs/poster-assets/模組期末報告海報.pptx`。**內容定稿(as-built)見 `09-poster.md`**;製作方式/工具鏈/重建指令/回饋史見 **`11-poster-build.md`**。思維透視已改用真實 Game 14 淺色重繪卡(非截圖);footer = 無外框 logo 列。**PPT 已有程式生成草稿** `docs/poster-assets/期末報告簡報.pptx`(16:9、8 張、講稿寫進備註欄;腳本 `build_ppt.py`,講稿稿 `10-ppt.md`,重建/規格見 `11-poster-build.md`)——下一步是依需求人工潤飾。`09/10` 皆全形標點。
>
> **最新進度(2026-06-06)**:① 結構化標籤改**英文** `<thought>/<speech>` 預設(內容仍繁中)。② 修了兩個格式 bug:`clip_speech` 漏 `thinking`、`_too_similar` 擋「發言≈內心」(漏給發言標籤的 fallback)。③ **線上 AI 守門最終 A/B(8w2 各100場):洩漏 14%→2%、狼自曝 7→0、p≈0.002 顯著**(之前「砍半」「17%=17%」都是判準/bug 造成的誤判,已修正)。④ 狼人比例掃描定案:6人72%→7人61%→8人57%→9人46%(9人2狼最平衡)。⑤ 海報 3 張新圖:`architecture/fsm/agent.svg`;`winrate/ab_guard.svg` 已更新。⑥ Mock 重寫對齊現行事件(內心嵌發言、死亡走 death_announce、投票帶 votes)。GitHub:`sirubell/werewolf-llm-agents`(.env 未上)。數據細節見 `08-sim-results.md`。

## 一句話現況
**雛形已可完整遊玩、可 demo。** 真人模式(扮 1 號)與純 AI 觀戰皆通;6 種角色、可調人數/職業、節奏暫停、思維透視、Mock 範例播放(demo 保險)、雲端(DeepSeek)/本機(gemma3)可開局選擇。剩的是「打磨 + demo 保險」,核心功能不缺。

## 怎麼跑(三個終端)
```bash
# 1) (只有用本機 gemma3 才需要)SSH tunnel 到實驗室 Ollama,自動重連:
while true; do ssh -N -o ServerAliveInterval=20 -o ExitOnForwardFailure=yes -L 11434:localhost:11434 wireless-rsync; sleep 2; done
# 2) 後端(務必帶 --reload,否則改 code 不生效——踩過坑)
cd "backend" && uv run uvicorn werewolf.server:app --reload --port 8000
# 3) 前端
cd "frontend" && npm run dev          # http://localhost:5173
```
- 用 **DeepSeek(預設)** 完全不需要 tunnel,網路通即可。`.env` 已設好 key。
- 改 `.env` 後即使有 `--reload` 也要**手動重啟後端**(env 在 import 時讀)。
- 無後端也能 demo:前端按「播放範例(Mock)」或開 `?mock=1`。

## 架構心智模型
**後端 FSM 是唯一真實來源;前端只是把事件畫出來 + 收人類輸入的笨渲染器。** LLM 只產出 (a) 一句繁中發言 (b) 一個結構化決策;解析失敗一律 fallback 到隨機合法選項 → **demo 永不卡死**。單一 process、記憶體內單局、無 DB。

```
瀏覽器 (React)  ←──WebSocket /ws (JSON 事件)──→  FastAPI (server.py)
   state.js reducer                                 │ GameSession：橋接人類動作
   App.jsx 事件佇列/暫停                            ▼
                                          engine.run_game() ── async generator
                                            │ yield 事件 / await provider()
                                            ▼
                              provider = 人類(server._ask_human, Future+timeout)
                                       或 AI(providers.ai_provider → agent.py → llm.py)
```

## 後端檔案地圖(`backend/src/werewolf/`)
| 檔案 | 職責 | 重點 |
|---|---|---|
| `config.py` | 讀 .env + `MODEL_PRESETS` / `resolve_preset()` | 開局可切模型來源;deepseek key 退回 `OPENAI_API_KEY` |
| `models.py` | `Role/Team/Phase` enum、`Player/NightActions/GameState` | `GameState.votes` 欄位其實**沒被用到**(死碼) |
| `roles.py` | `build_players()`、`sanitize_composition()`、`PERSONALITIES` | 名稱一律含座號;狼人開局互知同伴(寫進 memory) |
| `win.py` | `check_winner()` | 狼全滅→好人;存活狼≥存活好人→狼勝 |
| `llm.py` | OpenAI 相容呼叫、retry、timeout、OpenCC 簡轉繁 | `set_provider()` 動態換來源;`keep_alive` 只對 Ollama 送;失敗只印 stderr |
| `parse.py` | 標籤行解析 + 多層 fallback | `extract_seat`「號→seat-1」;`clip_speech` 去思考前綴/截長 |
| `prompts.py` | 全部繁中 prompt + `SPEECH_HINTS` | 發言強制點名+理由+回應,禁空話;狼授權說謊 |
| `agent.py` | 單一 AI 回合(組 prompt→LLM→parse→**AI 守門**) | `SPEECH_TEMP=0.85`;`ai_guard_speech` 線上守門(`GUARD_ENABLED`);`ai_speak` 分層 fallback(解析→搶救截斷→重試→guard→中性墊檔) |
| `engine.py` | FSM 主體 | 夜序 GUARD→WOLF→SEER→WITCH;獵人開槍遞迴;隨機起頭發言;平票不出局 |
| `providers.py` | AI 決策分派 | 純分流到 agent.* |
| `server.py` | WebSocket / `GameSession` | 人類動作 Future park + timeout;夜晚不洩漏他人思考;角色揭露策略 |
| `runner_cli.py` | 純文字跑整局(無前端) | 除錯/錄 log 用 |

## 前端檔案地圖(`frontend/src/`)
| 檔案 | 職責 |
|---|---|
| `App.jsx` | 持 WebSocket、事件佇列+暫停(空白鍵/⏸)、死亡自動暫停、結算後回顧、鍵盤(D 思維透視) |
| `state.js` | reducer:事件→UI 狀態(唯一狀態變更入口) |
| `ws.js` | WebSocket client,指數退避自動重連(**重連不會補回中斷期間的事件**) |
| `constants.js` | PHASE、NIGHT_PHASES、phaseLabel、ROLES 圖示、WINNER_LABEL |
| `components/Lobby.jsx` | 兩欄標題頁:模式/名字/模型 ‖ 職業配置;送 `start_game` |
| `components/PlayerGrid.jsx` | 玩家卡(存活/死亡灰化、發言/思考高亮、揭露角色) |
| `components/SpeechLog.jsx` | 發言/系統公告 feed;**思維透視已內嵌於此**:`showThoughts` 開啟時,每句發言下方顯示內心話,反思/投票理由/夜晚行動也以內心話小字出現在時間軸(`kind:'thought'`) |
| `components/ActionPanel.jsx` | 依 `request_human_action.kind` 切換發言框/投票/夜晚行動;女巫表單看 heal/poison flag |
| ~~`components/DebugPanel.jsx`~~ | 已移除;思維透視改為內嵌議事紀錄(🧠 / D 鍵切換 `debugOpen` → `SpeechLog showThoughts`) |
| `components/DeathSplash.jsx` / `GameOverOverlay.jsx` / `PhaseBanner.jsx` / `ThinkingIndicator.jsx` | 死亡畫面 / 結算 / 階段橫幅 / 思考指示 |
| `mock/mockEvents.js` | 假事件流,給無後端 demo |

## WebSocket 協定
**Server→Client**:`game_state`(快照,含揭露的角色)、`phase_change`、`ai_thinking{seat,name}`、`player_spoke{seat,name,text}`、`death_announce{deaths[]}`、`vote_result{tally,executed}`、`request_human_action{kind,options,context,heal_available?,poison_available?,victim_name?}`、`debug_thought{seat,name,phase,thought,raw}`、`game_over{winner,roles}`、`error`。
**Client→Server**:`start_game{mode,model,composition,human_name?,human_seat?}`、`human_speech{text}`、`human_vote{target}`、`human_night_action{target | heal,poison_target}`。

> 注意:`vote_result` 目前**只帶票數統計(tally),不帶「誰投給誰」**。後端雖把逐票寫進 `public_log`(給 LLM 看),但那不會發到前端 → 前端看不到投票連線。詳見 `06-improvements.md` #2。

## 已知 bug / 怪癖(接手前先知道)
1. **`GameState.votes` 是死碼** — `_day_vote` 用區域變數統計,沒寫回 state.votes。無害,但別被誤導。
2. **女巫同一晚可同時用解藥+毒藥** — 經典規則通常禁止「一晚雙開」。目前引擎允許(規則變體)。
3. **女巫可自救** — 沒有「首夜後不可自救」限制。規則變體。
4. **狼人不互相討論** — 夜晚只有一隻狼(優先人類狼)決定刀口,另一隻狼完全沒輸出、思維透視也看不到牠。**這是「多代理人」賣點的最大弱點**,見 `06` #1。
5. **重連不補事件** — WS 中斷期間的事件遺失,且後端沒有「重送快照」機制。demo 網路不穩時有風險 → 用有線/Mock/備用影片。
6. **LLM 失敗是靜默的** — 只印 stderr,前端不知道。若模型連不到,整場會變 fallback 空話(「我先聽聽大家怎麼說」)卻沒有任何提示。見 `06` #5。
7. **context 只取 `public_log[-12:]`** — 8–9 人局一輪發言就快塞滿,投票時可能看不到早發言者。見 `06` #4。
8. **`server.py` 的 `_NIGHT_KINDS` 常數沒被使用**(死碼)。
9. **性格 >6 人會重複**(`random.choice` 允許重複)。
10. **無單元測試** — 計畫本來要對 `win.py`/`parse.py` 寫測試,目前沒有。

## 安全/機密
- **不要用 `siru` SSH 帳號**(管理員帳號);跑指令用 `wireless-rsync`。
- DeepSeek API key 放在 `backend/.env`(已 gitignore),**不可 commit**。
