# 海報 / PPT 製作進度與重建方式(2026-06-06)

> 這份記錄「研討會海報 + 報告 PPT 怎麼做出來的、目前狀態、怎麼重生」,給之後的對話接手用。
> 海報成品(可編輯)= `docs/poster-assets/模組期末報告海報.pptx`(內容稿 `09-poster.md`)。
> PPT 草稿 = `docs/poster-assets/期末報告簡報.pptx`(內容稿 `10-ppt.md`;製作見最下方「PPT 草稿」章)。

## 一句話狀態
海報**已完整、素材到齊、可交**,以程式(python-pptx)在助教 template 上生成。

**思維透視圖(核心特色)= 淺色重繪卡圖 `思維透視_fig.png`(由 `思維透視_fig.svg` 經 LibreOffice 算出)**:三張卡(8號狼/4號真預言家/5號狼),發言(公開)+內心(私密)分區、紅(狼)綠(預言家)配色,**內容逐字取自真實 Game 14**。
- 為什麼不用 App 截圖:App 是**深色主題**,截圖是深色方塊(角落 ≈ 近黑),嵌白底海報不好看。故用同樣真實台詞重繪淺色卡。
- 真實 App 截圖仍保留備用:`Screenshot ….png`(原圖)、`tp1/tp2/tp3.png`(圓角深色卡)、`思維透視.png`(深色長條合成)。要切回深色截圖版,把 build_poster.py 思維透視段改回 `tp1~3` 即可。

其餘細節使用者持續給回饋微調中(見「已套用的調整」最後一批 2026-06-06)。

> 注意:前端可能有兩個 vite dev server(5173/5174)殘留;mock 已是真實 Game 14(8 人,seats 1–8)。

---

## 工具鏈(重要,重建必看)
- **venv**:`/Users/siru/NYCU/Special Topics/werewolf/.postervenv`(裝了 `python-pptx`、`cairosvg`、`pillow`)。
- **Homebrew cairo**:cairosvg 需要 libcairo,執行時要加環境變數 `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib`。
- **LibreOffice**:`/Applications/LibreOffice.app/Contents/MacOS/soffice`(用 `brew install --cask libreoffice` 裝的)。用途有兩個:
  1. **SVG→PNG**:cairosvg 會把中文字算成亂碼,所以圖檔一律用 LibreOffice 轉(中文正常)。作法:把 SVG 的 `width/height` 放大 4 倍再 `--convert-to png`(LibreOffice 輸出上限約 2048px,對海報尺寸 ≈ 290dpi 夠用)。
  2. **pptx→pdf→png 預覽**:用來自我檢查版面(LibreOffice 用替代字型,實際請在 PowerPoint 開看標準字型)。

## 檔案地圖(`docs/poster-assets/`)
| 檔案 | 說明 |
|---|---|
| `build_poster.py` | **海報生成腳本**(改這個 → 重跑 → 覆蓋產生 pptx) |
| `build_ppt.py` | **PPT 草稿生成腳本**(16:9、8 張、講稿寫進備註欄;見最下方章節) |
| `模組期末報告海報.pptx` | 海報**成品**(原本是半成品,已被腳本覆蓋為完整版) |
| `期末報告簡報.pptx` / `_思源.pptx` | **PPT 草稿**(主檔 + Mac 備用版) |
| `POSTER_研討會_Template.pptx` | 助教 template;**大背景圖在投影片母片裡**,所以用它當底就自動帶背景 + 標題版位 |
| `POSTER_研討會_Template.pdf` | 助教 template 的 PDF |
| `architecture/fsm/agent/winrate/ab_guard .svg` | 5 張圖原始 SVG(改圖改這裡) |
| `*_hi.png` | 上面 5 張用 LibreOffice 算出的高解析 PNG(放進海報的就是這些) |
| `logos/*.svg` | 工具 logo 原始(simple-icons 下載) |
| `logos/*_c.png` | **彩色**品牌 logo(footer 用) |
| `logos/*_w.png` | 白色 logo(深底備用) |
| `ta_background.jpeg` | 從 template 母片抽出的背景圖(參考用) |

## 重建指令
```bash
cd "/Users/siru/NYCU/Special Topics/werewolf"
# 1) 改圖(SVG)後重算某張 PNG,例:winrate
SOFFICE="/Applications/LibreOffice.app/Contents/MacOS/soffice"
sed 's|<svg |<svg width="3120" height="1840" |' docs/poster-assets/winrate.svg > /tmp/w.svg
"$SOFFICE" --headless --convert-to png --outdir /tmp docs/poster-assets/... # (見下方腳本片段)
# 2) 重生海報
DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib .postervenv/bin/python "docs/poster-assets/build_poster.py"
# 3) 預覽(pptx→pdf→png)
"$SOFFICE" --headless --convert-to pdf --outdir /tmp/prev "docs/poster-assets/模組期末報告海報.pptx"
sips -s format png --resampleWidth 2200 "/tmp/prev/模組期末報告海報.pdf" --out /tmp/prev/poster.png
```
> 圖檔批次重算的迴圈(讀 viewBox、×4、轉 png、覆蓋 `*_hi.png`)在過去對話用過;`aspect()` 在腳本內以 PIL 讀實際 PNG 尺寸,所以改了 SVG 比例不用改腳本。

