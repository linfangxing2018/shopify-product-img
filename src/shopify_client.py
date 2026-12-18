"""Minimal Shopify Admin GraphQL client."""
import time
from pathlib import Path

import requests

from . import config


def gql(query: str, variables: dict | None = None) -> dict:
    config.require("SHOPIFY_STORE", config.SHOPIFY_STORE)
    config.require("SHOPIFY_TOKEN", config.SHOPIFY_TOKEN)
    url = f"https://{config.SHOPIFY_STORE}/admin/api/{config.SHOPIFY_API_VERSION}/graphql.json"
    for attempt in range(5):
        r = requests.post(
            url,
            json={"query": query, "variables": variables or {}},
            headers={"X-Shopify-Access-Token": config.SHOPIFY_TOKEN},
            timeout=60,
        )
        if r.status_code == 429:
            time.sleep(2 * (attempt + 1))
            continue
        r.raise_for_status()
        data = r.json()
        if data.get("errors"):
            if any("THROTTLED" in str(e) for e in data["errors"]):
                time.sleep(2 * (attempt + 1))
                continue
            raise RuntimeError(data["errors"])
        return data["data"]
    raise RuntimeError("Shopify request kept failing (throttled)")


PRODUCTS_Q = """
query($cursor: String) {
  products(first: 50, after: $cursor) {
    pageInfo { hasNextPage endCursor }
    nodes {
      id title productType
      media(first: 20) { nodes { id ... on MediaImage { image { url } } } }
    }
  }
}"""


def iter_products():
    cursor = None
    while True:
        d = gql(PRODUCTS_Q, {"cursor": cursor})["products"]
        yield from d["nodes"]
        if not d["pageInfo"]["hasNextPage"]:
            return
        cursor = d["pageInfo"]["endCursor"]


STAGED_Q = """
mutation($input: [StagedUploadInput!]!) {
  stagedUploadsCreate(input: $input) {
    stagedTargets { url resourceUrl parameters { name value } }
    userErrors { message }
  }
}"""

CREATE_MEDIA_Q = """
mutation($productId: ID!, $media: [CreateMediaInput!]!) {
  productCreateMedia(productId: $productId, media: $media) {
    media { id status }
    mediaUserErrors { message }
  }
}"""

REORDER_Q = """
mutation($id: ID!, $moves: [MoveInput!]!) {
  productReorderMedia(id: $id, moves: $moves) {
    job { id }
    mediaUserErrors { message }
  }
}"""

DELETE_Q = """
mutation($productId: ID!, $mediaIds: [ID!]!) {
  productDeleteMedia(productId: $productId, mediaIds: $mediaIds) {
    deletedMediaIds
    mediaUserErrors { message }
  }
}"""

MEDIA_STATUS_Q = """
query($id: ID!) { node(id: $id) { ... on MediaImage { status } } }"""


def upload_local_image(path: Path) -> str:
    """Upload a local file to Shopify staging, return resourceUrl."""
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    d = gql(STAGED_Q, {"input": [{
        "resource": "IMAGE", "filename": path.name, "mimeType": mime,
        "httpMethod": "POST", "fileSize": str(path.stat().st_size),
    }]})["stagedUploadsCreate"]
    if d["userErrors"]:
        raise RuntimeError(d["userErrors"])
    t = d["stagedTargets"][0]
    form = {p["name"]: p["value"] for p in t["parameters"]}
    with open(path, "rb") as f:
        r = requests.post(t["url"], data=form, files={"file": (path.name, f, mime)}, timeout=120)
    r.raise_for_status()
    return t["resourceUrl"]


def add_image(product_id: str, path: Path, alt: str = "") -> str:
    """Attach image to product (appended at end), wait until READY, return media id."""
    src = upload_local_image(path)
    d = gql(CREATE_MEDIA_Q, {"productId": product_id, "media": [
        {"originalSource": src, "mediaContentType": "IMAGE", "alt": alt}]})["productCreateMedia"]
    if d["mediaUserErrors"]:
        raise RuntimeError(d["mediaUserErrors"])
    mid = d["media"][0]["id"]
    for _ in range(30):
        st = gql(MEDIA_STATUS_Q, {"id": mid})["node"]["status"]
        if st == "READY":
            return mid
        if st == "FAILED":
            raise RuntimeError("Shopify media processing failed")
        time.sleep(2)
    raise RuntimeError("Timed out waiting for media")


def move_to_first(product_id: str, media_id: str) -> None:
    d = gql(REORDER_Q, {"id": product_id, "moves": [{"id": media_id, "newPosition": "0"}]})
    errs = d["productReorderMedia"]["mediaUserErrors"]
    if errs:
        raise RuntimeError(errs)


def delete_media(product_id: str, media_id: str) -> None:
    d = gql(DELETE_Q, {"productId": product_id, "mediaIds": [media_id]})
    errs = d["productDeleteMedia"]["mediaUserErrors"]
    if errs:
        raise RuntimeError(errs)
