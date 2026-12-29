#!/usr/bin/env python3
"""Unified installer, verifier, and restorer for D.C. Series zh-TW binary patches.

Pure Python standard library (Python 3.8+). Uses xdelta3 to reconstruct patched
files locally from the user's own legal base game installation so that zero
copyrighted game files are redistributed.

Usage examples:
  # Interactive (recommended for end users, or double-click apply_patch.bat):
  python apply_patch.py

  # In-place patch with automatic backup (to <game-dir>/_zhtw_backup/<game>/):
  python apply_patch.py --game dc2_fl --game-dir "D:\\Games\\DC2FL" --patch-zip dc2_fl_zhtw_v1.0.zip

  # Dry-run hash verification only (100% read-only):
  python apply_patch.py --game dc2_fl --game-dir "D:\\Games\\DC2FL" --patch-zip dc2_fl_zhtw_v1.0.zip --dry-run

  # Clean-room output to a separate folder (leaves --game-dir 100% untouched):
  python apply_patch.py --game dc2_fl --game-dir "D:\\Games\\DC2FL" --patch-zip dc2_fl_zhtw_v1.0.zip --output-dir "D:\\Temp\\out" --copy-kept

  # Restore original files from backup:
  python apply_patch.py --game dc2_fl --game-dir "D:\\Games\\DC2FL" --restore
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HASH_CHUNK = 1024 * 1024  # 1 MiB
BACKUP_ROOT_NAME = "_zhtw_backup"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(HASH_CHUNK)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def build_case_insensitive_index(root: Path) -> Dict[str, Path]:
    index: Dict[str, Path] = {}
    for dp, dirnames, filenames in os.walk(root):
        # Skip our own backup folder during scanning
        if BACKUP_ROOT_NAME in dirnames:
            dirnames.remove(BACKUP_ROOT_NAME)
        for fn in filenames:
            fp = Path(dp) / fn
            rel = fp.relative_to(root).as_posix()
            index[rel.lower()] = fp
    return index


def resolve_ci(root: Path, rel_posix: str, ci_index: Dict[str, Path]) -> Optional[Path]:
    direct = root / Path(*rel_posix.split("/"))
    if direct.exists():
        return direct
    return ci_index.get(rel_posix.replace("\\", "/").lower())


def find_xdelta3(explicit: Optional[Path] = None) -> Path:
    candidates: List[Path] = []
    if explicit is not None:
        candidates.append(explicit)

    script_dir = Path(__file__).resolve().parent
    candidates.extend([
        script_dir / "bin" / "xdelta3.exe",
        script_dir / "xdelta3.exe",
        Path.cwd() / "tools" / "bin" / "xdelta3.exe",
        Path.cwd() / "xdelta3.exe",
    ])

    for name in ("xdelta3", "xdelta3.exe"):
        found = shutil.which(name)
        if found:
            candidates.append(Path(found))

    for cand in candidates:
        if cand and cand.is_file():
            return cand.resolve()

    raise FileNotFoundError(
        "xdelta3 executable not found. Place xdelta3.exe in tools/bin/ "
        "or pass --xdelta3 <path>."
    )


def clear_readonly(path: Path) -> None:
    if path.exists():
        try:
            mode = os.stat(path).st_mode
            if not (mode & stat.S_IWRITE):
                os.chmod(path, mode | stat.S_IWRITE)
        except OSError:
            pass


def load_patch_source(
    patch_zip: Optional[Path],
    patch_dir: Optional[Path],
    tmp_root: Path,
) -> Tuple[Path, Dict[str, Any]]:
    if patch_zip is not None:
        if not patch_zip.is_file():
            raise FileNotFoundError(f"Patch zip not found: {patch_zip}")
        extract_dir = tmp_root / "patch_extracted"
        extract_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(patch_zip, "r") as zf:
            # Zip-slip protection
            base_resolved = extract_dir.resolve()
            for member in zf.infolist():
                target = (extract_dir / member.filename).resolve()
                if base_resolved != target and base_resolved not in target.parents:
                    raise ValueError(f"Unsafe path in zip archive: {member.filename}")
            zf.extractall(extract_dir)
        work_dir = extract_dir
    elif patch_dir is not None:
        if not patch_dir.is_dir():
            raise FileNotFoundError(f"Patch directory not found: {patch_dir}")
        work_dir = patch_dir
    else:
        raise ValueError("Specify either --patch-zip or --patch-dir.")

    manifest_path = work_dir / "patch_manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"patch_manifest.json missing in {work_dir}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return work_dir, manifest


def apply_xdelta(
    xdelta_exe: Path,
    source_file: Path,
    delta_file: Path,
    out_file: Path,
) -> None:
    out_file.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(xdelta_exe),
        "-d",
        "-f",
        "-s",
        str(source_file),
        str(delta_file),
        str(out_file),
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        err = res.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            f"xdelta3 decode failed for {delta_file.name} (exit {res.returncode}): {err}"
        )


def run_restore(game_id: str, game_dir: Path, dry_run: bool) -> int:
    backup_dir = game_dir / BACKUP_ROOT_NAME / game_id
    index_path = backup_dir / "restore_index.json"
    if not index_path.is_file():
        print(f"[ERROR] Backup index not found: {index_path}", file=sys.stderr)
        return 2

    data = json.loads(index_path.read_text(encoding="utf-8"))
    restored = 0
    removed = 0
    errors = 0

    for item in data.get("overwritten", []):
        rel = item["target_path"]
        bak_file = backup_dir / "files" / Path(*rel.split("/"))
        dst_file = game_dir / Path(*rel.split("/"))
        expected = item["original_sha256"]
        if not bak_file.is_file():
            print(f"[ERROR] Missing backup file: {bak_file}", file=sys.stderr)
            errors += 1
            continue
        if dry_run:
            print(f"[DRY-RUN] Would restore: {rel}")
            restored += 1
            continue
        clear_readonly(dst_file)
        dst_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(bak_file, dst_file)
        actual = sha256_file(dst_file)
        if actual != expected:
            print(f"[ERROR] Restore hash mismatch for {rel}: {actual} != {expected}", file=sys.stderr)
            errors += 1
        else:
            restored += 1

    for rel in data.get("created", []):
        dst_file = game_dir / Path(*rel.split("/"))
        if dst_file.exists():
            if dry_run:
                print(f"[DRY-RUN] Would remove created file: {rel}")
                removed += 1
                continue
            clear_readonly(dst_file)
            dst_file.unlink()
            removed += 1

    print(f"Restore finished for '{game_id}': restored={restored}, removed_created={removed}, errors={errors}")
    if not dry_run and errors == 0:
        print(f"Backup folder retained at: {backup_dir}")
    return 0 if errors == 0 else 3


def run_apply(
    game_dir: Path,
    patch_zip: Optional[Path],
    patch_dir: Optional[Path],
    xdelta_override: Optional[Path],
    expected_game_id: Optional[str],
    output_dir: Optional[Path],
    copy_kept: bool,
    dry_run: bool,
    skip_backup: bool,
    force_base: bool,
) -> int:
    if not game_dir.is_dir():
        print(f"[ERROR] Game directory does not exist: {game_dir}", file=sys.stderr)
        return 2

    xdelta_exe = find_xdelta3(xdelta_override)

    with tempfile.TemporaryDirectory(prefix="dc_zhtw_patch_") as tmp_str:
        tmp_root = Path(tmp_str)
        work_dir, manifest = load_patch_source(patch_zip, patch_dir, tmp_root)

        game_id = manifest["game_id"]
        if expected_game_id and expected_game_id.lower() != game_id.lower():
            print(
                f"[ERROR] Patch game_id '{game_id}' does not match --game '{expected_game_id}'.",
                file=sys.stderr,
            )
            return 2

        entries: List[Dict[str, Any]] = manifest["entries"]
        print(f"Game: {manifest.get('title', game_id)} ({game_id}) v{manifest.get('version', '1.0')}")
        print(f"Base required: {manifest.get('base_edition', 'JP')}")
        print(f"Entries: {len(entries)} | xdelta3: {xdelta_exe}")
        print("Step 1/3: Checking base game files and SHA256 hashes...")

        ci_index = build_case_insensitive_index(game_dir)
        resolved_sources: Dict[int, Path] = {}
        missing: List[str] = []
        mismatches: List[Tuple[str, str, str]] = []

        for idx, entry in enumerate(entries):
            src_rel = entry["source_path"]
            src_path = resolve_ci(game_dir, src_rel, ci_index)
            if src_path is None:
                missing.append(src_rel)
                continue
            resolved_sources[idx] = src_path
            actual_sha = sha256_file(src_path)
            if actual_sha != entry["source_sha256"]:
                mismatches.append((src_rel, entry["source_sha256"], actual_sha))

        if missing:
            print(f"[ERROR] Missing {len(missing)} required base file(s):", file=sys.stderr)
            for rel in missing[:20]:
                print(f"  - {rel}", file=sys.stderr)
            if len(missing) > 20:
                print(f"  ... and {len(missing) - 20} more", file=sys.stderr)
            return 4

        if mismatches:
            print(f"[ERROR] Base SHA256 mismatch on {len(mismatches)} file(s):", file=sys.stderr)
            for rel, exp, act in mismatches[:20]:
                print(f"  - {rel}\n      expected: {exp}\n      actual:   {act}", file=sys.stderr)
            if len(mismatches) > 20:
                print(f"  ... and {len(mismatches) - 20} more", file=sys.stderr)
            if not force_base:
                print("Aborting to protect your game files. Verify you are patching the exact supported base edition.", file=sys.stderr)
                return 5
            print("[WARN] Continuing despite mismatches due to --force-base.")

        print(f"  OK: {len(entries)}/{len(entries)} base files verified.")
        if dry_run:
            n_delta = sum(1 for e in entries if e["action"] == "xdelta")
            n_keep = sum(1 for e in entries if e["action"] == "keep_source")
            print(f"[DRY-RUN] Ready to apply: {n_delta} xdelta diff(s), {n_keep} unchanged base file(s). No files written.")
            return 0

        # Stage all reconstructed files into temp directory BEFORE touching target
        stage_dir = tmp_root / "staged"
        stage_dir.mkdir(parents=True, exist_ok=True)
        print("Step 2/3: Reconstructing patched files and verifying output SHA256...")

        n_delta = 0
        n_keep = 0
        for idx, entry in enumerate(entries):
            action = entry["action"]
            target_rel = entry["target_path"]
            src_path = resolved_sources[idx]
            staged_out = stage_dir / Path(*target_rel.split("/"))

            if action == "xdelta":
                delta_path = work_dir / Path(*entry["patch_file"].split("/"))
                if not delta_path.is_file():
                    print(f"[ERROR] Missing delta file in package: {entry['patch_file']}", file=sys.stderr)
                    return 6
                delta_sha = sha256_file(delta_path)
                if delta_sha != entry["patch_sha256"]:
                    print(f"[ERROR] Corrupted delta file: {entry['patch_file']}", file=sys.stderr)
                    return 6
                apply_xdelta(xdelta_exe, src_path, delta_path, staged_out)
                out_sha = sha256_file(staged_out)
                if out_sha != entry["target_sha256"]:
                    print(
                        f"[ERROR] Output SHA256 mismatch for {target_rel}: {out_sha} != {entry['target_sha256']}",
                        file=sys.stderr,
                    )
                    return 7
                n_delta += 1
            elif action == "keep_source":
                if copy_kept:
                    staged_out.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_path, staged_out)
                    out_sha = sha256_file(staged_out)
                    if out_sha != entry["target_sha256"]:
                        print(f"[ERROR] Kept file SHA256 mismatch for {target_rel}", file=sys.stderr)
                        return 7
                n_keep += 1
            else:
                print(f"[ERROR] Unknown action '{action}' for {target_rel}", file=sys.stderr)
                return 6

        print(f"  OK: {n_delta} delta(s) reconstructed & verified, {n_keep} identical base file(s) checked.")

        dest_root = output_dir.resolve() if output_dir is not None else game_dir.resolve()
        in_place = (output_dir is None)
        print(f"Step 3/3: Installing into {dest_root} ...")

        backup_dir = game_dir / BACKUP_ROOT_NAME / game_id
        restore_index: Dict[str, Any] = {
            "game_id": game_id,
            "version": manifest.get("version", "1.0"),
            "overwritten": [],
            "created": [],
        }

        if in_place and not skip_backup:
            (backup_dir / "files").mkdir(parents=True, exist_ok=True)

        installed = 0
        for entry in entries:
            if entry["action"] == "keep_source" and not copy_kept:
                continue
            target_rel = entry["target_path"]
            staged_out = stage_dir / Path(*target_rel.split("/"))
            dst_file = dest_root / Path(*target_rel.split("/"))

            if in_place and not skip_backup:
                if dst_file.exists():
                    bak_file = backup_dir / "files" / Path(*target_rel.split("/"))
                    if not bak_file.exists():
                        bak_file.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(dst_file, bak_file)
                        restore_index["overwritten"].append({
                            "target_path": target_rel,
                            "original_sha256": sha256_file(dst_file),
                        })
                else:
                    restore_index["created"].append(target_rel)

            dst_file.parent.mkdir(parents=True, exist_ok=True)
            clear_readonly(dst_file)
            shutil.copy2(staged_out, dst_file)

            final_sha = sha256_file(dst_file)
            if final_sha != entry["target_sha256"]:
                print(f"[ERROR] Final installed SHA256 mismatch: {target_rel}", file=sys.stderr)
                return 8
            installed += 1

        if in_place and not skip_backup:
            idx_path = backup_dir / "restore_index.json"
            if not idx_path.exists():
                idx_path.write_text(json.dumps(restore_index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        print(f"\n[SUCCESS] Installed and verified {installed} file(s) -> {dest_root}")
        if in_place and not skip_backup:
            print(f"Backup saved to: {backup_dir}")
            print(f"To undo: python apply_patch.py --game {game_id} --game-dir \"{game_dir}\" --restore")
        if manifest.get("font_requirement"):
            print(f"Font requirement: {manifest['font_requirement']}")
        if manifest.get("launch_note"):
            print(f"Launch: {manifest['launch_note']}")
        return 0


def interactive_main() -> int:
    print("=== D.C. Series zh-TW Binary Patch Installer ===")
    patch_zip_raw = input("Path to patch zip (e.g. dc2_fl_zhtw_v1.0.zip): ").strip().strip('"')
    game_dir_raw = input("Path to your clean base game folder: ").strip().strip('"')
    if not patch_zip_raw or not game_dir_raw:
        print("Cancelled.")
        return 1
    return run_apply(
        game_dir=Path(game_dir_raw),
        patch_zip=Path(patch_zip_raw),
        patch_dir=None,
        xdelta_override=None,
        expected_game_id=None,
        output_dir=None,
        copy_kept=False,
        dry_run=False,
        skip_backup=False,
        force_base=False,
    )


def main(argv: Optional[List[str]] = None) -> int:
    if argv is None and len(sys.argv) == 1:
        return interactive_main()

    parser = argparse.ArgumentParser(
        description="Apply, verify, or restore D.C. series zh-TW xdelta3 binary patches."
    )
    parser.add_argument("--game", default=None, help="Game ID (dc2_sc, dc2_fl, dc2_dm, dc3_pp, dc3_dd, dc3_wy, dc3_r)")
    parser.add_argument("--game-dir", type=Path, required=True, help="Path to the clean base game directory")
    parser.add_argument("--patch-zip", type=Path, default=None, help="Path to <game>_zhtw_v1.0.zip")
    parser.add_argument("--patch-dir", type=Path, default=None, help="Path to extracted patch directory")
    parser.add_argument("--output-dir", type=Path, default=None, help="Write patched files to a separate directory (leaves --game-dir untouched)")
    parser.add_argument("--copy-kept", action="store_true", help="With --output-dir, also copy verified unchanged base files")
    parser.add_argument("--xdelta3", type=Path, default=None, help="Explicit path to xdelta3 executable")
    parser.add_argument("--dry-run", action="store_true", help="Verify base game hashes only without writing any files")
    parser.add_argument("--restore", action="store_true", help="Restore original files from _zhtw_backup/<game>")
    parser.add_argument("--skip-backup", action="store_true", help="Skip creating backup when patching in place")
    parser.add_argument("--force-base", action="store_true", help="Proceed even if base SHA256 check fails (NOT recommended)")

    args = parser.parse_args(argv)

    if args.restore:
        if not args.game:
            parser.error("--restore requires --game <game_id>")
        return run_restore(args.game, args.game_dir.resolve(), args.dry_run)

    if (args.patch_zip is None) == (args.patch_dir is None):
        parser.error("Provide exactly one of --patch-zip or --patch-dir")

    return run_apply(
        game_dir=args.game_dir.resolve(),
        patch_zip=args.patch_zip.resolve() if args.patch_zip else None,
        patch_dir=args.patch_dir.resolve() if args.patch_dir else None,
        xdelta_override=args.xdelta3.resolve() if args.xdelta3 else None,
        expected_game_id=args.game,
        output_dir=args.output_dir.resolve() if args.output_dir else None,
        copy_kept=args.copy_kept,
        dry_run=args.dry_run,
        skip_backup=args.skip_backup,
        force_base=args.force_base,
    )


if __name__ == "__main__":
    sys.exit(main())
