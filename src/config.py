"""Shared configuration, paths and manifest helpers."""
import json
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
ORIGINAL = DATA / "original"
GENERATED = DATA / "generated"
MODEL_DIR = DATA / "model"
MANIFEST = DATA / "manifest.json"
APPROVED = DATA / "approved.json"

SHOPIFY_STORE = os.getenv("SHOPIFY_STORE", "")  # e.g. my-shop.myshopify.com
SHOPIFY_TOKEN = os.getenv("SHOPIFY_TOKEN", "")
SHOPIFY_API_VERSION = os.getenv("SHOPIFY_API_VERSION", "2024-10")
ARK_API_KEY = os.getenv("ARK_API_KEY", "")
ARK_MODEL = os.getenv("ARK_MODEL", "doubao-seedream-4-0-250828")
ARK_BASE = os.getenv("ARK_BASE", "https://ark.cn-beijing.volces.com/api/v3")

for d in (ORIGINAL, GENERATED, MODEL_DIR):
    d.mkdir(parents=True, exist_ok=True)


def load_manifest() -> dict:
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text())
    return {}


def save_manifest(m: dict) -> None:
    MANIFEST.write_text(json.dumps(m, ensure_ascii=False, indent=2))


def require(name: str, value: str) -> None:
    if not value:
        raise SystemExit(f"Missing env var {name}. See .env.example / README.")
