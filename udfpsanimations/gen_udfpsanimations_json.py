#!/usr/bin/env python3
# SPDX-FileCopyrightText: crDroid Android Project
# SPDX-License-Identifier: Apache-2.0
"""
Builds udfpsanimations/udfpsanimations.json for the Theme Store UDFPS animations picker.

Run from the repo root:  python3 udfpsanimations/gen_udfpsanimations_json.py
Every .apk in udfpsanimations/ becomes an entry. Each must be an overlay in the
android.theme.customization.udfps_animation category. The package name and version are
read with aapt2 (from $AAPT2 or PATH). Names already in udfpsanimations.json are kept, so
they can be edited by hand; new files default to their overlay label. Each entry also gets
a <name>Preview.webp of the animation's brightest frame, so the picker can show it before the
overlay is downloaded. Needs Pillow.
"""
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

from PIL import Image

DIR = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(DIR, "udfpsanimations.json")
CATEGORY = "android.theme.customization.udfps_animation"
MAX_BYTES = 16 * 1024 * 1024
SAFE = re.compile(r"^[A-Za-z0-9._-]+$")
PREVIEW_SUFFIX = "Preview.webp"
PREVIEW_PX = 320
SCORE_PX = 64


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def manifest(aapt2, path):
    out = subprocess.run([aapt2, "dump", "xmltree", "--file", "AndroidManifest.xml", path],
                         capture_output=True, text=True, check=True).stdout

    package = re.search(r'\bpackage="([^"]+)"', out)
    label = re.search(r'android:label\(0x[0-9a-f]+\)="[^"]*" \(Raw: "([^"]*)"\)', out)
    version = re.search(r'android:versionCode\(0x[0-9a-f]+\)=(\d+)', out)
    category = re.search(r'android:category\(0x[0-9a-f]+\)="([^"]*)"', out)
    return {
        "package": package.group(1) if package else None,
        "label": label.group(1) if label else None,
        "versionCode": int(version.group(1)) if version else 1,
        "category": category.group(1) if category else None,
    }


def frames(aapt2, path):
    """Zip paths of the udfps_animation frames, in order."""
    res = subprocess.run([aapt2, "dump", "resources", path],
                         capture_output=True, text=True, check=True).stdout
    files, cur = {}, None
    for line in res.splitlines():
        m = re.match(r"\s+resource (0x[0-9a-f]+) drawable/\w+", line)
        if m:
            cur = int(m.group(1), 16)
            continue
        m = re.match(r"\s+\([^)]*\) \(file\) (\S+)", line)
        if m and cur is not None:
            files[cur] = m.group(1)
    xml = subprocess.run([aapt2, "dump", "xmltree", "--file", "res/drawable/udfps_animation.xml",
                          path], capture_output=True, text=True, check=True).stdout
    ids = re.findall(r":drawable\(0x[0-9a-f]+\)=@(0x[0-9a-f]+)", xml)
    return [files[int(i, 16)] for i in ids]


def brightness(image):
    data = image.resize((SCORE_PX, SCORE_PX), Image.BILINEAR).tobytes()
    return sum(data[i + 3] * max(data[i:i + 3]) for i in range(0, len(data), 4))


def write_preview(aapt2, path, target):
    with zipfile.ZipFile(path) as z:
        images = [Image.open(io.BytesIO(z.read(f))).convert("RGBA")
                  for f in frames(aapt2, path)]
    if not images:
        sys.exit(f"{os.path.basename(path)}: no udfps_animation frames")
    best = max(images, key=brightness)
    best.thumbnail((PREVIEW_PX, PREVIEW_PX), Image.LANCZOS)
    best.save(target, "WEBP", quality=90, method=6)


def main():
    aapt2 = os.environ.get("AAPT2") or shutil.which("aapt2")
    if not aapt2:
        sys.exit("aapt2 not found; set AAPT2 or add it to PATH")

    known = {}
    if os.path.isfile(INDEX):
        with open(INDEX) as f:
            known = {e["file"]: e for e in json.load(f).get("udfpsanimations", [])}

    entries = []
    packages = set()
    previews = set()
    for file in sorted(os.listdir(DIR), key=str.lower):
        base, ext = os.path.splitext(file)
        if ext.lower() != ".apk":
            continue
        path = os.path.join(DIR, file)
        size = os.path.getsize(path)
        if not SAFE.match(file) or file.startswith("."):
            sys.exit(f"{file}: use only letters, digits, '.', '_' and '-' in the name")
        if size > MAX_BYTES:
            sys.exit(f"{file}: {size} bytes is over the 16 MiB limit")
        info = manifest(aapt2, path)
        if info["category"] != CATEGORY:
            sys.exit(f"{file}: overlay category is {info['category']}, expected {CATEGORY}")
        if not info["package"] or info["package"] in packages:
            sys.exit(f"{file}: missing or duplicate package name {info['package']}")
        packages.add(info["package"])
        preview = re.sub(r"Overlay$", "", base) + PREVIEW_SUFFIX
        write_preview(aapt2, path, os.path.join(DIR, preview))
        previews.add(preview)
        old = known.get(file, {})
        entries.append({
            "id": re.sub(r"^udfpsanimation|overlay$", "", base.lower()) or base.lower(),
            "name": old.get("name") or info["label"] or base,
            "package": info["package"],
            "versionCode": info["versionCode"],
            "file": file,
            "size": size,
            "sha256": sha256(path),
            "preview": {
                "file": preview,
                "size": os.path.getsize(os.path.join(DIR, preview)),
                "sha256": sha256(os.path.join(DIR, preview)),
            },
        })

    for file in os.listdir(DIR):
        if file.endswith(PREVIEW_SUFFIX) and file not in previews:
            os.remove(os.path.join(DIR, file))

    with open(INDEX, "w") as f:
        json.dump({"version": 1, "udfpsanimations": entries}, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"Wrote {len(entries)} entries to {INDEX}")


if __name__ == "__main__":
    main()
