#!/usr/bin/env python3
# /// script
# dependencies = []
# ///
"""
ASCII Guard - Fix and validate ASCII box-drawing alignment in markdown files.

Scans markdown code blocks for Unicode box-drawing diagrams and ensures
all lines within each box have consistent inner width, fixing misaligned
borders. Supports both single-line (┌┐└┘│─) and double-line (╔╗╚╝║═)
box-drawing characters.

Usage:
    python ascii_guard.py <file_or_dir>                # Fix in-place
    python ascii_guard.py --check <file_or_dir>        # Check only
    python ascii_guard.py --diff <file_or_dir>         # Show diff only
    python ascii_guard.py --fix --check <file_or_dir>  # Fix then verify
"""

import sys
import argparse
from pathlib import Path

# ── Single-line box-drawing characters ────────────────────────────────────────
TL, TR = '┌', '┐'
BL, BR = '└', '┘'
V, H = '│', '─'
TD, TU = '┬', '┴'
TRIGHT, TLEFT = '├', '┤'

# ── Double-line box-drawing characters ────────────────────────────────────────
DTL, DTR = '╔', '╗'
DBL, DBR = '╚', '╝'
DV, DH = '║', '═'
DTD, DTU = '╦', '╩'
DTRIGHT, DTLEFT = '╠', '╣'

# ── Character groups ─────────────────────────────────────────────────────────

# All top-left corners
ALL_TL = {TL, DTL}
# All top-right corners
ALL_TR = {TR, DTR}
# All bottom-left corners
ALL_BL = {BL, DBL}
# All bottom-right corners
ALL_BR = {BR, DBR}
# All vertical borders
ALL_V = {V, DV}
# All horizontal fills
ALL_H = {H, DH}
# All left T-junctions (├ ╠)
ALL_TRIGHT = {TRIGHT, DTRIGHT}
# All right T-junctions (┤ ╣)
ALL_TLEFT = {TLEFT, DTLEFT}
# All T-down junctions (┬ ╦)
ALL_TD = {TD, DTD}
# All T-up junctions (┴ ╩)
ALL_TU = {TU, DTU}

# Valid left-edge characters for a box line
LEFT_CHARS = ALL_TL | ALL_BL | ALL_V | ALL_TRIGHT

# Mapping: left-edge char -> expected right-edge char
RIGHT_CHAR_MAP = {}
for c in ALL_TL:
    RIGHT_CHAR_MAP[c] = ALL_TR
for c in ALL_BL:
    RIGHT_CHAR_MAP[c] = ALL_BR
for c in ALL_V:
    RIGHT_CHAR_MAP[c] = ALL_V
for c in ALL_TRIGHT:
    RIGHT_CHAR_MAP[c] = ALL_TLEFT

# Which characters to use for horizontal fill based on style
HORIZ_FOR = {}
for c in (TL, TR, BL, BR, V, TRIGHT, TLEFT, TD, TU):
    HORIZ_FOR[c] = H
for c in (DTL, DTR, DBL, DBR, DV, DTRIGHT, DTLEFT, DTD, DTU):
    HORIZ_FOR[c] = DH


def find_code_blocks(lines):
    """Return (start, end) index pairs for content inside ``` code blocks."""
    blocks = []
    i = 0
    while i < len(lines):
        if lines[i].strip().startswith('```'):
            start = i + 1
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('```'):
                i += 1
            if i < len(lines):
                blocks.append((start, i))
        i += 1
    return blocks


def find_char_positions(s, chars, start=0):
    """Find all positions where any char in `chars` appears in s from start."""
    if isinstance(chars, str):
        chars = {chars}
    positions = []
    for idx in range(start, len(s)):
        if s[idx] in chars:
            positions.append(idx)
    return positions


def find_closest(positions, target):
    """Return the position closest to target."""
    if not positions:
        return -1
    return min(positions, key=lambda p: abs(p - target))


