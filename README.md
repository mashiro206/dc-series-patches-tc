# D.C. 系列繁體中文補丁合集（D.C. Series Traditional Chinese Patches）

《D.C.II》／《D.C.III》系列 **8 部曲繁體中文化二進位差分補丁**（`xdelta3`）。  
本儲存庫僅收錄**安裝工具、統一詞表、技術文件與逐檔雜湊清單**；**不包含且不散佈任何遊戲本體、原版影片（`.mpg`）、原畫或商業字型檔**。

> [!NOTE]
> - 部份作品含 **18+ / NSFW** 內容，請自行斟酌下載。
> - **補丁類型說明**：本合集屬於 **`SC→TC` 校訂＋補翻**（在既有簡中翻譯基礎上全量繁轉、統一跨作詞表、去翻譯腔潤飾、撤除舊外掛 DLL、補翻漏譯章節與選單、並重繪系統 UI 與簡介卡為原版圓體風格）。
> - 所有壓縮包皆採 **100% `.xdelta` 純二進位差分格式**並**隨附免裝 Python 之 Windows 一鍵安裝器**（`apply_patch.bat` ＋ `apply_patch.ps1` ＋ `xdelta3.exe`），解壓雙擊即可套用並支援一鍵還原。
> - **啟動方式**：`D.C.II P.C.`–`D.C.III P.P.`（5 作）請使用 **Locale Emulator（`zh-CN`）** 啟動；**`D.C.III D.D.`、`D.C.III W.Y.` 與 `D.C.III R` 皆可免 Locale Emulator 直接啟動**。
> - **English Summary**: Unofficial Traditional Chinese (zh-TW) `xdelta3` binary-diff patches for 8 *Da Capo* (*D.C.II* / *D.C.III*) visual novels. Zero copyrighted game files, videos, artwork, or commercial fonts are distributed. Each release archive includes a Python-free Windows installer (`apply_patch.bat`).

---

## 📑 目錄 / Table of Contents

