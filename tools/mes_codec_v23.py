#!/usr/bin/env python3
"""Shared parameterized Circus MES v2/v3 Codec for `dc-series-zhtw`.

Supports Circus transitional-hybrid MES v2 (`dc2_dm`) and MES v3 (`dc3_pp`) binaries:
  Header layout (verified 0 OOB / 0 diffs across 311 dc2_dm + 317 dc3_pp files):
    [0x00 .. 0x03]                    u32 count
    [0x04 .. 4 + count*4 - 1]         u32 offset_table[count]  (bit31 = 0x80000000 flag, bits 0..30 = offset)
    [4 + count*4 .. 4 + count*6 - 1]  u16 line_table[count]    (preserved byte-for-byte)
    [4 + count*6 .. EOF]              bytecode stream          (code_base = 4 + count * 6, starts with 0x72 <u16>)

Each game explicitly declares its opcode profile (`MES_PROFILES[game_id]`) — never assumes a blind +1 shift.
Enforces the `0x20` ASCII space guard before `-0x20` encoding so NUL truncation (`0x20 - 0x20 == 0x00`) cannot occur.
"""
from __future__ import annotations

import argparse
import dataclasses
import os
import re
import struct
from typing import Dict, List, Optional, Sequence, Tuple


@dataclasses.dataclass(frozen=True)
class MesV23Profile:
    game_id: str
    mes_version: str
    voice_opcodes: Tuple[int, ...]
    speaker_op: int
    dialogue_op: int
    choice_label_op: int
    choice_text_op: int
    unshifted_op: int
    # Optional 6-byte prefix before unshifted_op (e.g. sce_*.mes `2c 00 0b 00 01/02 00 44`)
    unshifted_prefixes: Tuple[bytes, ...] = ()


MES_PROFILES: Dict[str, MesV23Profile] = {
    "dc2_dm": MesV23Profile(
        game_id="dc2_dm",
        mes_version="mes_v2",
        voice_opcodes=(0x36, 0x37),
        speaker_op=0x4E,
        dialogue_op=0x4F,
        choice_label_op=0x43,
        choice_text_op=0x50,
        unshifted_op=0x44,
        unshifted_prefixes=(
            bytes.fromhex("2c000b000100"),
            bytes.fromhex("2c000b000200"),
        ),
    ),
    "dc3_pp": MesV23Profile(
        game_id="dc3_pp",
        mes_version="mes_v3",
        voice_opcodes=(0x37, 0x36),
        speaker_op=0x4F,
        dialogue_op=0x50,
        choice_label_op=0x44,
        choice_text_op=0x51,
        unshifted_op=0x45,
        unshifted_prefixes=(
            bytes.fromhex("180087000100"),
            bytes.fromhex("180087000200"),
            bytes.fromhex("040087000000"),
        ),
    ),
    "dc3_wy": MesV23Profile(
        game_id="dc3_wy",
        mes_version="mes_v4",
        voice_opcodes=(0x45, 0x46, 0x47),
        speaker_op=0x61,
        dialogue_op=0x62,
        choice_label_op=0x54,
        choice_text_op=0x63,
        unshifted_op=0x55,
        unshifted_prefixes=(
            bytes.fromhex("1c0087000100"),
            bytes.fromhex("1c0087000200"),
            bytes.fromhex("feff87000000"),
        ),
    ),
    "dc3_dd": MesV23Profile(
        game_id="dc3_dd",
        mes_version="mes_v5",
        voice_opcodes=(0x48, 0x49, 0x4A),
        speaker_op=0x64,
        dialogue_op=0x65,
        choice_label_op=0x57,
        choice_text_op=0x66,
        unshifted_op=0x58,
        unshifted_prefixes=(
            bytes.fromhex("560001000100"),
            bytes.fromhex("560001000200"),
            bytes.fromhex("feff00000000"),
            bytes.fromhex("feff00000100"),
            bytes.fromhex("feff00000200"),
        ),
    ),
}

_CHOICE_LABEL_RE = re.compile(rb"^[A-Za-z0-9_]{1,24}$")
_ASCII_SPEAKER_RE = re.compile(r"^[A-Za-z0-9_?!\-\.]{2,24}$")


@dataclasses.dataclass
class MesEntry:
    entry_id: str
    kind: str  # "voice" | "speaker" | "dialogue" | "choice" | "system_text" | "unshifted"
    opcode: int
    code_start: int  # start of payload (byte after opcode) inside code stream
    code_end: int    # index of terminating 0x00 byte inside code stream
    shifted: bool
    raw_bytes: bytes  # raw payload bytes (still shifted if shifted=True)
    text: str         # decoded text (or ASCII voice tag)
    label: str = ""   # choice label if kind == "choice"