def find_boxes(lines, start, end):
    """
    Find all boxes in lines[start:end].
    Returns [(top_line_idx, bot_line_idx, left_col), ...].
    """
    boxes = []
    claimed = set()

    for i in range(start, end):
        for tl_col in find_char_positions(lines[i], ALL_TL):
            if (i, tl_col) in claimed:
                continue

            tl_char = lines[i][tl_col]
            expected_tr = RIGHT_CHAR_MAP.get(tl_char, ALL_TR)

            # Find matching top-right corner on same line
            tr_col = -1
            for pos in find_char_positions(lines[i], expected_tr, tl_col + 1):
                tr_col = pos
                break
            if tr_col < 0:
                continue

            # Search downward for matching bottom-left corner at same column
            for j in range(i + 1, end):
                if len(lines[j]) <= tl_col:
                    break
                ch = lines[j][tl_col]
                if ch in ALL_BL:
                    br_found = False
                    for pos in find_char_positions(lines[j], ALL_BR, tl_col + 1):
                        br_found = True
                        break
                    if br_found:
                        boxes.append((i, j, tl_col))
                        for k in range(i, j + 1):
                            claimed.add((k, tl_col))
                    break
                elif ch in ALL_V or ch in ALL_TRIGHT:
                    continue
                else:
                    break

    return boxes


def fix_box(lines, top, bot, left_col, issues):
    """
    Fix a single box so all lines have consistent inner width.
    Appends issue descriptions to `issues`. Returns True if changes made.
    """
    tl_char = lines[top][left_col]
    expected_tr = RIGHT_CHAR_MAP.get(tl_char, ALL_TR)
    h_char = HORIZ_FOR.get(tl_char, H)

    # Find top-right corner position (expected right boundary)
    tr_col = -1
    for pos in find_char_positions(lines[top], expected_tr, left_col + 1):
        tr_col = pos
        break
    if tr_col < 0:
        return False
    expected_right = tr_col

    # Collect info for each line in the box
    infos = []
    for i in range(top, bot + 1):
        line = lines[i]
        if len(line) <= left_col:
            infos.append(None)
            continue

        lch = line[left_col]
        rch_set = RIGHT_CHAR_MAP.get(lch)
        if rch_set is None:
            infos.append(None)
            continue

        # Find right border character
        if lch in ALL_TL:
            candidates = find_char_positions(line, rch_set, left_col + 1)
            rcol = candidates[0] if candidates else -1
        elif lch in ALL_BL:
            candidates = find_char_positions(line, rch_set, left_col + 1)
            rcol = candidates[0] if candidates else -1
        elif lch in ALL_V:
            candidates = find_char_positions(line, rch_set, left_col + 1)
            rcol = find_closest(candidates, expected_right) if candidates else -1
        elif lch in ALL_TRIGHT:
            candidates = find_char_positions(line, rch_set, left_col + 1)
            rcol = find_closest(candidates, expected_right) if candidates else -1
        else:
            infos.append(None)
            continue

        if rcol < 0:
            infos.append(None)
            continue

        inner = line[left_col + 1:rcol]
        rch_actual = line[rcol]
        suffix = line[rcol + 1:]
        is_border = lch in (ALL_TL | ALL_BL | ALL_TRIGHT)

        infos.append({
            'lch': lch,
            'rch': rch_actual,
            'inner': inner,
            'suffix': suffix,
            'is_border': is_border,
            'width': len(inner),
        })

    # Find max inner width across all lines in this box
    widths = [info['width'] for info in infos if info]
    if not widths:
        return False
    max_w = max(widths)

    # Already aligned?
    if all(w == max_w for w in widths):
        return False

    # Report issues
    for idx, info in enumerate(infos):
        if info and info['width'] != max_w:
            line_num = top + idx + 1  # 1-based
            issues.append(
                f"  Line {line_num}: inner width {info['width']} -> {max_w}"
            )

    # Rebuild each misaligned line
    changed = False
    for idx, i in enumerate(range(top, bot + 1)):
        info = infos[idx]
        if not info or info['width'] == max_w:
            continue

        prefix = lines[i][:left_col]
        if info['is_border']:
            new_inner = pad_border(info['inner'], max_w, h_char)
        else:
            new_inner = info['inner'].ljust(max_w)

        lines[i] = prefix + info['lch'] + new_inner + info['rch'] + info['suffix']
        changed = True

    return changed