- [🔧 補丁列表 / Patches (`SC → TC` 校訂＋補翻)](#patches)
  - [D.C.II Plus Communication（`dc2-pc-v1.0`）](https://github.com/mashiro206/dc-series-patches-tc/releases/tag/dc2-pc-v1.0)
  - [D.C.II Spring Celebration（`dc2-sc-v1.0`）](https://github.com/mashiro206/dc-series-patches-tc/releases/tag/dc2-sc-v1.0)
  - [D.C.II Fall in Love（`dc2-fl-v1.0`）](https://github.com/mashiro206/dc-series-patches-tc/releases/tag/dc2-fl-v1.0)
  - [D.C.II Dearest Marriage（`dc2-dm-v1.0`）](https://github.com/mashiro206/dc-series-patches-tc/releases/tag/dc2-dm-v1.0)
  - [D.C.III Platinum Partner（`dc3-pp-v1.0`）](https://github.com/mashiro206/dc-series-patches-tc/releases/tag/dc3-pp-v1.0)
  - [D.C.III Dream Days（`dc3-dd-v1.0`）](https://github.com/mashiro206/dc-series-patches-tc/releases/tag/dc3-dd-v1.0)
  - [D.C.III With You（`dc3-wy-v1.0`）](https://github.com/mashiro206/dc-series-patches-tc/releases/tag/dc3-wy-v1.0)
  - [D.C.III R ~X-rated~（`dc3-r-v1.0`）](https://github.com/mashiro206/dc-series-patches-tc/releases/tag/dc3-r-v1.0)
- [🛠 安裝與還原教學（免裝 Python）](#install)
- [🔐 核心基底檔案 SHA256 核驗表](#sha256)
- [❓ 常見問題 / FAQ](#faq)
- [🙏 致謝詞表與文件 / Credits & Docs](#credits)
- [⚠️ 免責聲明與授權 / Disclaimer](#disclaimer)

---

<a id="patches"></a>
## 🔧 補丁列表 / Patches (`SC → TC` 校訂＋補翻)

點擊下方 **⬇ 直接下載** 立即取得補丁壓縮包。

| 遊戲名稱（VNDB） | 引擎 / 解析度 | 基底版本需求 | 下載 |
| :--- | :---: | :---: | :---: |
| **D.C.II Plus Communication**<br>([VNDB](https://vndb.org/v266)) | PC<br>`Circus DDRAW / MES v1`<br>`800×600` | 2008 神櫻簡中版<br>(`D.C.II cn`) | [⬇ 直接下載](https://github.com/mashiro206/dc-series-patches-tc/releases/download/dc2-pc-v1.0/dc2_pc_zhtw_v1.0.zip) |
| **D.C.II Spring Celebration**<br>([VNDB](https://vndb.org/v384)) | PC<br>`Circus DDRAW / MES v1`<br>`800×600` | 乾淨 JP 原版<br>(`DC2SC jp`) | [⬇ 直接下載](https://github.com/mashiro206/dc-series-patches-tc/releases/download/dc2-sc-v1.0/dc2_sc_zhtw_v1.0.zip) |
| **D.C.II Fall in Love**<br>([VNDB](https://vndb.org/v2932)) | PC<br>`Circus DDRAW / MES v1`<br>`800×600` | 乾淨 JP 原版<br>(`DC2FL jp`) | [⬇ 直接下載](https://github.com/mashiro206/dc-series-patches-tc/releases/download/dc2-fl-v1.0/dc2_fl_zhtw_v1.0.zip) |
| **D.C.II Dearest Marriage**<br>([VNDB](https://vndb.org/v16261)) | PC<br>`Circus DDRAW / MES v2`<br>`1024×576` | 乾淨 JP 原版<br>(`DC2DM jp`) | [⬇ 直接下載](https://github.com/mashiro206/dc-series-patches-tc/releases/download/dc2-dm-v1.0/dc2_dm_zhtw_v1.0.zip) |
| **D.C.III Platinum Partner**<br>([VNDB](https://vndb.org/v13105)) | PC<br>`Circus DDRAW / MES v3`<br>`1024×576` | 乾淨 JP 原版<br>(`DC3PP jp`) | [⬇ 直接下載](https://github.com/mashiro206/dc-series-patches-tc/releases/download/dc3-pp-v1.0/dc3_pp_zhtw_v1.0.zip) |
| **D.C.III Dream Days**<br>([VNDB](https://vndb.org/v21192)) | PC<br>`Circus D3D9 / MES v5`<br>`1024×576` | 乾淨 JP 原版<br>(`DC3DD jp`) | [⬇ 直接下載](https://github.com/mashiro206/dc-series-patches-tc/releases/download/dc3-dd-v1.0/dc3_dd_zhtw_v1.0.zip) |
| **D.C.III With You**<br>([VNDB](https://vndb.org/v17743)) | PC<br>`Circus D3D9 / MES v4`<br>`1024×576` | 乾淨 JP 原版<br>(`DC3WY jp`) | [⬇ 直接下載](https://github.com/mashiro206/dc-series-patches-tc/releases/download/dc3-wy-v1.0/dc3_wy_zhtw_v1.0.zip) |
| **D.C.III R ~X-rated~**<br>([VNDB](https://vndb.org/v6438)) | PC<br>`Unity 5.5.0f3 / UTF-8`<br>`1024×576` | MangaGamer Unity 版<br>＋2023 簡中基底 (`DC3R cn`) | [⬇ 直接下載](https://github.com/mashiro206/dc-series-patches-tc/releases/download/dc3-r-v1.0/dc3_r_zhtw_v1.0.zip) |

---

<a id="install"></a>
## 🛠 安裝與還原教學（免裝 Python）

### 方法 A：Windows 一鍵雙擊安裝（推薦，免裝 Python）
1. 下載對應作品之 `<game_id>_zhtw_v1.0.zip` 並完整解壓縮到任意資料夾。
2. 建議先**複製一份乾淨遊戲副本**，再雙擊解壓出的 **`apply_patch.bat`**（內建呼叫 Windows 10/11 PowerShell 腳本 `apply_patch.ps1` 與 `xdelta3.exe`）。
3. 依畫面提示選擇操作（支援**直接拖曳含空白或中日文之遊戲資料夾**）：
   - `[1]` 套用繁體中文化補丁（自動檢查基底 SHA256、備份原檔至 `_zhtw_backup\<game_id>\`、套用差分並驗證輸出 SHA256）
   - `[2]` 僅驗證基底檔案 SHA256（唯讀測試，不寫入任何檔案）
   - `[3]` 還原上次套用前之原版備份
4. **（僅限 Circus 7 作 `dc2_pc`–`dc3_wy`）**：
   - 預設字型為 `MsyhCHT`（Microsoft YaHei CHT，Bold 700），亦可在遊戲內按 `F6` 改選任意系統繁中字型。
   - `dc2_pc`–`dc3_pp` 請使用 **Locale Emulator（`zh-CN`）** 啟動；**`D.C.III D.D.`、`D.C.III W.Y.` 與 `D.C.III R` 皆可免 Locale Emulator 直接啟動**。

### 遊戲內快捷鍵（QoL）
- **7 款 Win32 作品（`dc2_pc`–`dc3_wy`）**：視窗標題列右鍵選單或快捷鍵 **`F5`**（切換僅快轉已讀／全文快轉）、**`F6`**（開啟字型選擇視窗）、**`F7`**（即時切換粗體／標準），設定存於 `*_tc.ini`（絕不動原存檔）。
- **`D.C.III R ~X-rated~`（Unity）**：**`F10`**（切換僅快轉已讀／全文快轉）、**`F11`**（即時循環切換 4 套預烘焙繁中字型：`MsyhCHT` / `MS Gothic` / `Microsoft JhengHei` / `源泉圓體`）、**`F12`**（即時切換標準／粗體／加粗字重），設定存於 `dc3r_tc.ini`。
- **免 LE 啟動**：`D.C.III D.D.`、`D.C.III W.Y.` 與 `D.C.III R` 皆可直接執行主程式（免 Locale Emulator）。

### 方法 B：命令列進階用法（PowerShell / Python 雙軌）
```powershell
# PowerShell（免 Python）：唯讀驗證 / 套用 / 還原
.\apply_patch.bat -Game dc2_fl -GameDir "D:\Games\DC2FL" -DryRun
.\apply_patch.bat -Game dc2_fl -GameDir "D:\Games\DC2FL"
.\apply_patch.bat -Game dc2_fl -GameDir "D:\Games\DC2FL" -Restore

# Python 3.8+（跨平台／開發者）：
python tools/apply_patch.py --game dc2_fl --game-dir "D:\Games\DC2FL" --patch-zip "dc2_fl_zhtw_v1.0.zip" --dry-run
python tools/apply_patch.py --game dc2_fl --game-dir "D:\Games\DC2FL" --patch-zip "dc2_fl_zhtw_v1.0.zip"
python tools/apply_patch.py --game dc2_fl --game-dir "D:\Games\DC2FL" --restore
```

---

<a id="sha256"></a>
## 🔐 核心基底檔案 SHA256 核驗表

<details>
<summary>點擊展開 8 作核心執行檔／封包基底與預期輸出 SHA256 核驗值（完整逐檔清單見 <code>manifests/</code>）</summary>

| 作品 | 核心基底檔 | 基底 SHA256 | 補丁目標檔 | 預期輸出 SHA256 |
| --- | --- | --- | --- | --- |
| `dc2_pc` | `dc2pc-cn.EXE` (`1,200,128 B`) | `192fc488a1b944ff927d3489561d657ff2d0fd7e1572c82de6809e9815d39dc7` | 同左 (`1,216,512 B`) | `8d69853c15fc7660dd55acd53700cdc0b0729d120d0186d8c9d70fc1f2c6c5ed` |
| `dc2_pc` | `AdvData/GRP/SYSTEM/logo.crx` | `0d059836c4f902de632a10b0c0dc28b048134f8235df288bca4289d2ebd731f0` | 同左 (`18,916 B`) | `505c899c9a00377458ff312781806210541a72091597be89e3588bd14ee887fb` |
| `dc2_sc` | `DC2SC.exe` (`490,496 B`) | `dd59096cc7348ffe11778d7599eb005ed42f3cb557f7be7e16c44a02c531254b` | `dc2sc_CHS.exe` (`466,944 B`) | `87d31cbc0068358b19bba084b8758bb4a28e40976cc536ca51a4b5cd0703ee5c` |
| `dc2_fl` | `DC2FL.exe` (`1,395,200 B`) | `3adf5db19bdc67cb8c90e666572ba53538462d8ef461a29dddaa46671f1867f2` | `DC2FL_chs.EXE` (`1,415,680 B`) | `904d433d662d39bc08a8e437b8c1cdf46d478b940e2a6d6db7411d7ca9e20afd` |
| `dc2_dm` | `DC2DM.EXE` (`1,009,152 B`) | `c3de2a20a35e0c9f26882226f34a1aa965d1dd6b6bb65a12bbaabe70f6f60d7d` | `DC2DM_chs.EXE` (`1,029,632 B`) | `0fa72254c5373a25240e633ec120ae1d9ce0383bf1c990c1f15d20807a3ace48` |
| `dc3_pp` | `DC3PP.exe` (`659,456 B`) | `f2621f02a1fe4b5321e41d8b9e0688b521c729d818d96e358d95e9d8e683197b` | `DC3PP_chs.EXE` (`679,936 B`) | `a95af5114b1a728543b10d331daa47297af1796a02a2d54790cae1077fd75532` |
| `dc3_dd` | `DC3DD.EXE` (`809,472 B`) | `5bac3960fda5fb6aa229f411e1acc979b8f94583712946d150dc7029144448d8` | `DC3DD_chs.exe` (`829,952 B`) | `70f611b09767038a502c3204c78bfe0956c441a929848659825ddd67073cec4e` |
| `dc3_wy` | `DC3WY.exe` (`784,384 B`) | `a739d70e63ca9d3cd3221c556a793bda76535c3de1a171fef78efd347bb93782` | `DC3WY.exe` (`804,864 B`) | `c16d570da603d6def1d23d6ac75b4d81991c9a5a799f257c68f6af0c233dc38f` |
| `dc3_r` | `DC3_Data/globalgamemanagers` | `8b0a36dcf3a656516897dfe2385d1facb5ea274e4b26b16e583cc45576946cd1` | 同左 (`41,508 B`) | `df52a76247faa3a0ebeaae9b092e1860c56462660bee736fdc0ee7d1ff9a7762` |
| `dc3_r` | `DC3_Data/sharedassets0.assets` | `a2d1c315765cf263488d509502724d3ea3f15609a4889d75484fc8af50e5a9be` | 同左 (`42,629,476 B`) | `13af00ef80cf53a108415b245a6014f58d221a4b4bf292356422db276580eea6` |
| `dc3_r` | `DC3_Data/Managed/Assembly-CSharp.dll` | `19bd91ed62f22e2c95dd3ffa944a9d97a76ef22a7b9e222503cfdc3225795c31` | 同左 (`265,728 B`) | `94a4698717c73dcc0580e476fcff1ee8e486d45cf0d92e36b49ed59b5df76a56` |
| `dc3_r` | `DC3_Data/StreamingAssets/bg1` | `ca405546071387ae6fc1253fb450a7ac57bd842d5349a68b373752b3b5ce7937` | 同左 (`7,381,217 B`) | `ca295a4e3a03272f719c0700b1590b45edb849bbd8961bda27a960fdf31e863a` |
| `dc3_r` | `DC3_Data/StreamingAssets/script0` | `202a0118320a1482de084790f611c394ea29b92323272552971a4effe68b9f6d` | 同左 (`7,094,159 B`) | `dd286db7ed711db15ba33cef2e92d23b5b80aeb5277b7d356ee54c972511cb88` |
| `dc3_r` | `DC3_Data/StreamingAssets/system0` | `f0ae1e3f67faf9dcf7e96b240df15dd7b5a6d40d4743cc7a5aa2a6847e740f91` | 同左 (`173,087,395 B`) | `f719035854568e66a1794c5f7e90741c1440d36fc485a5e69b69c896858bcaf4` |

| 補丁壓縮包 | 大小 | 壓縮包 SHA256 |
| --- | :---: | --- |
| `dc2_pc_zhtw_v1.0.zip` | `7.37 MiB` | `bd87b14a60c3b173f2b3f3665802beca7a9445fdf4e8d8d067729f0e7df80594` |
| `dc2_sc_zhtw_v1.0.zip` | `7.89 MiB` | `ca09b4125ce8371ba10944b4ee7f60dec6754548321547d0eafebcd0f19072b0` |
| `dc2_fl_zhtw_v1.0.zip` | `14.39 MiB` | `723de8ccba1976f62cf60571844825c6bccfb307d9bd39b8459fe105133642c0` |
| `dc2_dm_zhtw_v1.0.zip` | `3.25 MiB` | `e10e2fdb7c821fbbbf9d78c903700740e2ab78e6881c6ea68d368b85358efc14` |
| `dc3_pp_zhtw_v1.0.zip` | `11.11 MiB` | `d9812289dbfea4b4e12d842534fb981b81eb8bbfba2979eb8bf8515e95125bb2` |
| `dc3_dd_zhtw_v1.0.zip` | `11.41 MiB` | `7c18f25879e990dbfed8c85f88c68b4596cbfdcec851be580e43fae02a08138b` |
| `dc3_wy_zhtw_v1.0.zip` | `13.69 MiB` | `39ca225273a73665e87edbd7744ab223f0b8076687a1a8d6fe3ecf0a029f9fca` |
| `dc3_r_zhtw_v1.0.zip` | `96.89 MiB` | `869d3d62ca21bf9c196d695529c89572c48f934c5731d446a262e60b86f2a740` |

</details>

---

<a id="faq"></a>
## ❓ 常見問題 / FAQ

- **Q1：顯示「基底 SHA256 不符」怎麼辦？**  
  表示遊戲目錄版本與製作差分所用之基底不同（例如已裝過其他漢化補丁）。請確認為乾淨原版（`dc2_pc` 為 2008 神櫻簡中版 `D.C.II cn`、`dc3_r` 為 `DC3R cn`）後再試；詳細雜湊請見 `manifests/<game_id>.json`。
- **Q2：為什麼 `dc3_r` 需要 `DC3R cn` 而非 `DC3RX.exe` 日文版？**  
  `dc3_r` 採用 Unity 5.5.0f3 引擎，與日文 PC 光碟版（Circus DDRAW `DC3RX.exe`）結構完全不同，因此以 MangaGamer Unity 版＋2023 簡中補丁為差分基底；`StreamingAssets/subtitles` 維持原狀未動。
- **Q3：Circus 7 作執行後出現方框、亂碼或字體過細？**  
  請確認已使用 **Locale Emulator (`zh-CN`)** 啟動修補後 EXE，且系統已安裝相容的 `MsyhCHT` 字型。
- **Q4：套用補丁會覆蓋存檔嗎？**  
  不會。安裝器僅處理清單內指定檔案，絕不碰觸存檔資料夾或 `%APPDATA%\Mangagamer\DaCapo3R\`。

---

<a id="credits"></a>
## 🙏 致謝、詞表與技術文件

- **[CREDITS.md](CREDITS.md)** — 原作開發商 **CIRCUS**、**MangaGamer**、各作原始簡中漢化組／作者、開源字型（`GenSenRounded2 TW`、`jf-openhuninn 2.1`、`Noto Sans TC` SIL OFL 1.1）與開源工具完整署名。
- **[docs/GLOSSARY.md](docs/GLOSSARY.md)** — 全系列統一繁體中文詞表、專名與語境白名單總覽。
- **[docs/TECHNICAL_NOTES.md](docs/TECHNICAL_NOTES.md)** — 各作引擎世代、QoL A+B、可攜式 `DataDir` 與差分架構說明。
- **[tools/](tools/)** — `apply_patch.bat`／`apply_patch.ps1`（免 Python）、`apply_patch.py`（跨平台）、`crx_codec.py`、`mes_codec_v23.py`、`qa_validator.py` 與 `xdelta3.exe`（Apache 2.0，見 [XDELTA3_NOTICE.md](tools/bin/XDELTA3_NOTICE.md)）。

---

<a id="disclaimer"></a>
## ⚠️ 免責聲明與授權 / Disclaimer

- 本專案為非商業性質之愛好者非官方補丁，所有遊戲版權歸 **CIRCUS** 與 **MangaGamer** 等原權利方所有。**請支持正版遊戲**。
- 若權利方認為本專案侵害權益，請透過 Issue 聯繫移除。
- 本儲存庫內原創工具腳本、詞表與文件採用 [MIT License](LICENSE)；第三方工具 `xdelta3.exe` 採用 Apache License 2.0。
