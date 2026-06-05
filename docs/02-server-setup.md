# 伺服器與連線設定

## 機器

- **AI 主機**:`ai-wireless-server`,**RTX 5090 32GB**(實測閒置時 ~654MB / 28%,幾乎沒人用)
- 共用機器,使用者本人是管理員。**請勿長期佔滿 VRAM**(故用 Ollama 不用 vLLM)。

## SSH(`~/.ssh/config`)

| Host | 用途 | 帳號 | 備註 |
|---|---|---|---|
| `wireless` | **人類互動用** | m314832011 | 連上自動 `zellij attach -c` |
| `wireless-rsync` | **跑指令/腳本用** | m314832011 | 同機器但不觸發 zellij,適合非互動 |
| ~~`wireless-siru`~~ | 勿用 | siru | siru 是管理員帳號,**不要用** |

```bash
# 跑遠端指令(非互動):
ssh wireless-rsync 'nvidia-smi; ollama list'
```

> 注意:140.113.x 是校內網路。demo 當天若攤位連不到 → 啟用本機/雲端備援。

## Ollama 指令速查

```bash
ollama list                       # 看有哪些模型
ollama ps                         # 看目前載入 VRAM 的模型
ollama pull qwen3:32b             # 需要更強中文時再下載
# 透過 HTTP API(OpenAI 相容路徑也支援 /v1/chat/completions):
curl http://localhost:11434/api/chat -d '{"model":"gemma4:31b","stream":false,"messages":[...]}'
```

伺服器現有模型:`gemma4:31b`(19GB)、`gemma3:27b`(17GB)。

## 省資源設定

```bash
export OLLAMA_KEEP_ALIVE=2m       # 閒置 2 分鐘卸載模型,釋放 VRAM
export OLLAMA_MAX_LOADED_MODELS=1 # 只保留一個模型在記憶體
```

## 本機 M2(待辦)

- 還沒裝 Ollama。選項:Ollama(CLI,簡單) 或 LM Studio(GUI)。
- 實作階段再 `ollama pull qwen3:8b` 測速度。
- 同樣設短 KEEP_ALIVE,避免吃滿 16GB(要留給瀏覽器)。

## LLM 來源切換(程式用環境變數)

```bash
# 主力:伺服器(需先建 SSH tunnel 或同網域)
OPENAI_BASE_URL=http://<server>:11434/v1   MODEL=gemma4:31b
# 本機備援:
OPENAI_BASE_URL=http://localhost:11434/v1  MODEL=qwen3:8b
# 雲端備援(可選):
OPENAI_BASE_URL=https://api.deepseek.com   MODEL=deepseek-chat   # + API key
```

> 從筆電連伺服器 Ollama:用 SSH tunnel `ssh -L 11434:localhost:11434 wireless-rsync`,
> 程式就指向 `http://localhost:11434/v1`。