@dataclasses.dataclass
class ParsedMesV23:
    game_id: str
    count: int
    raw_offsets: List[int]  # original u32 values (including bit-31 flag)
    line_table: bytes       # raw u16[count] bytes (2 * count)
    code: bytes             # bytecode stream starting at 4 + count * 6
    entries: List[MesEntry]

    @property
    def code_base(self) -> int:
        return 4 + self.count * 6


def shift_decode(payload: bytes) -> bytes:
    return bytes((b + 0x20) & 0xFF for b in payload)


def shift_encode(plain: bytes, *, forbid_space: bool = True) -> bytes:
    """Encode plain bytes with `-0x20` shift. Guards against 0x20 -> 0x00 NUL truncation."""
    if forbid_space and 0x20 in plain:
        raise ValueError(
            "ASCII space (0x20) detected in shifted MES payload! "
            "Must convert 0x20 -> fullwidth '　' (U+3000) before encoding to prevent NUL truncation."
        )
    out = bytes((b - 0x20) & 0xFF for b in plain)
    if 0x00 in out:
        raise ValueError("Encoded shifted MES payload contains 0x00 byte (would truncate string)!")
    return out


def _is_valid_shifted_text(payload: bytes, encoding: str) -> Optional[str]:
    if not payload:
        return None
    dec = shift_decode(payload)
    if not all(b >= 0x20 or b in (0x0A, 0x0D) for b in dec):
        return None
    try:
        return dec.decode(encoding)
    except UnicodeDecodeError:
        return None


def _is_plausible_text(text: str, kind: str) -> bool:
    if not text:
        return False
    # For system_text / choice, require at least one fullwidth CJK/kana char (exclude 1-byte halfwidth katakana 0xFF61..0xFF9F bytecode false positives)
    if kind in ("choice", "system_text"):
        return any(0x3000 <= ord(c) <= 0x9FFF for c in text)
    return True


