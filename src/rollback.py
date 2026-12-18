"""Roll back: move the original image back to position 0 and delete the AI image.

Usage: python -m src.rollback --id 123456   |   python -m src.rollback --all
"""
import argparse

from . import config, shopify_client


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", default="")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    m = config.load_manifest()
    ids = [k for k, e in m.items() if e.get("status") == "published"] if a.all else [a.id]
    for pid in ids:
        e = m[pid]
        try:
            shopify_client.move_to_first(e["product_gid"], e["original_media_id"])
            shopify_client.delete_media(e["product_gid"], e["new_media_id"])
            e["status"] = "rolled_back"
            print("rolled back", pid)
        except Exception as ex:
            print("FAILED", pid, ex)
        config.save_manifest(m)


if __name__ == "__main__":
    main()
