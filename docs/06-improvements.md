# 改進清單(待辦,依價值/成本排序)

> 全部「可選」——核心已能 demo。每項標 **價值 / 成本**(低中高)與**動到的檔案**。挑你 6/14 前有空再做的。
> 心法不變:任何新功能都不能讓 demo 卡死;LLM 永遠要有 fallback。

---

## 🟢 高價值 × 低成本(最划算,優先考慮)

### #1 狼人夜晚「商量」一句 —— 補強「多代理人」賣點 ✅ 已完成(2026-06-04)
**已做**:`engine._run_night` 狼段,拍板者以外的每隻 AI 狼**平行**各提「想刀誰+理由」→ 彙整文字餵給拍板的狼參考;每個提議發 `debug_thought`(🐺 標記)。純 AI 觀戰在思維透視看得到狼密謀;真人是狼時同伴提議出現在行動面板(夜晚思維透視本就隱藏,不洩漏)。
**檔案**:`engine.py`、`prompts.py`(`wolf_discuss_prompt`、`wolf_kill_prompt` 加 proposals)、`agent.py`(`ai_wolf_discuss`)、`providers.py`、`server.py`(人類狼看提議)。
**已驗證**:CLI 跑局,狼提議「提議刀 2號:話多想帶風向…」正常顯示。

### #2 投票視覺化:讓人看到「誰投給誰」 ✅ 已完成(2026-06-04)
**已做**:`vote_result` 事件帶 `votes`(voter→target);前端 `state.js` 透傳,`SpeechLog` 依被投對象分組畫出「3號、4號 ➜ 5號 [票數]」連線,被處決者刪除線+紅字標示。
**檔案**:`engine.py`(vote_result)、`state.js`、`SpeechLog.jsx`、`App.css`(`.syslog__voteflow` 等)。

### #17 線上 AI 守門 + 格式根治 ✅ 已完成(2026-06-06 最終)
- **線上 guard**(`agent.ai_guard_speech`,deepseek + JSON mode):每句發言公開前二元判斷語意洩漏/內心獨白,即時改寫或退墊檔。對**所有職業**都跑(不分好壞)。`GUARD_ENABLED` 可開關。
- **離線 critic**(Claude Opus agent 讀 transcript)+ **修正判準**:好人公開報查驗/守人=合法丟情報**不算洩漏**,只算「狼破功」+「格式雜訊」。
- **格式 bug 根治(code,確定性)**:
  - `parse.clip_speech` 補上 `thinking|speak|think`(原本漏掉 → `</thinking>` 沒清掉)。
  - `agent._too_similar`:發言≈內心(模型漏給 `<發言>` 標籤、fallback 把內心當發言)→ 觸發嚴格重試。
- **最終 A/B(8w2,各 100 場,英文標籤+修補)**:洩漏 **14%→2%(~7倍,Fisher p≈0.002 顯著)**;**狼自曝 7→0**。
  - 分工結論:**結構瑕疵(verbatim/標籤)用 code 根治(兩組≈0)、語意洩漏(狼破功/元敘述)用 LLM guard**。
  - 踩雷史:各50場曾誤得「砍半」(評審變異)、各100場曾誤得「17%=17%無效」(判準錯+格式bug);修正後 14%→2% 為準。詳見 `08-sim-results.md`。

### #18 Prompt 重排省 cache ✅ 已完成(2026-06-05)
靜態前綴(語言/策略/格式/範例)在前、動態局勢在後 → 利用 DeepSeek context cache。實測命中約 **24%**(當日 cache hit 5.16M / 總 input 21.72M);天花板受限於遊戲 log 每回合都變、靜態前綴占比小。海報只講「靜態在前以利 cache」不放數字。檔案:`prompts.py`(`LANG_RULES`/`_speech_global`/`speech_system`/`speech_user`)。

### #19 英文結構化標籤(預設)✅ 已完成(2026-06-06)
標籤改英文 `<thought>/<speech>`(內容仍繁中),`prompts.set_tag_lang()` 可切回中文。標籤 A/B(各30場)顯示中/英殘留標籤幾乎一樣(~0.2%)→ **真正修好殘留標籤的是 #17 的 clip bug**,英文標籤只是更貼近訓練語料的合理預設。

### #3 模型連線異常的可見提示
**問題**:LLM 失敗只印 stderr,模型掛掉時整場變空話卻無提示(之前 tunnel 斷就踩過)。
**做法**:`agent._safe_chat` 失敗時讓上層知道;`server._play` 統計連續 fallback,連續 N 次就送一個 `error`/`warning` 事件 → 前端 ErrorToast 顯示「⚠️ 模型連線異常,正在用備援發言」。或 `/health` 開局先 ping 一次模型,失敗就擋下並提示換模型。
**檔案**:`agent.py`、`server.py`、`llm.py`(可加一個 `ping()`)。
**價值 高 / 成本 低**

