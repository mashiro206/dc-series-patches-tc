#!/usr/bin/env python3
"""Multi-game QA Validator for `dc-series-zhtw`.

Extends `<dc2_pc_baseline>/qa/qa_validator.py` with:
  1. `--game-config <game_config.json>` and `--expected-magic <hex>` support so each game
     validates against its own native magic bytes (e.g. `69 3b` for `dc2_sc`, `69 57` for `dc2_pc`)
     instead of hardcoded `69 57` — eliminating false-positive `magic_mismatch` in `--baseline` mode!
  2. Generalized `0x44 <ascii_label>\\0 0x4D` choice parsing (supports `01_01..04_03` in `drm_0214_b2_anz.mes`).
  3. Reads `textbox_layout.max_line_width`, `max_lines`, `qa.mod_rate_warn_threshold`, and
     `script_profile.magic_bytes` automatically when `--game-config` is provided.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

_DC2PC_QA = ""  # Optional local override for dc2_pc baseline QA module
if _DC2PC_QA not in sys.path:
    sys.path.insert(0, _DC2PC_QA)

import mes_parser as _mp  # noqa: E402
import qa_validator as _qv  # noqa: E402

_LABEL_44_RE = re.compile(rb"^[A-Za-z0-9_]{1,16}$")


def _patch_mes_parser_4d() -> None:
    """Extend `mes_parser._is_plausible_shifted_choice` so corrupted CN `0x4D` choices
    (like `drm_0214_b2_anz.mes` `0x44 <01_01..04_03>\\0 0x4D` mojibake) still strip cleanly
    from the structural bytecode skeleton instead of triggering false skeleton mismatches.
    """
    orig_plaus = getattr(_mp, "_is_plausible_shifted_choice", None)
    if orig_plaus is None:
        return

    def _plaus_ext(raw: bytes, encoding: str = "cp936") -> bool:
        if orig_plaus(raw, encoding):
            return True
        # Also accept Circus shifted choice strings starting with shifted `○` (SJIS `0x819B` -> `0x61 0x7B`)
        if len(raw) >= 4 and raw[:2] == b"\x61\x7b":
            return True
        return False

    _mp._is_plausible_shifted_choice = _plaus_ext


def _normalize_magic_set(magics) -> set[str]:
    out = set()
    for m in magics or []:
        toks = str(m).strip().lower().split()
        if toks:
            out.add(" ".join(f"{int(t, 16):02x}" for t in toks))
    return out


def _validate_mes_v23(args, cfg: dict) -> int:
    """Strict structural & text QA validator for Circus MES v2/v3 binaries via `shared/mes_codec_v23.py`."""
    import unicodedata
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from mes_codec_v23 import MES_PROFILES, parse_mes_v23

    game_id = cfg["game_id"]
    profile = MES_PROFILES[game_id]
    max_lw = (args.max_line_width if args.max_line_width is not None else int(cfg.get("textbox_layout", {}).get("max_line_width", 24)) * 2)
    max_lines = (args.max_lines if args.max_lines is not None else int(cfg.get("textbox_layout", {}).get("max_lines", 3)))
    jp_dir = args.jp_dir or os.path.join(cfg["paths"]["source_jp_dir"], cfg["paths"]["mes_subpath_jp"])

    mes_files: list[str] = []
    for t in args.targets:
        if os.path.isdir(t):
            for r, _, fs in os.walk(t):
                for f in sorted(fs):
                    if f.lower().endswith(".mes"):
                        mes_files.append(os.path.join(r, f))
        elif os.path.isfile(t) and t.lower().endswith(".mes"):
            mes_files.append(t)

    critical = 0
    errors = 0
    warnings = 0
    findings: list[dict] = []
    total_entries = 0

    _D3D9_TAG_RE = re.compile(r"@[a-zA-Z]+\d*")
    _RUBY_RE = re.compile(r"｛[^｛｝／]*／([^｛｝]*)｝")

    def eaw(s: str) -> int:
        if profile.mes_version in ("mes_v4", "mes_v5"):
            s = _D3D9_TAG_RE.sub("", s)
        s = _RUBY_RE.sub(r"\1", s)
        return sum(2 if unicodedata.east_asian_width(c) in ("F", "W") else 1 for c in s)

    for fp in mes_files:
        fn = os.path.basename(fp)
        raw_tw = open(fp, "rb").read()
        try:
            p_tw = parse_mes_v23(raw_tw, profile, encoding=args.encoding)
        except Exception as exc:
            critical += 1
            findings.append({"severity": "CRITICAL", "file": fn, "code": "parse_error", "msg": str(exc)})
            continue

        total_entries += len(p_tw.entries)

        # Structural parity vs JP original
        jp_fp = os.path.join(jp_dir, fn) if jp_dir else None
        if jp_fp and os.path.isfile(jp_fp):
            p_jp = parse_mes_v23(open(jp_fp, "rb").read(), profile, encoding="cp932")
            if p_tw.count != p_jp.count:
                critical += 1
                findings.append({"severity": "CRITICAL", "file": fn, "code": "offset_count_mismatch", "msg": f"tw={p_tw.count} vs jp={p_jp.count}"})
            if [(o >> 31) for o in p_tw.raw_offsets] != [(o >> 31) for o in p_jp.raw_offsets]:
                critical += 1
                findings.append({"severity": "CRITICAL", "file": fn, "code": "bit31_flag_mismatch", "msg": "bit-31 flags differ from JP"})
            if p_tw.line_table != p_jp.line_table:
                critical += 1
                findings.append({"severity": "CRITICAL", "file": fn, "code": "line_table_mismatch", "msg": "u16 line_table differs from JP"})
            v_tw = [e.text for e in p_tw.entries if e.kind == "voice"]
            v_jp = [e.text for e in p_jp.entries if e.kind == "voice"]
            if v_tw != v_jp:
                critical += 1
                findings.append({"severity": "CRITICAL", "file": fn, "code": "voice_mismatch", "msg": f"voice tags differ ({len(v_tw)} vs {len(v_jp)})"})

        # Per-entry checks
        for e in p_tw.entries:
            if e.kind == "voice":
                continue
            if e.shifted and " " in e.text:
                critical += 1
                findings.append({"severity": "CRITICAL", "file": fn, "entry": e.entry_id, "code": "ascii_space_in_shifted", "msg": repr(e.text)})
            if e.kind == "dialogue":
                lines = e.text.split("\n")
                if len(lines) > max_lines:
                    errors += 1
                    findings.append({"severity": "ERROR", "file": fn, "entry": e.entry_id, "code": "too_many_lines", "msg": f"{len(lines)} > {max_lines}"})
                for ln in lines:
                    w = eaw(ln)
                    if w > max_lw:
                        errors += 1
                        findings.append({"severity": "ERROR", "file": fn, "entry": e.entry_id, "code": "line_overflow", "msg": f"{w} hw > {max_lw} hw: {ln!r}"})

    summary = {
        "game_id": game_id,
        "mes_version": profile.mes_version,
        "files_checked": len(mes_files),
        "total_entries": total_entries,
        "critical": critical,
        "errors": errors,
        "warnings": warnings,
        "findings": findings,
    }
    if args.json_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.json_out)), exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
    if not args.quiet:
        print(f"[QA {profile.mes_version}] files={len(mes_files)} entries={total_entries:,} | CRITICAL={critical} ERROR={errors} WARN={warnings}")
        for fnd in findings[:20]:
            print(" ", fnd)
    if args.strict and (critical > 0 or errors > 0):
        return 1
    return 1 if critical > 0 else 0


def main(argv=None) -> int:
    _patch_mes_parser_4d()

    ap = argparse.ArgumentParser(description="Multi-game strict QA validator for dc-series-zhtw")
    ap.add_argument("targets", nargs="+", help="Target JSON/JSONL or .mes file(s)/directory(ies).")
    ap.add_argument("--game-config", default=None, help="Path to games/<game_id>/game_config.json")
    ap.add_argument("--expected-magic", action="append", default=None, help="Allowed magic hex e.g. '69 3b' (repeatable)")
    ap.add_argument("--mode", choices=["auto", "json", "mes"], default="auto")
    ap.add_argument("--cn", default=None)
    ap.add_argument("--jp", default=None)
    ap.add_argument("--cn-dir", default=None)
    ap.add_argument("--jp-dir", default=None)
    ap.add_argument("--glossary", default=None)
    ap.add_argument("--encoding", default="cp936")
    ap.add_argument("--max-line-width", type=int, default=None, help="Halfwidth units (overrides game_config)")
    ap.add_argument("--max-lines", type=int, default=None)
    ap.add_argument("--max-growth", type=int, default=4)
    ap.add_argument("--max-mod-rate", type=float, default=None, help="Percent (e.g. 45.0)")
    ap.add_argument("--baseline", action="store_true")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--md-out", default=None)
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    allowed_magics = _normalize_magic_set(args.expected_magic)
    max_lw = args.max_line_width
    max_lines = args.max_lines
    max_mod_rate = args.max_mod_rate

    if args.game_config:
        cfg = json.load(open(args.game_config, "r", encoding="utf-8"))
        mes_ver = cfg.get("script_profile", {}).get("mes_version", "mes_v1")
        if mes_ver in ("mes_v2", "mes_v3", "mes_v4", "mes_v5") and args.mode in ("auto", "mes"):
            return _validate_mes_v23(args, cfg)
        if not allowed_magics:
            allowed_magics = _normalize_magic_set(cfg.get("script_profile", {}).get("magic_bytes"))
        if max_lw is None and cfg.get("textbox_layout", {}).get("max_line_width"):
            max_lw = int(cfg["textbox_layout"]["max_line_width"]) * 2
        if max_lines is None and cfg.get("textbox_layout", {}).get("max_lines"):
            max_lines = int(cfg["textbox_layout"]["max_lines"])
        if max_mod_rate is None and cfg.get("qa", {}).get("mod_rate_warn_threshold") is not None:
            max_mod_rate = float(cfg["qa"]["mod_rate_warn_threshold"]) * 100.0

    if max_lw is None:
        max_lw = 50
    if max_lines is None:
        max_lines = 3
    if max_mod_rate is None:
        max_mod_rate = 45.0

    # Delegate to base qa_validator, then filter false-positive hardcoded 69 57 magic_mismatch when allowed_magics matches!
    base_argv = list(args.targets) + [
        "--mode", args.mode,
        "--encoding", args.encoding,
        "--max-line-width", str(max_lw),
        "--max-lines", str(max_lines),
        "--max-growth", str(args.max_growth),
        "--max-mod-rate", str(max_mod_rate),
    ]
    if args.cn:
        base_argv += ["--cn", args.cn]
    if args.jp:
        base_argv += ["--jp", args.jp]
    if args.cn_dir:
        base_argv += ["--cn-dir", args.cn_dir]
    if args.jp_dir:
        base_argv += ["--jp-dir", args.jp_dir]
    if args.glossary:
        base_argv += ["--glossary", args.glossary]
    if args.baseline:
        base_argv.append("--baseline")
    if args.strict:
        base_argv.append("--strict")
    if args.quiet:
        base_argv.append("--quiet")

    # Hook `_compare_single_mes` so `allowed_magics` from `--game-config` / `--expected-magic`
    # overrides the hardcoded dc2_pc `69 57` fallback when `cn_mes` is absent (e.g. `--baseline`).
    if allowed_magics:
        orig_compare = _qv._compare_single_mes

        def _wrapped_compare(*c_args, **c_kwargs):
            findings = c_kwargs.get("findings")
            before = len(findings) if isinstance(findings, list) else 0
            res = orig_compare(*c_args, **c_kwargs)
            if isinstance(findings, list):
                kept = findings[:before]
                for f in findings[before:]:
                    if getattr(f, "code", None) == "magic_mismatch":
                        got = (getattr(f, "detail", None) or {}).get("got", "").lower()
                        if got in allowed_magics:
                            continue
                    kept.append(f)
                findings[:] = kept
            return res

        _qv._compare_single_mes = _wrapped_compare

    # Honor locked single-char symbol substitutions from the active glossary (e.g. dc2_fl `♪ -> ☆`)
    # when checking `choice_marker_mismatch`, without weakening detection of real marker changes.
    symbol_subs: list[tuple[str, str]] = []
    if args.glossary and os.path.isfile(args.glossary):
        try:
            gdata = json.load(open(args.glossary, "r", encoding="utf-8"))
            for item in (gdata.get("opencc_post_overrides") or {}).get("char_replacements", []):
                if isinstance(item, dict) and item.get("status") in (None, "locked"):
                    src_c = item.get("from")
                    dst_c = item.get("to")
                    if isinstance(src_c, str) and isinstance(dst_c, str) and len(src_c) == 1 and len(dst_c) == 1:
                        if _qv.extract_choice_markers(dst_c) and not _qv.extract_choice_markers(src_c):
                            symbol_subs.append((src_c, dst_c))
        except Exception:
            symbol_subs = []

    if symbol_subs:
        orig_check_text = _qv.check_text_entry

        def _wrapped_check_text(*c_args, **c_kwargs):
            findings = c_kwargs.get("findings")
            cn_text = c_kwargs.get("cn_text")
            target_text = c_kwargs.get("target_text")
            before = len(findings) if isinstance(findings, list) else 0
            res = orig_check_text(*c_args, **c_kwargs)
            if isinstance(findings, list) and isinstance(cn_text, str) and isinstance(target_text, str):
                cn_norm = cn_text
                for sc, dc in symbol_subs:
                    cn_norm = cn_norm.replace(sc, dc)
                if cn_norm != cn_text:
                    norm_markers = _qv.extract_choice_markers(cn_norm)
                    tw_markers = _qv.extract_choice_markers(target_text)
                    if norm_markers == tw_markers:
                        kept = findings[:before]
                        for f in findings[before:]:
                            if getattr(f, "code", None) == "choice_marker_mismatch":
                                continue
                            kept.append(f)
                        findings[:] = kept
            return res

        _qv.check_text_entry = _wrapped_check_text

    if args.json_out:
        base_argv += ["--json-out", args.json_out]
    if args.md_out:
        base_argv += ["--md-out", args.md_out]

    old_argv = sys.argv
    sys.argv = [old_argv[0]] + base_argv
    try:
        return _qv.main()
    finally:
        sys.argv = old_argv


if __name__ == "__main__":
    sys.exit(main())
