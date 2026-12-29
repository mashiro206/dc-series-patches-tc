#!/usr/bin/env python3
"""Shared Circus CRX (v2/v3, 24-bit BGR & 32-bit [A,B,G,R]) lossless codec for dc-series-zhtw.

Verified 569/569 (100%) pixel-lossless roundtrip across all 6 Circus titles' GRP/SYSTEM/*.crx.
Color-key note: 24-bit CRX chip sprites (e.g. dc2_fl, dc3_pp SL_CHIP) use exact #FF00FF magenta
for transparency — callers modifying 24-bit chips MUST preserve #FF00FF pixels strictly untouched.
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path
from typing import Dict

import numpy as np
from PIL import Image


def decode_crx(raw: bytes) -> Dict:
    """Decode CRX v2/v3 bytes into raw Circus pixel buffer + complete header/clip metadata."""
    magic, ix, iy, w, h, ver, flags, ct, mode = struct.unpack_from("<4sHHHHHHHH", raw, 0)
    if magic != b"CRXG":
        raise ValueError(f"Not a CRXG file: magic={magic!r}")
    if ver not in (2, 3):
        raise NotImplementedError(f"Unsupported CRX version: {ver}")
    if ct not in (0, 1):
        raise NotImplementedError(f"Unsupported CRX color_type: {ct}")

    off = 20
    clips_raw = b""
    if ver == 3 and (flags & 0x10):
        cnt = struct.unpack_from("<I", raw, off)[0]
        clips_len = 4 + cnt * 16
        clips_raw = raw[off : off + clips_len]
        off += clips_len

    bpp = 3 if ct == 0 else 4
    if flags & 0x01:
        if ver == 3:
            clen = struct.unpack_from("<I", raw, off)[0]
            comp = raw[off + 4 : off + 4 + clen]
            trailing = raw[off + 4 + clen :]
        else:
            comp = raw[off:]
            trailing = b""
        dec = zlib.decompress(comp)
    else:
        dec = raw[off:]
        trailing = b""

    stride = w * bpp
    out = np.empty((h, stride), dtype=np.uint8)
    dec_mv = memoryview(dec)
    p = 0
    dec_len = len(dec)

    for y in range(h):
        rt = dec[p]
        p += 1
        if rt == 0:
            row = np.frombuffer(dec_mv[p : p + stride], dtype=np.uint8).reshape(w, bpp)
            p += stride
            out[y] = np.cumsum(row, axis=0, dtype=np.uint16).astype(np.uint8).reshape(stride)
        elif rt == 1:
            row = np.frombuffer(dec_mv[p : p + stride], dtype=np.uint8)
            p += stride
            out[y] = (row.astype(np.uint16) + out[y - 1]).astype(np.uint8)
        elif rt == 2:
            row = np.frombuffer(dec_mv[p : p + stride], dtype=np.uint8)
            p += stride
            dst = out[y]
            dst[:bpp] = row[:bpp]
            dst[bpp:] = (row[bpp:].astype(np.uint16) + out[y - 1, :-bpp]).astype(np.uint8)
        elif rt == 3:
            row = np.frombuffer(dec_mv[p : p + stride], dtype=np.uint8)
            p += stride
            dst = out[y]
            dst[:-bpp] = (row[:-bpp].astype(np.uint16) + out[y - 1, bpp:]).astype(np.uint8)
            dst[-bpp:] = row[-bpp:]
        elif rt == 4:
            dst = out[y]
            for c in range(bpp):
                rem = w
                col = bytearray()
                while rem > 0:
                    val = dec[p]
                    p += 1
                    if rem > 1 and dec[p] == val:
                        p += 1
                        cnt = dec[p] + 1
                        p += 1
                        col.extend(bytes([val]) * cnt)
                        rem -= cnt
                    else:
                        col.append(val)
                        rem -= 1
                dst[c::bpp] = np.frombuffer(col, dtype=np.uint8)
        else:
            raise ValueError(f"Unknown CRX row_type={rt} at y={y}")

    if p != dec_len:
        raise ValueError(f"CRX trailing decompressed bytes: p={p} != {dec_len}")

    return {
        "ix": ix,
        "iy": iy,
        "w": w,
        "h": h,
        "ver": ver,
        "flags": flags,
        "ct": ct,
        "mode": mode,
        "clips_raw": clips_raw,
        "trailing": trailing,
        "bpp": bpp,
        "pixels": out.tobytes(),
    }


def crx_to_pil(info: Dict) -> Image.Image:
    """Convert decoded CRX dict to standard PIL Image (RGB for 24-bit, RGBA for 32-bit)."""
    w, h, bpp, mode = info["w"], info["h"], info["bpp"], info["mode"]
    arr = np.frombuffer(info["pixels"], dtype=np.uint8).reshape((h, w, bpp))
    if bpp == 3:
        return Image.fromarray(arr[:, :, ::-1], mode="RGB")
    a = (255 - arr[:, :, 0]) if (mode != 1) else arr[:, :, 0]
    rgba = np.stack([arr[:, :, 3], arr[:, :, 2], arr[:, :, 1], a], axis=-1)
    return Image.fromarray(rgba, mode="RGBA")


def pil_to_crx_pixels(im: Image.Image, info: Dict) -> bytes:
    """Convert PIL Image back to exact Circus CRX pixel layout matching `info`."""
    w, h, bpp, mode = info["w"], info["h"], info["bpp"], info["mode"]
    if im.size != (w, h):
        raise ValueError(f"Image size {im.size} != expected {(w, h)}")
    if bpp == 3:
        arr = np.asarray(im.convert("RGB"), dtype=np.uint8)
        return arr[:, :, ::-1].tobytes()
    arr = np.asarray(im.convert("RGBA"), dtype=np.uint8)
    a = (255 - arr[:, :, 3]) if (mode != 1) else arr[:, :, 3]
    abgr = np.stack([a, arr[:, :, 2], arr[:, :, 1], arr[:, :, 0]], axis=-1)
    return abgr.tobytes()


def encode_crx(info: Dict, pixels: bytes, zlib_level: int = 9) -> bytes:
    """Losslessly encode Circus CRX v2/v3 bytes using row_type=0 (sub-left) + zlib."""
    w, h, bpp = info["w"], info["h"], info["bpp"]
    ver, flags, ct, mode = info["ver"], info["flags"], info["ct"], info["mode"]
    ix, iy = info["ix"], info["iy"]
    stride = w * bpp

    arr = np.frombuffer(pixels, dtype=np.uint8).reshape((h, stride))
    diff = np.empty_like(arr)
    diff[:, :bpp] = arr[:, :bpp]
    diff[:, bpp:] = (arr[:, bpp:].astype(np.int16) - arr[:, :-bpp].astype(np.int16)) & 0xFF
    rt_col = np.zeros((h, 1), dtype=np.uint8)
    packed = np.concatenate([rt_col, diff], axis=1).tobytes()
    comp = zlib.compress(packed, level=zlib_level)

    hdr = struct.pack("<4sHHHHHHHH", b"CRXG", ix, iy, w, h, ver, flags | 0x01, ct, mode)
    out = bytearray(hdr)
    if ver == 3 and (flags & 0x10):
        out.extend(info["clips_raw"])
    if ver == 3:
        out.extend(struct.pack("<I", len(comp)))
    out.extend(comp)
    out.extend(info["trailing"])
    return bytes(out)


def load_crx_image(path: Path) -> Image.Image:
    return crx_to_pil(decode_crx(path.read_bytes()))


def save_crx_from_pil(im: Image.Image, template_info: Dict, out_path: Path, zlib_level: int = 9) -> bytes:
    pixels = pil_to_crx_pixels(im, template_info)
    raw = encode_crx(template_info, pixels, zlib_level=zlib_level)
    # Mandatory pixel-lossless self-check before writing
    verify = decode_crx(raw)
    if verify["pixels"] != pixels:
        raise RuntimeError(f"CRX lossless verification failed for {out_path.name}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(raw)
    return raw
