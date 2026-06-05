# 模型現況研究(2026/6 查證,非靠記憶)

## 結論

- **DeepSeek V4** 中文最強但太大(1.6T / 284B MoE),**本機跑不動,只能 API**。
- 能塞進 RTX 5090 32GB 又中文好的:**Qwen3 32B / Qwen3.6-27B / Gemma 4 31B / Yi 34B**。
- 我們主力用 **gemma4:31b**(伺服器已現成、已實測中文 OK)。

## 模型比較表

| 模型 | 大小(Q4) | 5090 32GB | M2 16GB | 中文 | 備註 |
|---|---|---|---|---|---|
| DeepSeek V4 | 1.6T/284B MoE | ❌ | ❌ | 🥇 榜首(87) | 只能 API;Flash 版 $0.14/M input 超便宜 |
| Qwen3 32B (dense) | ~20GB | ✅ | ❌ | 🥈 阿里原生最強 | 5090 ~52 tok/s |
| Qwen3.6-27B | ~22GB | ✅ | ❌ | 中文榜 75 | 最新、context 大 |
| **Gemma 4 31B (dense)** | ~19-22GB | ✅ **已用** | ❌ | 多語佳、中文略遜 Qwen | Arena 開源榜第 3;**實測 62 tok/s** |
| Yi 34B | ~Q5 適配 | ✅ | ❌ | 中英雙語佳 | 老牌中文 |
| Qwen3 14B | ~10GB | ✅ | ⚠️ 吃緊 | 不錯 | 本機備援上限 |
| Qwen3 8B | ~5-6GB | ✅ | ✅ 安全 | 還行 | 本機備援首選 |
| Gemma 4 E4B | ~3-4GB | ✅ | ✅ | 普通 | 太小,推理可能弱 |

## 實測結果(gemma4:31b @ 伺服器 5090)

System: 「你是狼人但要裝平民,絕不承認,繁中,2句內」
User: 「白天討論,2號懷疑你是狼人,辯護」
→ 輸出:「我真的是平民,2號你為什麼突然懷疑我?你的邏輯在哪裡?」
→ **62.4 tok/s**。中文自然、成功角色扮演(沒破功承認狼人)。✅

## 推論引擎選擇

| 工具 | 適合 | VRAM 行為 | 用不用 |
|---|---|---|---|
| **Ollama** | 兩邊 | 閒置自動卸載 | ✅ 採用(伺服器已裝) |
| vLLM | 高併發伺服器 | 長期佔滿 | ❌ 共用機不適合 |
| llama.cpp / LM Studio / MLX | 本機 M2 | 可控 | 本機備選(LM Studio 有 GUI) |

> 狼人殺白天討論是**循序**的(後發言者要聽前面發言),併發需求不高,Ollama 足夠。

## 來源

- DeepSeek V4: https://simonwillison.net/2026/apr/24/deepseek-v4/ , https://api-docs.deepseek.com/news/news260424
- Gemma 4: https://blog.google/innovation-and-ai/technology/developers-tools/gemma-4/ , https://ai.google.dev/gemma/docs/core/model_card_4
- RTX 50 系本地模型: https://apxml.com/posts/best-local-llms-for-every-nvidia-rtx-50-series-gpu
- 中文 LLM 榜: https://benchlm.ai/blog/posts/best-chinese-llm
