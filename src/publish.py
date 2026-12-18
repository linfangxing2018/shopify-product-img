"""Publish approved images to Shopify. Dry-run by default.

New image is uploaded and moved to position 0 (main). The ORIGINAL image stays on the product
(as a secondary image) and is also backed up in data/original/.
Usage:
  python -m src.publish                 # dry run, prints plan
  python -m src.publish --apply --limit 2
"""
import argparse

from . import config, shopify_client


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()

    m = config.load_manifest()
    todo = [(k, e) for k, e in m.items() if e.get("status") == "approved"]
    if a.limit:
        todo = todo[: a.limit]
    print(f"{len(todo)} approved products. Mode: {'APPLY' if a.apply else 'DRY-RUN'}")
    for pid, e in todo:
        print(f"- {pid} {e['title']}: {e['generated_path']}")
        if not a.apply:
            continue
        try:
            mid = shopify_client.add_image(e["product_gid"], config.ROOT / e["generated_path"], alt=e["title"])
            shopify_client.move_to_first(e["product_gid"], mid)
            e.update(status="published", new_media_id=mid)
        except Exception as ex:
            e.update(status="publish_failed", error=str(ex))
            print("  FAILED:", ex)
        config.save_manifest(m)
    if not a.apply:
        print("Dry run only. Re-run with --apply to upload.")


if __name__ == "__main__":
    main()
