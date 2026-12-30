# 致謝與授權聲明（Credits & Licenses）

本專案（D.C. 系列 8 部曲繁體中文化補丁）為非官方愛好者二次本地化與校訂作品，**絕不包含或再散佈任何遊戲本體、原始影片或商業字型**。在此謹向原作團隊、各作原始簡中漢化組、開源字型作者與開源工具開發者致上誠摯謝意。

---

## 1. 原作開發與發行
- **CIRCUS**：《D.C.II》與《D.C.III》全系列原作開發商、美術、音樂、劇本與註冊商標擁有者。
- **MangaGamer**：《D.C.III R ~X-rated~》英文 Unity 5.5 版發行方。

> 請支持正版，自行購買並準備合法之日文原版（`dc2_pc` 與 `dc3_r` 另見下方版本說明）遊戲檔案後方可套用本補丁。

---

## 2. 各作原始簡中漢化組／作者致謝

> 為維持遊戲內視覺風格與原作一致，本補丁已將遊戲內之漢化組啟動畫面、浮水印、片尾名單卡與聲明文字還原為乾淨之原版畫面／透明層，並於本文件完整保留各方貢獻紀錄。

| 作品 ID | 作品名稱 | 原始簡中本地化來源與致謝 | 本專案繁體中文化與校訂作業 |
| --- | --- | --- | --- |
| `dc2_pc` | 《D.C.II Plus Communication》 | **神櫻中文化翻譯社（神櫻漢化組）**（基於 2008 年原版 PC） | 全量繁轉潤飾（1,557 `.mes`＋3 `.ass`）、87 筆 `非公式新聞部` 與 235 鎖定異體字回填、`dc2pc-cn.EXE` 原生 `MsyhCHT` Bold 700＋189-stride＋QoL A+B＋`.rsrc` 對話框繁化、`logo.crx` 還原乾淨 JP 版、23 張系統／地圖 UI 重繪 |
| `dc2_sc` | 《D.C.II Spring Celebration》 | 歷史民間簡中漢化版（原始檔案未附署名文字檔） | 全量繁轉、詞表統一、補翻未譯 `drm:kko` 線／`aft_0315_f4_otm.mes`／49 檔章節選單／342 標題、189-stride 與 QoL A+B 修補、15 張章節簡介卡＋3 張系統 UI 重繪 |
| `dc2_fl` | 《D.C.II Fall in Love》 | 程式／Debug：**浅冬**；校對／潤色：**锯齿鱼**（原補丁採用 Gemini 4 Carbon） | 全量繁轉、詞表統一、撤除舊 `FONTCHANGER.dll`/`qd61.ttf` 改原生 CP936 + QoL A+B、144 組標題統一、11 張簡介卡＋18 張系統 UI 重繪、7 張 `catchy_*` 與 4 支 OP 還原 JP 原版 |
| `dc2_dm` | 《D.C.II Dearest Marriage》 | 程式／Debug：**浅冬**；校對／潤色：**锯齿鱼**（原補丁採用 Gemini 4 Carbon） | 全量繁轉、詞表統一、撤除舊 `FONTCHANGER.dll`/`qd61.ttf` 改原生 CP936 + QoL A+B、補齊 15 筆漏轉標題與 73 曲 BGM、5 張系統 UI 重繪、3 支 OP 還原 JP 原版 |
| `dc3_pp` | 《D.C.III Platinum Partner》 | **COKEZIGE 漢化組（神無社）** | 全量繁轉、詞表統一（含雙向社團名）、撤除舊 `DC3PP_CN.dll` 改原生 4 KB `.patch` + QoL A+B、還原 `TITLE_BACK02`/`TITLE_CHIP` 並清除 `OPTION.mes` 聲明、19 張系統 UI 重繪、2 支 OP 還原 JP 原版 |
| `dc3_dd` | 《D.C.III Dream Days》 | 程式／Debug：**浅冬**；校對／潤色：**锯齿鱼**（原補丁採用 Gemini 4 Carbon） | 全量繁轉、詞表統一、撤除舊 `FONTCHANGER.dll`/`qd63.ttf` 改原生 CP936 + QoL A+B + 可攜式 `DataDir`、80 組標題三處統一、7 張簡介卡＋19 張系統 UI 重繪、2 支 OP 還原 JP 原版 |
| `dc3_wy` | 《D.C.III With You》 | **COKEZIGE 漢化組（神無社）** | 全量繁轉、詞表統一、撤除舊 `DC3WY_CN.dll`/`cn_Data` 改原生 4 KB `.patch` + QoL A+B + 可攜式 `DataDir`、還原 `LOGO.CRX` 為乾淨 JP 原版、10 筆標題三處同步、9 張簡介卡＋22 張系統 UI 重繪 |
| `dc3_r` | 《D.C.III R ~X-rated~》 | MangaGamer Unity 5.5.0f3 基底 ＋ 2023 年簡中漢化補丁 | 全量繁轉、詞表統一、重烘 4096×4096 Alpha8 SDF 繁中字型圖集（6,158 字模，0 缺字）、13+1 標題三處同步、還原 `gdlogo` 與 7 張片尾終卡並清除 2 張名單圖、21 張 `system0` 系統 UI 重繪 |

*(註：`dc2_pc` 亦同時為本專案跨作統一母詞表之初始基準，現已全面納入 8 部曲發布序列。)*

---

## 3. 開源字型授權（SIL Open Font License 1.1）

所有 UI 與章節簡介圖重繪均採用以下開源繁體中文字型（**本儲存庫不內嵌字型二進位檔**，僅記錄來源與授權）：

- **GenSenRounded2 TW（源泉圓體）**：ButTaiwan — https://github.com/ButTaiwan/gensen-font（SIL OFL 1.1）
- **jf-openhuninn 2.1（粉圓體）**：justfont — https://github.com/justfont/open-huninn-font（SIL OFL 1.1）
- **Noto Sans TC**：Google Noto Fonts — https://github.com/notofonts/noto-cjk（SIL OFL 1.1）

> **遊戲內對話框字型說明**：Circus 引擎 7 作（`dc2_pc`–`dc3_wy`）的執行檔改以系統字型名稱 `MsyhCHT` 渲染對話框正文（Bold 700 預設，支援 `--font-regular`）；**本補丁與儲存庫均不包含任何商業字型檔（如 `msyh*`、`MsyhCHT`、`方正准圆_GBK`、`SIMYOU` 等）**，請使用者自行準備並安裝相容字型。

---

## 4. 開源工具與技術致謝

- **xdelta3 v3.3.0**（Joshua MacDonald）— https://github.com/jmacd/xdelta（Apache License 2.0）；預編譯官方 Windows x86-64 執行檔隨附於 `tools/bin/xdelta3.exe`（詳見 [tools/bin/XDELTA3_NOTICE.md](tools/bin/XDELTA3_NOTICE.md)）。
- **OpenCC**（BYVoid）— https://github.com/BYVoid/OpenCC（Apache License 2.0）；繁簡轉換基準引擎。
- **Locale Emulator**（xupefei）— https://github.com/xupefei/Locale-Emulator（LGPL-3.0）；用於啟動 6 款 Circus 舊世代 CP936 遊戲。
- **SakuraLLM**（開發期未譯補翻輔助，已全數經人工／規則審核覆核）。
- **Python 生態系**：Pillow、NumPy、fontTools、SciPy、pefile 等開源套件。