def parse_mes_v23(
    raw: bytes,
    profile: MesV23Profile,
    encoding: str = "cp932",
    include_unshifted: bool = True,
) -> ParsedMesV23:
    if len(raw) < 4:
        raise ValueError(f"MES file too short ({len(raw)} B)")
    count = struct.unpack_from("<I", raw, 0)[0]
    code_base = 4 + count * 6
    if code_base > len(raw):
        raise ValueError(f"MES header exceeds file size: count={count}, code_base={code_base}, len={len(raw)}")
    raw_offsets = list(struct.unpack_from(f"<{count}I", raw, 4))
    line_table = raw[4 + count * 4 : code_base]
    code = raw[code_base:]

    # Validate offset table bounds
    code_len = len(code)
    offs = [o & 0x7FFFFFFF for o in raw_offsets]
    for i, o in enumerate(offs):
        if o > code_len:
            raise ValueError(f"Offset[{i}]=0x{o:X} out of bounds (code_len=0x{code_len:X})")

    entries: List[MesEntry] = []
    used_spans: List[Tuple[int, int]] = []

    def _overlaps(a: int, b: int) -> bool:
        for ua, ub in used_spans:
            if a < ub and b > ua:
                return True
        return False

    # 1. Segment-bounded scan for shifted text (speaker, dialogue, choice, system_text) and voice tags
    bounds = [0] + offs + [code_len]
    seq_idx = 0
    for seg_i in range(len(bounds) - 1):
        seg_start = bounds[seg_i]
        seg_end = bounds[seg_i + 1]
        if seg_end <= seg_start:
            continue
        p = seg_start
        is_v45 = profile.mes_version in ("mes_v4", "mes_v5")
        while p < seg_end:
            b = code[p]
            at_boundary = (p == seg_start) or (code[p - 1] == 0x00)
            if not at_boundary and is_v45 and p >= seg_start + 3 and code[p - 3] == 0x03:
                if (p - 3 == seg_start) or (code[p - 4] == 0x00):
                    at_boundary = True

            # Voice tag: e.g. 0x36/0x37 "VOICE\...\0"
            if at_boundary and b in profile.voice_opcodes:
                z = code.find(b"\x00", p + 1, seg_end)
                if z != -1 and z - (p + 1) >= 6 and code[p + 1 : p + 7].upper() == b"VOICE\\":
                    vtxt = code[p + 1 : z].decode("ascii", errors="replace")
                    entries.append(
                        MesEntry(
                            entry_id=f"m{seq_idx:04d}_{b:02x}",
                            kind="voice",
                            opcode=b,
                            code_start=p + 1,
                            code_end=z,
                            shifted=False,
                            raw_bytes=code[p + 1 : z],
                            text=vtxt,
                        )
                    )
                    used_spans.append((p, z + 1))
                    seq_idx += 1
                    p = z + 1
                    continue

            # Choice: <choice_label_op> <ASCII label>\0 <choice_text_op> <shifted text>\0
            if b == profile.choice_label_op and (p == seg_start or code[p - 1] == 0x00 or (p >= 2 and code[p - 2] in (0x01, 0x07))):
                zl = code.find(b"\x00", p + 1, seg_end)
                if zl != -1 and zl + 2 < seg_end and code[zl + 1] == profile.choice_text_op:
                    lbl_bytes = code[p + 1 : zl]
                    if _CHOICE_LABEL_RE.fullmatch(lbl_bytes):
                        zt = code.find(b"\x00", zl + 2, seg_end)
                        if zt != -1 and zt > zl + 2:
                            payload = code[zl + 2 : zt]
                            txt = _is_valid_shifted_text(payload, encoding)
                            if txt is not None and _is_plausible_text(txt, "choice"):
                                entries.append(
                                    MesEntry(
                                        entry_id=f"m{seq_idx:04d}_{profile.choice_text_op:02x}",
                                        kind="choice",
                                        opcode=profile.choice_text_op,
                                        code_start=zl + 2,
                                        code_end=zt,
                                        shifted=True,
                                        raw_bytes=payload,
                                        text=txt,
                                        label=lbl_bytes.decode("ascii"),
                                    )
                                )
                                used_spans.append((zl + 1, zt + 1))
                                seq_idx += 1
                                p = zt + 1
                                continue

            # Speaker / Dialogue / Standalone choice_text (e.g. OPTION.mes speed-test)
            if at_boundary and b in (profile.speaker_op, profile.dialogue_op, profile.choice_text_op):
                z = code.find(b"\x00", p + 1, seg_end)
                if z != -1 and z > p + 1:
                    payload = code[p + 1 : z]
                    txt = _is_valid_shifted_text(payload, encoding)
                    kind = (
                        "speaker" if b == profile.speaker_op
                        else "dialogue" if b == profile.dialogue_op
                        else "system_text"
                    )
                    # Require at least one high byte or fullwidth/CJK for system_text to avoid control-byte collisions
                    if txt is not None and _is_plausible_text(txt, kind):
                        # For speaker/dialogue, also verify it's not pure low-ASCII bytecode noise when not preceded by line header
                        if kind in ("speaker", "dialogue") and not any(ord(c) >= 0x3000 or ord(c) >= 0x80 for c in txt):
                            # Allow pure-ASCII speaker names (e.g. 'Jasmine' in dc3_wy) when immediately followed by dialogue/voice op
                            is_ascii_speaker = (
                                is_v45
                                and kind == "speaker"
                                and _ASCII_SPEAKER_RE.fullmatch(txt) is not None
                                and z + 1 < seg_end
                                and code[z + 1] in (profile.dialogue_op, *profile.voice_opcodes)
                            )
                            if p != seg_start and not is_ascii_speaker:
                                p += 1
                                continue
                        entries.append(
                            MesEntry(
                                entry_id=f"m{seq_idx:04d}_{b:02x}",
                                kind=kind,
                                opcode=b,
                                code_start=p + 1,
                                code_end=z,
                                shifted=True,
                                raw_bytes=payload,
                                text=txt,
                            )
                        )
                        used_spans.append((p, z + 1))
                        seq_idx += 1
                        p = z + 1
                        continue
            p += 1

    # 2. Unshifted special strings (e.g., dc2_dm 6x sce_*.mes `2c 00 0b 00 01/02 00 44 <text>\0`)
    if include_unshifted and profile.unshifted_prefixes:
        u_idx = 0
        for pref in profile.unshifted_prefixes:
            pat = pref + bytes([profile.unshifted_op])
            pos = 0
            while True:
                idx = code.find(pat, pos)
                if idx == -1:
                    break
                st = idx + len(pat)
                z = code.find(b"\x00", st)
                if z != -1 and z > st and not _overlaps(st - 1, z + 1):
                    payload = code[st:z]
                    try:
                        txt = payload.decode(encoding)
                    except UnicodeDecodeError:
                        txt = payload.decode(encoding, errors="replace")
                    entries.append(
                        MesEntry(
                            entry_id=f"u{u_idx:04d}_{profile.unshifted_op:02x}",
                            kind="unshifted",
                            opcode=profile.unshifted_op,
                            code_start=st,
                            code_end=z,
                            shifted=False,
                            raw_bytes=payload,
                            text=txt,
                        )
                    )
                    used_spans.append((st - 1, z + 1))
                    u_idx += 1
                    pos = z + 1
                else:
                    pos = idx + 1

    entries.sort(key=lambda e: e.code_start)
    return ParsedMesV23(
        game_id=profile.game_id,
        count=count,
        raw_offsets=raw_offsets,
        line_table=line_table,
        code=code,
        entries=entries,
    )