def pad_border(old_inner, target_width, fill_char=H):
    """
    Extend a border string to target_width by adding fill_char at the right end.
    Preserves special characters (┬, ┴, ╦, ╩) in their original absolute positions.
    """
    diff = target_width - len(old_inner)
    if diff <= 0:
        return old_inner[:target_width]
    return old_inner + fill_char * diff


def process_file(filepath, check_only=False, show_diff=False, verbose=False):
    """Process a single markdown file. Returns number of boxes with issues."""
    with open(filepath, 'r', encoding='utf-8') as f:
        original = f.read()

    lines = original.split('\n')
    code_blocks = find_code_blocks(lines)

    if verbose:
        total_boxes_count = 0
        for bs, be in code_blocks:
            total_boxes_count += len(find_boxes(lines, bs, be))
        print(f"  {filepath}: {len(code_blocks)} code block(s), {total_boxes_count} box(es)")

    # Collect all boxes across all code blocks
    all_boxes = []
    for bs, be in code_blocks:
        all_boxes.extend(find_boxes(lines, bs, be))

    # Process right-to-left (by left_col descending) so fixing a box
    # doesn't shift the column positions of boxes to its left
    all_boxes.sort(key=lambda b: -b[2])

    all_issues = []
    total_fixed = 0

    for top, bot, left_col in all_boxes:
        issues = []
        changed = fix_box(lines, top, bot, left_col, issues)
        if changed:
            total_fixed += 1
            all_issues.extend(issues)

    result = '\n'.join(lines)

    if all_issues:
        print(f"Found {total_fixed} misaligned box(es) in {filepath}:")
        for issue in all_issues:
            print(issue)
    else:
        print(f"  {filepath}: all boxes aligned")
        return 0

    if show_diff:
        import difflib
        orig_lines = original.splitlines(keepends=True)
        new_lines = result.splitlines(keepends=True)
        diff = difflib.unified_diff(
            orig_lines, new_lines,
            fromfile=f'{filepath} (original)',
            tofile=f'{filepath} (fixed)',
        )
        print()
        sys.stdout.writelines(diff)

    if not check_only and not show_diff and result != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(result)
        print(f"  Fixed {total_fixed} box(es) in-place.")

    if check_only:
        print(f"  {total_fixed} box(es) need fixing.")

    return total_fixed


def process_path(path, check_only=False, show_diff=False, verbose=False):
    """Process a file or directory. Returns total boxes with issues."""
    path = Path(path)
    total = 0

    if path.is_file():
        total += process_file(str(path), check_only, show_diff, verbose)
    elif path.is_dir():
        md_files = sorted(path.rglob('*.md'))
        if not md_files:
            print(f"No markdown files found in {path}")
            return 0
        if verbose:
            print(f"Scanning {len(md_files)} markdown file(s) in {path}")
        for md_file in md_files:
            total += process_file(str(md_file), check_only, show_diff, verbose)
    else:
        print(f"Error: {path} not found", file=sys.stderr)
        return 1

    return total


def main():
    parser = argparse.ArgumentParser(
        description='ASCII Guard - Fix and validate ASCII box-drawing alignment in markdown files.'
    )
    parser.add_argument('paths', nargs='+', help='Markdown file(s) or directory to process')
    parser.add_argument('--check', action='store_true',
                        help='Check only, do not modify files')
    parser.add_argument('--diff', action='store_true',
                        help='Show diff only, do not modify files')
    parser.add_argument('--verbose', '-v', action='store_true',
                        help='Verbose output')
    args = parser.parse_args()

    total = 0
    for p in args.paths:
        total += process_path(p, check_only=args.check, show_diff=args.diff, verbose=args.verbose)

    if total == 0:
        print("\nAll boxes properly aligned.")
    elif args.check:
        print(f"\n{total} box(es) need fixing. Run without --check to fix.")
    elif args.diff:
        print(f"\n{total} box(es) need fixing. Run without --diff to fix.")

    sys.exit(1 if (args.check or args.diff) and total > 0 else 0)


if __name__ == '__main__':
    main()