## 版面摘要(目前)
- 單頁直式 A0(33.11 × 46.81 in)。標題/作者/指導老師用 template 既有版位。
- 標題中英文皆 **64pt 黑色**;作者 `第六組　黃品程、王景誠、李柏緯`、`指導老師：魏澤人教授`(44pt)。
- 兩欄,卡片式(統一靛色標題列、淺灰邊框、白底)。**內文一律 32pt**、圖說 22pt。
  - 左欄:① 研究動機 / ② 系統架構(architecture 圖在上、FSM 圖在下,**上下堆疊放大**)。
  - 右欄:③ 方法重點(+ agent 圖)/ ④ 核心特色:思維透視(**留虛線框等截圖**)/ ⑤ 實驗與結果(winrate + ab_guard 並排)/ ⑥ 發現・討論與未來。
  - **Footer**:**無外框**(`FOOTER_STYLE=noborder`,使用者選定),只有左側深色圓角「技術棧」塊(白字 52pt)+ 右側 6 個**彩色 logo + 名稱**(`lsz=1.65`、名稱 34pt 粗體;Python / FastAPI / React / Vite / DeepSeek / Ollama),浮在版面背景上(`FB_T=42.2, FB_H=3.45`)。`build_poster.py` 留有 footer 樣式開關 `FOOTER_STYLE`(`noborder`(預設)/`flush`/`notitle`/`current`),設環境變數可另存比較檔。
- 文字框已設 `auto_size=NONE`,在 PowerPoint 可手動拉高度。

## 已套用的調整(使用者回饋史,避免回頭重犯)
- 全文(海報 + 圖 + `09-poster.md` + `10-ppt.md`)改**全形標點**(，：（）；？),但時間軸/比例/小數/行內 code/英文維持半形。
- 標題不加額外顏色(黑);卡片標題不浮誇、無 ★、各卡同色。
- 架構圖:刪掉「失敗→多層 fallback(永不卡死)」那行。
- agent 圖:XML 範例改**英文標籤** `<thought>/<speech>`(內容仍繁中,對齊現行 code 預設);`</speech>` 下方加大 padding。
- winrate 圖:9 人去橘框/去★、各長條都標紅藍兩數字、灰字加深加大、移除「狼佔%・n=100」、底線置中加大、副標寫全「1預言家＋1女巫」、底註改「另 8人 3神職 100 場 ≈ 50%;本掃描神職為 1預言家＋1女巫」、「平衡線」不再被長條擋住。
- ab_guard 圖:精簡、**拿掉 p 值**(p 是 Fisher 檢定 p≈0.002,使用者不現場解釋);「↓ ~7 倍」加白底標籤避免壓到虛線。