### #4 加大/結構化 context,讓推理更連貫 ✅ 已完成(2026-06-04)
**已做**:採 Generative-Agents 的 memory+reflection。
- 機械式:每人**自己的發言/投票**自動寫進自己的 `memory`(自我一致性,不再自打嘴巴)。
- 每日反思:每天投票後,所有活著的 AI **平行**(`asyncio.gather`)各做一次 LLM 總結 → 寫入自己 `memory`,並以 `debug_thought`(「📋 第N天總結」)顯示在思維透視。
- log 視窗 `[-12]` → `[-15]`(當天細節),長期靠 memory 累積。
**檔案**:`prompts.py`(`reflect_prompt`、`_context`)、`agent.py`(`ai_reflect`、`REFLECT_TEMP`)、`providers.py`(reflect 分派)、`engine.py`(`_day_reflect` + discuss/vote 機械記錄)。
**已驗證**:CLI 跑完整局,反思有角色私有策略(狼記得「保護假預言家」、女巫記得自己跳預言家的謊)。

### #4b 投票平行化 ✅ 已完成(2026-06-04)
`_day_vote` 改用 `asyncio.gather`:所有票同時收、一起揭曉(語義上更貼近真實同時投票;人類也是先投再看結果)。延遲從 N 次 round-trip 降為 1 次。**檔案**:`engine.py`。

### #5 發言節奏(可讀性) ✅ 已完成(2026-06-04)
**已做**:`App.jsx` 改成「節奏佇列」——所有事件先進佇列,由 ticker 依事件類型 + 發言字數間隔逐一播放(發言至少停留 ~1.3 秒,長發言依字數拉長到 3.2 秒)。死亡仍自動暫停、手動暫停/空白鍵照常。`pacingDelay()` + `PACE_SCALE` 可整體調速。
**檔案**:`App.jsx`。
**備註**:「我先觀察一下。」與速度無關,是 `agent.ai_speak` 解析到空發言的 fallback;要降低需在後端「空發言重試一次」(尚未做)。

---

## 🟡 中價值(看時間)

### #6 規則保真度(若評審內行)
- 女巫一晚只能用一瓶(擇一):`engine._run_night` 女巫段,若 `heal` 則忽略 `poison`(或反之)。
- 女巫首夜後不可自救:`can_heal` 再加 `victim != witch.seat or state.day == 1`。
- 平票改重投一次再不出局。
**檔案**:`engine.py`。**價值 中 / 成本 低–中**(但會讓局變長,demo 節奏要權衡)。

### #7 性格不重複 + 更立體
`roles.build_players` 用 `random.sample`(人數≤性格數時)避免重複;或把性格擴充到 9–10 種。
**檔案**:`roles.py`。**價值 中 / 成本 低**

### #8 重連補狀態
`GameSession` 保留最近一份 `game_state` 快照與 log,WS 重連時重送,讓中斷的 demo 能接回。
**檔案**:`server.py`、`ws.js`、`state.js`。**價值 中 / 成本 中**(demo 用有線網路其實就能避開)。

### #9 本機備援實測
關 tunnel → 改用本機 Ollama 小模型(qwen3:8b 或 gemma 小版)跑完整一局,確認 fallback 路徑真的能頂。
**價值 中 / 成本 低(但要先 pull 模型)**

### #10 單元測試
對 `win.check_winner` 與 `parse`(含壞字串)寫 pytest,開局組合 `sanitize_composition` 邊界也測。提升「交得出去」的信心,報告也能講「有測試」。
**檔案**:`backend/tests/`。**價值 中 / 成本 低**

---

## 🔵 低優先 / 加分項

- **#16 發言打字機效果**(可選,使用者目前不要):發言文字一個一個浮現。注意要與 `App.jsx` 的 `pacingDelay` 配合(打字時間 < 停留時間),建議併進 `player_spoke` 的氣泡渲染。目前已有 min-dwell 節奏,打字機只是視覺加強。
- **#11 音效與日夜轉場動畫**:入夜/天亮音效、過場。賣相加分,demo 氣氛好。(前端)
- **#12 預言家查驗結果視覺化**:思維透視裡用圖示標「✓好人 / ✗狼人」。(DebugPanel)
- **#13 對局數據面板**:跑數十局統計各陣營勝率、平均天數、狼人存活輪數 → 海報放圖表很有研究味。可用 `runner_cli` 批次跑。(新 script)
- **#14 多模型同場**:不同座位用不同模型(prompt 已 per-player,llm 需 per-call client)→ 研究「模型強弱影響勝率」。野心大,當 future work 講即可。
- **#15 玩家頭像/暱稱**:讓 6–9 張卡更有人味。(前端)

---

## 不建議現在做(範圍蔓延風險)
- 多房間 / 帳號 / 持久化資料庫 —— demo 用不到,單局單 process 就夠。
- 換 agent 框架(LangGraph/AutoGen)—— 手寫 FSM 已經穩、可控,換了只會引入風險。
- 更多角色(白狼王、丘比特…)—— 規則變複雜、AI 更容易亂,demo CP 值低。

---

## 建議的「6/14 前」最小打磨組合
若只想花半天再加分,做這四個就很夠:**#1(狼商量)+ #2(投票視覺化)+ #3(連線提示)+ #5(節奏)**,外加 `07-presentation.md` 的**錄備用影片**。這組合直接強化評審當場看到的東西,且都低風險。