def repack_mes_v23(
    parsed: ParsedMesV23,
    replacements: Dict[str, str],
    target_encoding: str = "cp936",
    auto_fullwidth_space: bool = True,
) -> bytes:
    """Repack a ParsedMesV23 with updated texts, adjusting all offset_table entries while preserving bit-31 flags."""
    # Collect replacements sorted by code_start
    edits: List[Tuple[int, int, bytes]] = []
    for e in parsed.entries:
        if e.entry_id not in replacements:
            continue
        if e.kind == "voice":
            raise ValueError(f"Refusing to modify protected voice entry {e.entry_id}")
        new_text = replacements[e.entry_id]
        if e.shifted:
            if auto_fullwidth_space and " " in new_text:
                new_text = new_text.replace(" ", "\u3000")
            plain = new_text.encode(target_encoding)
            new_bytes = shift_encode(plain, forbid_space=True)
        else:
            new_bytes = new_text.encode(target_encoding)
            if 0x00 in new_bytes:
                raise ValueError(f"Unshifted entry {e.entry_id} contains NUL byte")
        edits.append((e.code_start, e.code_end, new_bytes))

    edits.sort(key=lambda x: x[0])
    # Verify non-overlapping
    for a, b in zip(edits, edits[1:]):
        if a[1] > b[0]:
            raise ValueError(f"Overlapping MES edits: {a[:2]} vs {b[:2]}")

    # Build new code stream and cumulative delta map for offset adjustment
    out_code = bytearray()
    # deltas: list of (old_end_pos, delta)
    deltas: List[Tuple[int, int]] = []
    cur = 0
    for st, en, nb in edits:
        out_code.extend(parsed.code[cur:st])
        out_code.extend(nb)
        delta = len(nb) - (en - st)
        if delta != 0:
            deltas.append((en, delta))
        cur = en
    out_code.extend(parsed.code[cur:])

    # Adjust offset_table preserving bit-31 flag!
    new_raw_offsets: List[int] = []
    for ro in parsed.raw_offsets:
        flag = ro & 0x80000000
        off = ro & 0x7FFFFFFF
        shift = 0
        for en, d in deltas:
            if off >= en:
                shift += d
            else:
                break
        new_off = off + shift
        if new_off < 0 or new_off > len(out_code):
            raise ValueError(f"Repacked offset out of bounds: {new_off} (len={len(out_code)})")
        new_raw_offsets.append(flag | new_off)

    header = bytearray()
    header.extend(struct.pack("<I", parsed.count))
    if parsed.count:
        header.extend(struct.pack(f"<{parsed.count}I", *new_raw_offsets))
    header.extend(parsed.line_table)
    return bytes(header) + bytes(out_code)


def _selftest(game_id: str, mes_dir: str, encoding: str) -> int:
    profile = MES_PROFILES[game_id]
    files = sorted(f for f in os.listdir(mes_dir) if f.lower().endswith(".mes"))
    tot_entries = 0
    for fn in files:
        raw = open(os.path.join(mes_dir, fn), "rb").read()
        parsed = parse_mes_v23(raw, profile, encoding=encoding)
        # Identity repack test (replace every non-voice entry with its own decoded text)
        repl = {e.entry_id: e.text for e in parsed.entries if e.kind != "voice"}
        repacked = repack_mes_v23(parsed, repl, target_encoding=encoding, auto_fullwidth_space=False)
        if repacked != raw:
            print(f"[FAIL] Roundtrip mismatch in {fn}: orig={len(raw)} B, repacked={len(repacked)} B")
            return 1
        tot_entries += len(parsed.entries)
    print(f"[PASS] {game_id} ({profile.mes_version}): {len(files)}/{len(files)} .mes 100% byte-identical roundtrip ({tot_entries:,} entries)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Shared Circus MES v2/v3 Codec")
    ap.add_argument("--selftest", choices=sorted(MES_PROFILES.keys()), help="Run 100% byte-identical roundtrip test")
    ap.add_argument("--mes-dir", help="Directory containing .mes files for selftest")
    ap.add_argument("--encoding", default="cp932")
    args = ap.parse_args()
    if args.selftest:
        if not args.mes_dir:
            ap.error("--mes-dir is required with --selftest")
        return _selftest(args.selftest, args.mes_dir, args.encoding)
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
