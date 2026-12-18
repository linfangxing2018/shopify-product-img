"""Fetch all products + main images, back up originals, write manifest.json.

Read-only against Shopify. Safe to re-run (skips already downloaded files).
Usage: python -m src.fetch [--limit N]
"""
import argparse

import requests

from . import config, shopify_client


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="only first N products")
    args = ap.parse_args()

    manifest = config.load_manifest()
    n = 0
    for p in shopify_client.iter_products():
        media = [m for m in p["media"]["nodes"] if m.get("image")]
        if not media:
            continue
        main_img = media[0]
        pid = p["id"].split("/")[-1]
        path = config.ORIGINAL / f"{pid}.jpg"
        if not path.exists():
            r = requests.get(main_img["image"]["url"], timeout=60)
            r.raise_for_status()
            path.write_bytes(r.content)
        entry = manifest.setdefault(pid, {})
        entry.update({
            "product_gid": p["id"], "title": p["title"],
            "category": p.get("productType") or "",
            "original_media_id": main_img["id"],
            "original_path": str(path.relative_to(config.ROOT)),
        })
        entry.setdefault("status", "fetched")
        n += 1
        if args.limit and n >= args.limit:
            break
    config.save_manifest(manifest)
    print(f"Fetched {n} products; manifest has {len(manifest)} entries.")


if __name__ == "__main__":
    main()