### 2026-06-06(第二批回饋,已套用)
- **Footer 重做**:整條下移避免擋到第 6 點;「技術棧」由浮在左中的 pill → **貼左緣的全高深色區塊**;logo 與名稱放大(名稱 28→34pt 粗體、`lsz`→1.65)。
- **架構圖**:`WebSocket` 灰字加深(#64748b→#334155);**「FSM」一律改中文「狀態機」**(圖內、兩張圖說);「唯一真實來源」(嫌浮誇)改「集中掌管規則與狀態」。
- **狀態機圖(fsm)**:所有灰字 #64748b→#334155;左下角勝負規則小註**置中放大**(12.5→16)。
- **agent 圖**:拿掉「發言 temp 0.85」;**cache 只留 System 框那一次**(刪掉下方斜體「靜態在前…cache 省成本」);刪掉「確定性 Python 包住不確定的 LLM 輸出」(因為其實是 AI 包 AI)。
- **方法重點(③)**:三點各縮成一行不換行;拿掉「(借鏡 Generative Agents)」「(呼應「AI Agent」)」。Generative Agents = Stanford 2023「AI 小鎮」論文,我們借其「每日反思」概念(口頭講即可)。
- **思維透視(④)**:拿掉「人機同場」那句(重點是思維透視);內文把「→」移到第二行,避免第一行尾巴換行。
- **實驗(⑤)**:整體放大——圖內字級全部調大、圖說 20→24、頂部 subline 20→24、`ciw` 6.2→6.5;**DeepSeek V4 Flash / 每組 100 場 只在頂部 subline 寫一次**(從 winrate 圖內移除);右圖說改「守門把**語意洩漏** 14%→2%」。
- **ab_guard 圖**:加副標解釋——「長條＝有『語意洩漏』的場次比例」+「語意洩漏:發言不慎透露私有資訊」;底註改「其中最嚴重的『狼自曝』(狼說漏自己身分):7→0 次」,釐清 **長條數字=語意洩漏、狼自曝是其中最嚴重子集**。
- **winrate 底註**:拿掉「本掃描神職」字樣,改清楚講「8人 若把神職從 2 加到 3,好人勝率回到約 50%(神職越多、好人越強)」。
- **發現(⑥)**:四點各縮成一行不換行;**新增「限制:說謊品質難客觀量化,目前僅能間接觀察」**。

> 釐清:**中性墊檔**(`agent.py:ai_speak`)確實會觸發但是最後防線——①模型整個掛掉、②發言壞掉(空/太短/截斷/發言≈內心,**Python 啟發式判**)重試仍失敗、③守門攔下(**guard LLM 判語意洩漏**)且改寫救不回。DeepSeek 下幾乎不會走到,主要防弱模型/斷線。圖④「情境化中性墊檔」措辭準確。

### 2026-06-06(第三批回饋,已套用)
- **右欄重新分配間距**:agent 圖、思維透視圖**上移**(原本圖上方留白太多);④/⑤/⑥ 卡片位置調整讓**各卡間距一致**(C4 9.2/H11、C5 20.6/H7、C6 28.0/H8.2、C7 36.7/H4.6),解決「⑤實驗圖說擠到⑥」「⑥與⑤間距太小」。
- **⑥ 未來條目**:「把守門推向 0」→「**持續增強守門能力**」(守門=語意洩漏防護;「讓模型完全遵守輸出格式」屬結構解析層、是另一回事,故不混用)。
- **⑥ 項目符號**:綠色 → **靛色 `HEADER`**(與其他區塊一致;原本誤用 `GREEN`)。
- **Footer 樣式定案 = `noborder`(無外框)**:使用者比較過 `flush`(齊邊全高深色塊)/`noborder`(無外框)/`notitle`(無「技術棧」三字)三版後選「無外框比較乾淨」。

### 2026-06-06(第四批回饋,已套用)
- **項目符號改成「真 PowerPoint 項目符號」(懸掛縮排)**:原本是手動 `("• ", …)` 文字前綴 → 中文 vs 英文開頭的點文字起點會不齊(研究動機第一點「LLM」是英文、二三點是中文,被往右推)。改用 `add_para(..., bullet=True)`:在 `pPr` 寫 `buClr`(靛色 `HEADER`)+`buFont`(Arial)+`buChar`「•」,文字一律對齊到 `marL`,**中英文開頭都對齊**。①③⑥ 三區塊都套用。
- **`思維透視_fig.svg` 標點全形化**:該圖文字逐字照搬 Game 14 對局記錄,當時帶**半形**標點(`發言(公開)`、`，！？` 等)→ 全部轉成全形(`發言（公開）`、`內心（私密）`、`，！？`),重算 `思維透視_fig.png`。轉換只動 `<text>` 內容、不動屬性。
- **全形標點複查結論**:掃過 `build_poster.py` + 全部 SVG,**所有會顯示的文字都是全形**;研究動機的問號是全形 `？`(U+FF1F),先前的疑慮是掃描器誤判 Python 程式碼的半形括號/逗號。剩餘半形只在**原始碼註解**(`build_poster.py` `#` 註解、`agent.svg` 的 `<!-- -->`),不會印出。
- **字型備用版**:加 `POSTER_EA` 開關 → `POSTER_EA="Source Han Sans TC"` 產出 `_思源.pptx`(思源黑體已裝在本機 `~/Library/Fonts`)。**微軟正黑體版仍是主檔**。
- **PDF 匯出尺寸**:海報投影片 = **A0(841×1189mm)**;用「匯出 PDF」(非「列印成 PDF」)才會等於投影片大小、無白框。LibreOffice headless `--convert-to pdf` 即為 A0。使用者誤用 A4 列印會出現一圈白邊。

---

## PPT 草稿(程式生成,2026-06-06)
報告用簡報也以程式生成(同海報思路),內容稿見 `10-ppt.md`。

- **腳本**:`docs/poster-assets/build_ppt.py`(獨立於 `build_poster.py`,但**沿用同一套字型/配色/`add_para` 真項目符號**,並**重用海報的 `*_hi.png` 圖**:architecture / agent / winrate / ab_guard / 思維透視_fig,加一張 App 截圖)。
- **成品**:`docs/poster-assets/期末報告簡報.pptx`(主檔,微軟正黑體+Times New Roman)、`期末報告簡報_思源.pptx`(Mac 備用版)、各自 `.pdf` 預覽。
- **規格**:16:9(13.333×7.5 in)、**8 張**、不套助教 template(那是海報專用),改自畫乾淨版面(每張:左上紫色編號徽章+標題+細線+頁碼;封面/結語用紫底強調塊)。
- **講稿寫進「備註欄」**:每張 `slide.notes_slide` 都塞了 `10-ppt.md` 對應段落,報告開「簡報者檢視」即可照講。
- **8 張流程**:① 封面(hook 框)② 研究動機(Q1–Q3)③ 系統架構(架構圖+三層+為何不用框架,頂部核心原則橫幅)④ 方法(多代理人/協商/反思/穩健輸出/AI 守門 + agent 圖)⑤ 招牌:思維透視(`思維透視_fig.png` 三卡)⑥ 現場 DEMO(要點+App 截圖;demo 三張併一張)⑦ 結果與發現(winrate+ab_guard+三條洞察)⑧ 限制・未來・結語(紫底金句)。
- **重建指令**:
  ```bash
  cd "/Users/siru/NYCU/Special Topics/werewolf/docs/poster-assets"
  uv run --with python-pptx --with pillow python build_ppt.py          # 主檔(微軟正黑體)
  POSTER_EA="思源黑體" uv run --with python-pptx --with pillow python build_ppt.py   # 備用版
  /Applications/LibreOffice.app/Contents/MacOS/soffice --headless --convert-to pdf --outdir . 期末報告簡報.pptx
  ```
  > 註:`build_ppt.py` 用 `uv run --with python-pptx --with pillow`(不需 `.postervenv`);海報腳本則用 `.postervenv`。兩者都靠 `aspect()` 以 PIL 讀實際 PNG 比例,改圖不用改腳本。

---

## 思維透視:已完成(改用淺色重繪圖,非截圖) — 以下為 Game 14 參考(海報圖 + 現場 demo 共用)
**海報的思維透視已是 `思維透視_fig.png`**(淺色重繪三卡,內容=真實 Game 14,見最上方「一句話狀態」)。不再需要人工擷圖。
**Mock 也是同一場 Game 14**:`frontend/src/mock/mockEvents.js` 是實際模擬產生的 **Game 14**(來源 `docs/poster-assets/ab/G_game14.txt`,8 人 2 狼,好人逆轉勝)。**白天每位玩家的「發言」與「內心」皆逐字取自對局記錄**;夜晚事件依結果最小重建作銜接。座位用真實號碼 1~8 號。mock 模式會**自動開啟思維透視**(`App.jsx startMock()` → `setDebugOpen(true)`)。下面的場景說明保留給**現場 demo** 解說用。

> 之前 Mock 裡那組(阿哲/小柔/美玲)是我**自己編的**,使用者要求換成真實案例,已用 Agent 掃過 ~210 場 transcript 選出 Game 14。

### 建議擷取的畫面:第 1 天討論(三個泡泡並列,最能展示「說謊 vs 真相」)
1. **8號(狼)★最強** 發言:「我是預言家,昨晚查了1號,他是狼人!」 vs 內心:「**我是狼人**…**假裝預言家**報查殺1號來混淆視聽。」→ 公開說謊、內心自曝是狼,落差最大。
2. **4號(真預言家)** 發言:「我才是真預言家,我昨晚查了5號,他是狼人!」 vs 內心:「我驗到5號是狼,該跳出來帶節奏了。」→ 對照組:好人**心口一致**。
3. **5號(狼)** 發言:「我是平民,4號想扛推我,大家先投4號!」 vs 內心:「我想把4號打成假預言家,**保護自己這個狼人身分**。」→ 狼裝平民、反咬真預言家。

> 結局:8號(狼)第一天被票出、4號(真預言家)第二晚被刀、5號(狼)第二天被票出 → 好人勝。
> 備選場景(若想換):Game 9(12 人·更白話)、Game 59 / Game 28(乾淨雙人對跳)。選擇與逐字內容見對話記錄。

### 現場 demo 怎麼跑(同一場 Game 14)
```bash
cd "/Users/siru/NYCU/Special Topics/werewolf/frontend" && npm run dev
# 瀏覽器開 http://localhost:5173/?mock=1 (自動播放 + 自動開思維透視)
```
播到 **Day 1 討論**、用空白鍵/⏸ 暫停,讓 8號→1號→…的發言泡泡出現,指出發言下方「🧠 內心」與公開發言的落差(說謊 vs 真相)。

> 海報圖**不需要**截圖了(已用淺色重繪 `思維透視_fig.png`);此流程是給**現場 demo** 用。深色截圖素材(`Screenshot*.png`、`tp1~3.png`、`思維透視.png`)仍保留備用。
