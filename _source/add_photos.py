"""Add new photos to one listing: makes the two web sizes and lists them in that listing's photo file.

Usage, from the repository root:
  python _source/add_photos.py <listing-folder> "<room label>" photo1.jpg [photo2.jpg ...]

  <listing-folder>  one of the names in _source/data/photos/ without .json,
                    for example views-of-gurabo-a_1173488501243299226
  <room label>      what the photos show, used for alt text, e.g. "Balcony" or "Bedroom"

Each photo is saved as photos/<listing-folder>/<NN>_<room>.jpg (max 1600px) and <NN>_<room>-sm.jpg
(max 640px), numbered after the listing's last photo. Photos stay in their own listing's folder.
Then run: python _source/build_site.py
"""
import json
import os
import re
import sys
from PIL import Image, ImageOps

SOURCE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(SOURCE)
SIZES = [("", 1600, 78), ("-sm", 640, 72)]


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    folder, room, files = sys.argv[1], sys.argv[2], sys.argv[3:]
    manifest_path = os.path.join(SOURCE, "data", "photos", folder + ".json")
    if not os.path.exists(manifest_path):
        sys.exit(f"No listing folder named {folder}. Pick one from _source/data/photos/.")
    manifest = json.load(open(manifest_path, encoding="utf-8"))
    slug = re.sub(r"[^a-z0-9]+", "-", room.lower()).strip("-") or "photo"
    out_dir = os.path.join(SITE, "photos", folder)
    os.makedirs(out_dir, exist_ok=True)
    for src in files:
        n = len(manifest["photos"]) + 1
        stem = f"{n:02d}_{slug}"
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            for suffix, edge, quality in SIZES:
                copy = im.copy()
                copy.thumbnail((edge, edge), Image.LANCZOS)
                copy.save(os.path.join(out_dir, f"{stem}{suffix}.jpg"), "JPEG", quality=quality, optimize=True, progressive=True)
        manifest["photos"].append({"file": stem + ".jpg", "room": room, "label": f"{room} image", "caption": None,
                                   "source_url": None, "md5": None, "identical_in": []})
        print(f"added {stem}.jpg")
    manifest["photo_count"] = len(manifest["photos"])
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print("Now run: python _source/build_site.py")


if __name__ == "__main__":
    main()
