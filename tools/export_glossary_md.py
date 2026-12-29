#!/usr/bin/env python3
"""Read-only generator for `shared/GLOSSARY.md` from single-source JSON glossaries.

Reads:
  - `shared/master_glossary.json`
  - `games/*/glossary_override.json` (auto-discovered)
  - `shared/glossary_notes.md` (contextual exceptions & legal kana whitelist)

Writes ONLY:
  - `shared/GLOSSARY.md` (or `--out` path)

NEVER modifies any `.json` file or game asset.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

SHARED_DIR = Path(__file__).resolve().parent
HUB_ROOT = SHARED_DIR.parent
DEFAULT_MASTER = SHARED_DIR / "master_glossary.json"
DEFAULT_NOTES = SHARED_DIR / "glossary_notes.md"
DEFAULT_OUT = SHARED_DIR / "GLOSSARY.md"


def _esc(val: Any) -> str:
    if val is None:
        return ""
    s = str(val).replace("\r\n", "\\n").replace("\n", "\\n").replace("|", "\\|")
    return s.strip()


def _code(val: Any) -> str:
    s = _esc(val)
    return f"`{s}`" if s else "—"


def _load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _discover_overrides(hub_root: Path) -> Dict[str, Tuple[Path, Dict[str, Any]]]:
    found: Dict[str, Tuple[Path, Dict[str, Any]]] = {}
    pattern = str(hub_root / "games" / "*" / "glossary_override.json")
    for p_str in sorted(glob.glob(pattern)):
        p = Path(p_str)
        data = _load_json(p)
        gid = data.get("game_id") or p.parent.name
        found[gid] = (p, data)
    return found


def _has_char_rule(ov: Dict[str, Any], src: str, dst: str | None = None) -> bool:
    for r in ov.get("opencc_post_overrides", {}).get("char_replacements", []):
        if r.get("from") == src and (dst is None or r.get("to") == dst):
            return True
    return False


def _has_term_rule(ov: Dict[str, Any], src: str, dst: str | None = None) -> bool:
    for r in ov.get("opencc_post_overrides", {}).get("term_replacements", []):
        if r.get("from") == src and (dst is None or r.get("to") == dst):
            return True
    return False


def _extract_matrix_cell(game_id: str, ov: Dict[str, Any] | None, dim: str) -> str:
    """Derive a concise per-game cell strictly from master/override JSON facts."""
    if game_id == "dc2_pc":
        defaults = {
            "senpai": "統一 `學姐`（母層 S3，勿轉 `學姊`）",
            "honorific": "保留 `君`；`〜ちゃん` 以 `小〜` 為主（S5）",
            "meal": "依母層基準（`早/午/晚餐` 為主）",
            "cafeteria": "依母層基準（`食堂` / `餐廳` 視語境）",
            "music_note": "原檔無 `♪` 覆寫（標準字元）",
            "middot": "統一 `·`（U+00B7）",
            "wataru": "標準 `涉`",
            "focus_right": "母層未單獨覆寫",
            "mayuki": "鎖定 `真由紀`",
            "parfait": "語境 `聖代`（作品梗留 `帕露菲`）",
            "aysia_harimao": "鎖定 `艾西亞` / `哈利瑪奧`",
        }
        return defaults.get(dim, "—")

    if ov is None:
        return "*(待 Gate 拍板)*"

    notes = str(ov.get("notes", ""))
    if dim == "senpai":
        if "keep 學長" in notes or "do NOT unify to 前輩" in notes:
            return "保留 **`學長` / `學姐` / `前輩`**（不統一為前輩）"
        if "keep 前輩" in notes:
            if "OG" in notes:
                return "保留 `前輩`（例外：`OG`→`學姐們`）"
            return "統一保留 **`前輩`**（不改 `學姐`）"
        return "繼承母層（`學姐` / `前輩` 依原稿）"

    if dim == "honorific":
        if "keep 醬/君" in notes or "keep 君/醬" in notes:
            return "保留 `醬` / `君`"
        return "繼承母層（保留 `君`，依原稿）"

    if dim == "meal":
        if "do not blindly rewrite existing 早/午/晚餐" in notes or "keep existing 早/午/晚飯" in notes:
            return "保留既有 `早/午/晚飯` 與 `早/午/晚餐`（不互改）"
        if "早飯/午飯/晚飯" in notes:
            return "保留 **`早飯/午飯/晚飯`**"
        return "繼承母層"

    if dim == "cafeteria":
        if "餐廳" in notes and "食堂" in notes:
            if game_id == "dc3_pp":
                return "保留 `食堂`（學食）與 `餐廳`（外食）不互改"
            return "保留 `食堂` 與既有 `餐廳`（`ダイニング`）"
        if "食堂" in notes:
            return "保留 **`食堂`**"
        return "繼承母層"

    if dim == "music_note":
        if _has_char_rule(ov, "♪", "☆"):
            if game_id == "dc3_pp":
                return "劇本 0 次；標題 `DC3PP_4_1231_D1_RCC` → **`跨年在我家☆`**"
            return "`♪` → **`☆`**（CP936 `0xA1EE`，含 `～♪→～☆`）"
        return "無覆寫"

    if dim == "middot":
        if _has_char_rule(ov, "・", "·"):
            return "`・` → **`·`**（CP936 `0xA1A4`）"
        # Check speakers for middot normalization
        sp = ov.get("speakers", [])
        if any("・" in s.get("cn", "") and "·" in s.get("tw", "") for s in sp):
            return "說話者／腳本 `・` → `·`"
        return "繼承母層 `·`"

    if dim == "wataru":
        if _has_char_rule(ov, "渉", "涉"):
            return "`渉` → **`涉`**（覆寫鎖定）"
        return "繼承母層 `涉`"

    if dim == "focus_right":
        if game_id == "dc2_fl":
            return "Phase B 鎖定 `福卡斯萊特` → **`弗卡斯萊特`**"
        if _has_term_rule(ov, "福卡斯萊特", "弗卡斯萊特"):
            return "`福卡斯萊特` → **`弗卡斯萊特`**"
        return "沿用母層／無異譯"

    if dim == "mayuki":
        sp = ov.get("speakers", [])
        if any(s.get("cn") == "真雪" and s.get("tw") == "真由紀" for s in sp):
            return "原 CN `真雪` → **`真由紀`**"
        if any(s.get("jp") == "まゆき" and s.get("tw") == "真由紀" for s in sp):
            return "對齊 **`真由紀`**"
        return "繼承母層 `真由紀`"

    if dim == "parfait":
        if _has_term_rule(ov, "芭菲", "聖代"):
            return "`芭菲` → **`聖代`**（覆寫鎖定）"
        return "繼承母層語境規則"

    if dim == "aysia_harimao":
        has_a = _has_term_rule(ov, "艾西婭", "艾西亞") or _has_term_rule(ov, "艾西娅", "艾西亞")
        has_h = _has_term_rule(ov, "哈利馬奧", "哈利瑪奧") or _has_term_rule(ov, "哈利马奥", "哈利瑪奧")
        if has_a and has_h:
            return "雙重鎖定 `艾西亞` / `哈利瑪奧`"
        return "繼承母層 `艾西亞` / `哈利瑪奧`"

    return "—"


def generate_markdown(
    master_path: Path,
    hub_root: Path,
    notes_path: Path,
) -> str:
    master = _load_json(master_path)
    overrides = _discover_overrides(hub_root)

    # Order D.C.II overrides deterministically, then any D.C.III overrides
    dc2_order = ["dc2_sc", "dc2_fl", "dc2_dm"]
    dc2_ids = [g for g in dc2_order if g in overrides] + [
        g for g in sorted(overrides) if g.startswith("dc2_") and g not in dc2_order
    ]
    dc3_ids = [g for g in sorted(overrides) if g.startswith("dc3_")]

    lines: List[str] = []
    lines.append("# D.C. 系列繁體中文詞表總覽（`GLOSSARY.md`）")
    lines.append("")
    lines.append(
        "> ⚠️ **本檔案由 `shared/export_glossary_md.py` 自動生成，請勿手動編輯詞條；"
        "如需修改請編輯 `shared/master_glossary.json`、`games/<game_id>/glossary_override.json` "
        "或 `shared/glossary_notes.md` 後重跑腳本。**"
    )
    lines.append(f"> - **母詞表版本**：`{master.get('schema_version', 'unknown')}`（基準 `{master.get('meta', {}).get('baseline_version', '')}` / `{master.get('meta', {}).get('baseline_game', '')}`）")
    lines.append(f"> - **已匯入單作覆寫**：{', '.join(f'`{g}`' for g in dc2_ids + dc3_ids) if (dc2_ids or dc3_ids) else '無'}")
    lines.append(f"> - **生成指令**：`python shared/export_glossary_md.py`")
    lines.append("")
    lines.append("---")
    lines.append("")

    # =========================================================================
    # Section 1: Cross-game locked character forms & forbidden residuals
    # =========================================================================
    lines.append("## 一、跨作共通鎖定字形與禁用詞（來源：`shared/master_glossary.json`）")
    lines.append("")

    # 1.1 QA Whitelist
    wl_chars = master.get("qa_whitelist_chars", [])
    wl_terms = master.get("qa_whitelist_terms", [])
    forb_chars = master.get("forbidden_cn_residuals", [])
    lines.append("### 1.1 QA 白名單與簡體殘留禁字總覽")
    lines.append(f"- **QA 允許字形白名單（`qa_whitelist_chars`）**：{', '.join(_code(c) for c in wl_chars)}")
    lines.append(f"- **QA 允許詞彙白名單（`qa_whitelist_terms`）**：{', '.join(_code(t) for t in wl_terms)}")
    lines.append(
        f"- **簡體殘留禁字表（`forbidden_cn_residuals`）**：共 **{len(forb_chars)}** 字"
        f"（前 30 字預覽：{' '.join(_code(c) for c in forb_chars[:30])} …；完整清單請以 `master_glossary.json` 為準）"
    )
    lines.append("")

    # 1.2 OpenCC post char_replacements
    lines.append("### 1.2 OpenCC `s2t` 後置單字鎖定規則（`char_replacements`）")
    lines.append("")
    lines.append("| 規則 ID | 來源字 | 鎖定字 | 例外／說明 |")
    lines.append("| --- | :---: | :---: | --- |")
    for r in master.get("opencc_post_overrides", {}).get("char_replacements", []):
        rid = _code(r.get("rule_id", ""))
        extra_bits = []
        if r.get("note"):
            extra_bits.append(_esc(r["note"]))
        if r.get("exceptions"):
            ex = "、".join(r["exceptions"])
            extra_bits.append(f"例外保留原字（{len(r['exceptions'])}）：{ex}")
        if r.get("exceptions_keep_li"):
            ex = "、".join(r["exceptions_keep_li"][:15])
            more = f" 等共 {len(r['exceptions_keep_li'])} 詞" if len(r["exceptions_keep_li"]) > 15 else ""
            extra_bits.append(f"保留 `里`：{ex}{more}")
        lines.append(f"| {rid} | {_code(r.get('from'))} | {_code(r.get('to'))} | {'；'.join(extra_bits)} |")
    lines.append("")

    # 1.3 OpenCC post term_replacements (grouped compactly)
    term_reps = master.get("opencc_post_overrides", {}).get("term_replacements", [])
    lines.append(f"### 1.3 OpenCC `s2t` 後置詞彙鎖定規則（`term_replacements`，共 {len(term_reps)} 條）")
    lines.append("")
    lines.append("| 規則 ID | 來源詞 | 鎖定詞 | 說明 |")
    lines.append("| --- | --- | --- | --- |")
    for r in term_reps:
        lines.append(
            f"| {_code(r.get('rule_id', ''))} | {_code(r.get('from'))} | {_code(r.get('to'))} | {_esc(r.get('note', ''))} |"
        )
    lines.append("")

    # 1.4 Shenying typos & cn_to_tw_terms
    sy_rules = master.get("shenying_typos", {}).get("text_rules", [])
    lines.append(f"### 1.4 共通錯字與大陸詞轉台灣用語（`shenying_typos` {len(sy_rules)} 條 ＋ `cn_to_tw_terms` {len(master.get('cn_to_tw_terms', []))} 條）")
    lines.append("")
    lines.append("| 來源（CN） | 鎖定繁中（TW） | 狀態 | 說明 |")
    lines.append("| --- | --- | :---: | --- |")
    for r in master.get("cn_to_tw_terms", []):
        lines.append(
            f"| {_code(r.get('cn'))} | {_code(r.get('tw'))} | {_code(r.get('status', ''))} | {_esc(r.get('note', ''))} |"
        )
    lines.append("")
    lines.append("---")
    lines.append("")

    # =========================================================================
    # Section 2: Per-game differences matrix
    # =========================================================================
    lines.append("## 二、各作差異矩陣（嚴禁跨作盲套覆寫）")
    lines.append("")
    matrix_cols: List[Tuple[str, str, Dict[str, Any] | None]] = [("dc2_pc", "`dc2_pc`（母層基準）", None)]
    for gid in dc2_ids:
        matrix_cols.append((gid, f"`{gid}`", overrides[gid][1]))
    if dc3_ids:
        for gid in dc3_ids:
            matrix_cols.append((gid, f"`{gid}`", overrides[gid][1]))
    matrix_cols.append(("dc3_placeholder", "`D.C.III`（預留／待拍板）", None))

    header = "| 維度／項目 | " + " | ".join(label for _, label, _ in matrix_cols) + " |"
    sep = "| --- | " + " | ".join("---" for _ in matrix_cols) + " |"
    lines.append(header)
    lines.append(sep)

    dims = [
        ("senpai", "**`前輩` / `學姐`**"),
        ("honorific", "**`醬` / `君` 稱謂**"),
        ("meal", "**`早午晚飯` / `早午晚餐`**"),
        ("cafeteria", "**`食堂` / `餐廳`**"),
        ("music_note", "**`♪` / `☆` 音符**"),
        ("middot", "**`・` / `·` 間隔號**"),
        ("wataru", "**`渉` → `涉`**"),
        ("focus_right", "**`弗卡斯萊特`**"),
        ("mayuki", "**`真由紀` 統一**"),
        ("parfait", "**`芭菲` → `聖代`**"),
        ("aysia_harimao", "**`艾西亞` / `哈利瑪奧`**"),
    ]
    for dim_key, dim_label in dims:
        cells = [_extract_matrix_cell(gid, ov, dim_key) for gid, _, ov in matrix_cols]
        lines.append(f"| {dim_label} | " + " | ".join(cells) + " |")
    lines.append("")

    # Also list each override file's own summary (notes & extra rules count)
    lines.append("### 2.1 各作 `glossary_override.json` 覆寫摘要")
    lines.append("")
    lines.append("| 作品 | 狀態 | 覆寫檔規則數（字/詞/說話者/專名） | 備註摘要（`notes`） |")
    lines.append("| --- | :---: | :---: | --- |")
    for gid in dc2_ids + dc3_ids:
        _, ov = overrides[gid]
        opo = ov.get("opencc_post_overrides", {})
        c_cnt = len(opo.get("char_replacements", []))
        t_cnt = len(opo.get("term_replacements", []))
        s_cnt = len(ov.get("speakers", []))
        p_cnt = len(ov.get("proper_nouns", []))
        st = ov.get("status", "locked")
        lines.append(f"| `{gid}` | `{st}` | {c_cnt} / {t_cnt} / {s_cnt} / {p_cnt} | {_esc(ov.get('notes', ''))} |")
    if not dc3_ids:
        lines.append("| `dc3_pp`（預留） | `pending` | — | 待 Step 1 詞彙頻次盤點與 Gate 拍板後建立 `games/dc3_pp/glossary_override.json` |")
    else:
        lines.append("| `dc3_wy` / `dc3_dd` / `dc3_r`（預留） | `pending` | — | 待後續波次 Gate 拍板後建立 `glossary_override.json` |")
    lines.append("")
    lines.append("---")
    lines.append("")

    # =========================================================================
    # Section 3: D.C.II Proper Nouns & Speakers + D.C.III Reserved Block
    # =========================================================================
    lines.append("## 三、`D.C.II` 專名與譯名表")
    lines.append("")

    # 3.1 Proper nouns (master + dc2_* overrides)
    lines.append("### 3.1 `D.C.II` 專有名詞表（角色、地名、組織、道具）")
    lines.append("")
    lines.append("| 日文原文（JP） | 簡中來源（CN） | 繁中鎖定（TW） | 分類 | 來源／覆寫作 | 備註 |")
    lines.append("| --- | --- | --- | :---: | :---: | --- |")

    seen_pn: set[Tuple[str, str, str]] = set()
    for pn in master.get("proper_nouns", []):
        key = (pn.get("jp", ""), pn.get("cn", ""), pn.get("tw", ""))
        seen_pn.add(key)
        lines.append(
            f"| {_code(pn.get('jp'))} | {_code(pn.get('cn'))} | **{_esc(pn.get('tw'))}** | "
            f"{_code(pn.get('category', ''))} | `master` | {_esc(pn.get('note', ''))} |"
        )
    for gid in dc2_ids:
        _, ov = overrides[gid]
        for pn in ov.get("proper_nouns", []):
            key = (pn.get("jp", ""), pn.get("cn", ""), pn.get("tw", ""))
            if key in seen_pn:
                continue
            seen_pn.add(key)
            lines.append(
                f"| {_code(pn.get('jp'))} | {_code(pn.get('cn'))} | **{_esc(pn.get('tw'))}** | "
                f"{_code(pn.get('category', 'override'))} | `{gid}` | {_esc(pn.get('note', ''))} |"
            )
    lines.append("")

    # 3.2 Speakers (master + dc2_* overrides)
    lines.append("### 3.2 `D.C.II` 說話者譯名表（母層 ＋ 各作擴充）")
    lines.append("")
    lines.append("| 日文（JP） | 簡中（CN） | 繁中鎖定（TW） | 來源 | 備註 |")
    lines.append("| --- | --- | --- | :---: | --- |")

    seen_sp: set[Tuple[str, str, str]] = set()
    for sp in master.get("speakers", []):
        key = (sp.get("jp", ""), sp.get("cn", ""), sp.get("tw", ""))
        seen_sp.add(key)
        lines.append(
            f"| {_code(sp.get('jp'))} | {_code(sp.get('cn'))} | **{_esc(sp.get('tw'))}** | "
            f"`master` | {_esc(sp.get('note', ''))} |"
        )
    for gid in dc2_ids:
        _, ov = overrides[gid]
        for sp in ov.get("speakers", []):
            key = (sp.get("jp", ""), sp.get("cn", ""), sp.get("tw", ""))
            if key in seen_sp:
                continue
            seen_sp.add(key)
            lines.append(
                f"| {_code(sp.get('jp'))} | {_code(sp.get('cn'))} | **{_esc(sp.get('tw'))}** | "
                f"`{gid}` | {_esc(sp.get('note', ''))} |"
            )
    lines.append("")

    # 3.3 D.C.III Reserved Block
    lines.append("## 四、`D.C.III` 專名與譯名表（預留區塊）")
    lines.append("")
    if dc3_ids:
        lines.append("| 日文原文（JP） | 簡中來源（CN） | 繁中鎖定（TW） | 類型 | 來源作 | 備註 |")
        lines.append("| --- | --- | --- | :---: | :---: | --- |")
        for gid in dc3_ids:
            _, ov = overrides[gid]
            for pn in ov.get("proper_nouns", []):
                lines.append(
                    f"| {_code(pn.get('jp'))} | {_code(pn.get('cn'))} | **{_esc(pn.get('tw'))}** | "
                    f"`proper_noun` | `{gid}` | {_esc(pn.get('note', ''))} |"
                )
            for sp in ov.get("speakers", []):
                lines.append(
                    f"| {_code(sp.get('jp'))} | {_code(sp.get('cn'))} | **{_esc(sp.get('tw'))}** | "
                    f"`speaker` | `{gid}` | {_esc(sp.get('note', ''))} |"
                )
    else:
        lines.append(
            "> *(預留區塊：`D.C.III` 系列尚未建立 `games/dc3_*/glossary_override.json`。待 `dc3_pp` Gate 拍板並寫入 `glossary_override.json` 後，重跑 `shared/export_glossary_md.py` 即自動匯入此區。)*"
        )
        lines.append("")
        lines.append("| 日文原文（JP） | 簡中來源（CN） | 繁中鎖定（TW） | 類型 | 來源作 | 備註 |")
        lines.append("| --- | --- | --- | :---: | :---: | --- |")
        lines.append("| *(待填入)* | *(待填入)* | *(待填入)* | — | `dc3_pp` | 見 `games/dc3_pp/glossary_review.md` |")
    lines.append("")
    lines.append("---")
    lines.append("")

    # =========================================================================
    # Section 5: Auto-included glossary_notes.md
    # =========================================================================
    lines.append("## 五、語境例外與合法假名白名單（自動併入 `shared/glossary_notes.md`）")
    lines.append("")
    if notes_path.exists():
        notes_raw = notes_path.read_text(encoding="utf-8").strip()
        # Demote heading levels by 2 so they nest cleanly under Section 五
        for ln in notes_raw.splitlines():
            if ln.startswith("# "):
                continue  # skip top H1 title of glossary_notes.md
            elif ln.startswith("## "):
                lines.append("### " + ln[3:])
            elif ln.startswith("### "):
                lines.append("#### " + ln[4:])
            else:
                lines.append(ln)
    else:
        lines.append("> *(尚未建立 `shared/glossary_notes.md`)*")
    lines.append("")

    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Auto-generate shared/GLOSSARY.md from master + per-game JSON glossaries.")
    ap.add_argument("--master", type=Path, default=DEFAULT_MASTER)
    ap.add_argument("--notes", type=Path, default=DEFAULT_NOTES)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    md = generate_markdown(args.master, HUB_ROOT, args.notes)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(md, encoding="utf-8")
    print(f"[OK] Generated {args.out} ({len(md):,} chars, {md.count(chr(10)) + 1} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
