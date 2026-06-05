# 目前進度與功能(持續更新)

> 雛形已可玩。後端 `backend/`(uv,FastAPI+WebSocket,手寫狀態機),前端 `frontend/`(React+Vite)。
> 模型主力 `gemma3:27b`(實驗室 5090,Ollama,經 SSH tunnel)。

## 如何啟動
```bash
# 1. tunnel(自動重連版較穩):
while true; do ssh -N -o ServerAliveInterval=20 -o ExitOnForwardFailure=yes -L 11434:localhost:11434 wireless-rsync; sleep 2; done
# 2. 後端(--reload 讓改 code 自動生效)
cd backend && uv run uvicorn werewolf.server:app --reload --port 8000
# 3. 前端
cd frontend && npm run dev   # http://localhost:5173
```
⚠️ 改完 code 若沒裝 --reload,要手動重啟後端,否則玩到的是舊版(踩過幾次坑)。

## 已實作角色(6 種)
狼人、預言家(查驗)、女巫(解藥+毒藥各一次)、**獵人(死亡時開槍,被毒死不能開)**、
**守衛(每晚守一人免狼刀,不可連守同一人;同守同救會死)**、平民。

## 開頭可設定
- 模式:真人對戰(你扮 1 號)/ 純 AI 觀戰
- 職業配置:預設 6/8/9 人三種 preset + 每個職業 ±,即時驗證(狼 < 好人、總數 4–12)
- 平衡參考:狼約佔總人數 1/3;9人經典=3狼+預言+女巫+獵人+3民

## 互動/體驗功能
- 夜晚有人死亡 → **自動暫停**(死亡畫面,點繼續/空白鍵恢復)
- **隨時手動暫停**(右上 ⏸ / 空白鍵),暫停時事件排隊、恢復續播
- **思維透視**(右上 🧠 / D 鍵):看全部 AI 內心,或篩選單一玩家
- 人類模式夜晚不洩漏他人「思考中」
- 每天發言**隨機起頭**(非固定座位序)
- Mock 範例播放(`?mock=1` 或 lobby 按鈕),無後端也能 demo

## Prompt 調校重點(prompts.py)
- 白天發言強制:點名具體玩家 + 給理由 + 回應別人,**禁空話**
- 狼人:授權說謊、假跳預言家、誣陷好人
- 預言家:鼓勵主動公布查驗結果
- 女巫:前期別亂用毒藥(避免遊戲太快結束)

## 已知可再調(M5 收尾候選)
- AI 獵人/女巫有時亂開槍/亂投(隨機 fallback 或判斷不佳)→ 可再強化 prompt
- 本機備援未測(關 tunnel → 本機 Ollama qwen3:8b)
- demo 備用影片未錄

## 接手文件(2026-06-03 全面檢視後新增)
- **`05-handoff.md`** — 新對話接手必讀:架構地圖、檔案職責、WS 協定、已知 bug/怪癖
- **`06-improvements.md`** — 改進清單(依價值/成本排序,每項附檔案位置);最推薦 #1 狼人夜晚商量、#2 投票視覺化
- **`07-presentation.md`** — demo 流程腳本、海報/PPT 架構圖與講點、限制/未來工作、demo 當天檢查表(含「錄備用影片」)
