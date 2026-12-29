# 技術架構與疑難排解（Technical Notes）

## 1. 引擎世代對照

| 作品 | 引擎 | 解析度 | 文字編碼 | 啟動環境 | 存檔位置 |
| --- | --- | --- | --- | --- | --- |
| `dc2_sc` | Circus DirectDraw / MES v1 | 800×600 | CP936 | Locale Emulator (`zh-CN`) | 遊戲目錄 `SaveData\` |
| `dc2_fl` | Circus DirectDraw / MES v1 | 800×600 | CP936 | Locale Emulator (`zh-CN`) | 遊戲目錄 `AdvData\saveData\` |
| `dc2_dm` | Circus DirectDraw / MES v2 | 1024×576 | CP936 | Locale Emulator (`zh-CN`) | 遊戲目錄 `AdvData\saveData\` |
| `dc3_pp` | Circus DirectDraw / MES v3 | 1024×576 | CP936 | Locale Emulator (`zh-CN`) | 登錄檔 `SaveDir` / 遊戲目錄 `AdvData\saveData\` |
| `dc3_dd` | Circus D3D9 / MES v5 | 1024×576 | CP936 | Locale Emulator (`zh-CN`) | 登錄檔 `SaveDir`（`DataDir` 已改可攜式） |
| `dc3_wy` | Circus D3D9 / MES v4 | 1024×576 | CP936 | Locale Emulator (`zh-CN`) | 登錄檔 `SaveDir`（`DataDir` 已改可攜式） |
| `dc3_r` | Unity 5.5.0f3 / `CircusScr1.0` | 1024×576 | UTF-8 | 原生直接啟動（免 LE） | `%APPDATA%\Mangagamer\DaCapo3R\` |

## 2. 6 款 Circus 作品的核心改進

1. **全面移除舊世代外掛 Hook DLL 與自訂字型碼表**：撤除 `FONTCHANGER.dll`、`winmm.dll`、`qd61.ttf`/`qd63.ttf`、`DC3PP_CN.dll`、`DC3WY_CN.dll` 與 `cn_Data\`，消除「路徑層數不可超過 2 層」與啟動彈窗等限制。
2. **原生 CP936 + 雙層字形快取修補**：補齊 DBCS 前導位元組檢查、`CHARSET=0x86` 與無碰撞字形快取，避免 `0xFD`/`0xFE` 次位元組碰撞或亂碼。
3. **QoL 體驗優化**：
   - **QoL A**：點擊推進對話時不中斷當前角色語音播放。
   - **QoL B**：滑鼠滾輪向下可前進對話（`dc3_dd`/`dc3_wy`/`dc3_r` 為原生支援，`dc2_sc`–`dc3_pp` 透過 `.patch` 區段修補）。
4. **字重切換**：6 款 Circus 執行檔預設使用 `MsyhCHT` Bold 700，並保留命令列參數 `--font-regular` 可切換為 Regular 400。
5. **可攜式 `DataDir`**：`dc3_dd` 與 `dc3_wy` 已跳過登錄檔 `DataDir` 讀取，改從自身所在資料夾讀取資源，避免舊光碟／ISO 路徑劫持（保留 `SaveDir` 不影響既有存檔）。

## 3. `dc3_r`（Unity 5.5.0f3）技術說明

- `sharedassets0.assets` 內建重新烘焙之 **4096×4096 Alpha8 SDF 字型圖集**（6,158 字模，含教育部常用國字、全劇本字元、假名與原生音符 `♪`，同時覆蓋正文與存讀檔介面，0 缺字）。
- `Assembly-CSharp.dll` 採 613/613 條 `#US` UTF-16LE 嚴格等長原地修補，0 IL 改動。
- `StreamingAssets/bg1`：還原 7 張乾淨 JP 片尾終卡，並將 2 張簡中名單圖覆蓋為全透明 DXT5。
- `StreamingAssets/system0`：還原乾淨 JP `gdlogo`，並重繪 21 張系統 UI 貼圖為繁體中文（`GenSenRounded2 TW` 風格）。
- `StreamingAssets/subtitles`：維持原狀未動（不包含於差分補丁內）。

## 4. 差分補丁原理

- 本專案所有補丁皆採用 **xdelta3 v3.3.0**（Apache License 2.0）製作為純二進位差分檔（`.xdelta`）。
- 與原版完全相同之檔案不放入壓縮包（僅於 `patch_manifest.json` 記錄 `keep_source` 與 SHA256 核驗）。
- 套用腳本 `tools/apply_patch.py` 會先驗證基底檔案 SHA256，於暫存區重組並驗證輸出 SHA256 後，先備份原始被覆蓋檔案至 `<遊戲目錄>\_zhtw_backup\<game_id>\`，再寫入正式目標，支援隨時透過 `--restore` 完整還原。

## 5. `qa_validator.py` 與工具說明

`tools/` 下另附專案共用之研究／驗證工具（供開發者參考）：
- `apply_patch.py` / `apply_patch.bat`：一鍵套用、驗證與還原工具（僅依賴 Python 3.8+ 標準函式庫 + `tools/bin/xdelta3.exe`）。
- `crx_codec.py`：Circus CRX v2/v3 無損編解碼器（需 Pillow + NumPy）。
- `mes_codec_v23.py`：參數化 Circus MES v2/v3/v4/v5 無損編解碼器。
- `export_glossary_md.py`：由 `glossary/master_glossary.json` 與 `glossary/glossary_notes.md` 產出詞表總覽。
- `qa_validator.py`：多作 QA 結構驗證工具。
