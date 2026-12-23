#!/usr/bin/env python3
"""Posta 1 notícia no Bluesky (NO PLAY! sports), com card quando há foto.

Roda no GitHub Actions. Segredos só nos Secrets do repositório:
  BSKY_HANDLE        ex.: noplaysports.bsky.social (sem @)
  BSKY_APP_PASSWORD  senha de aplicativo do Bluesky (xxxx-xxxx-xxxx-xxxx)

Entradas (inputs do workflow, via variáveis de ambiente):
  POST_TITLE, POST_TEXT, POST_LINK, POST_PHOTO_URL, POST_CATEGORY

Sem foto aproveitável, posta só texto. Se o link já estiver nos posts
recentes da conta, não posta de novo.
"""

import io
import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone

PDS = "https://bsky.social"
HERE = os.path.dirname(os.path.abspath(__file__))


def call(path, payload=None, token=None, raw=None, content_type="application/json"):
    data = raw if raw is not None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{PDS}/xrpc/{path}",
        data=data,
        headers={"Content-Type": content_type},
        method="POST",
    )
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def already_posted(handle, link):
    if not link:
        return False
    url = (
        "https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed"
        f"?actor={handle}&limit=50"
    )
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            feed = json.loads(resp.read().decode("utf-8")).get("feed", [])
    except Exception:
        return False
    for item in feed:
        record = item.get("post", {}).get("record", {})
        if link in (record.get("text") or ""):
            return True
        for facet in record.get("facets") or []:
            for feat in facet.get("features") or []:
                if feat.get("uri") == link:
                    return True
    return False


def build_text(title, text, link):
    body = (text or title or "").strip()
    if link and link not in body:
        body = f"{body}\n\n{link}" if body else link
    # Limite do Bluesky: 300 grafemas. Corta o miolo, nunca o link final.
    if len(body) > 300:
        if link and body.endswith(link):
            keep = 300 - len(link) - 5
            body = body[:keep].rstrip() + "…\n\n" + link
        else:
            body = body[:299].rstrip() + "…"
    facets = []
    if link and link in body:
        start = len(body[: body.index(link)].encode("utf-8"))
        facets.append(
            {
                "index": {
                    "byteStart": start,
                    "byteEnd": start + len(link.encode("utf-8")),
                },
                "features": [{"$type": "app.bsky.richtext.facet#link", "uri": link}],
            }
        )
    return body, facets


def compose_card(photo_url, title, category):
    out = "/tmp/card-bluesky.jpg"
    result = subprocess.run(
        [
            sys.executable,
            os.path.join(HERE, "compose_card.py"),
            "--photo", photo_url,
            "--title", title,
            "--category", category or "Notícia",
            "--out", out,
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if result.returncode != 0:
        print(f"card falhou, vai só texto: {result.stderr.strip()}", file=sys.stderr)
        return None
    with open(out, "rb") as fh:
        data = fh.read()
    # Limite de imagem do Bluesky: 2 MB. O card 1638x2048 em JPEG fica bem abaixo.
    return data if len(data) <= 1_900_000 else None


def main():
    handle = os.environ["BSKY_HANDLE"].strip().lstrip("@")
    app_password = os.environ["BSKY_APP_PASSWORD"].strip()
    title = os.environ.get("POST_TITLE", "").strip()
    text = os.environ.get("POST_TEXT", "").strip()
    link = os.environ.get("POST_LINK", "").strip()
    photo_url = os.environ.get("POST_PHOTO_URL", "").strip()
    category = os.environ.get("POST_CATEGORY", "").strip()

    if not title and not text:
        print("sem título/texto, nada a postar", file=sys.stderr)
        return 1
    if already_posted(handle, link):
        print("link já postado no Bluesky, pulando")
        return 0

    session = call(
        "com.atproto.server.createSession",
        {"identifier": handle, "password": app_password},
    )
    token, did = session["accessJwt"], session["did"]

    body, facets = build_text(title, text, link)
    record = {
        "$type": "app.bsky.feed.post",
        "text": body,
        "createdAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "langs": ["pt-BR"],
    }
    if facets:
        record["facets"] = facets

    if photo_url:
        card = compose_card(photo_url, title or body[:90], category)
        if card:
            blob = call(
                "com.atproto.repo.uploadBlob",
                token=token,
                raw=card,
                content_type="image/jpeg",
            )["blob"]
            record["embed"] = {
                "$type": "app.bsky.embed.images",
                "images": [
                    {
                        "alt": title or "NO PLAY! sports",
                        "image": blob,
                        "aspectRatio": {"width": 1638, "height": 2048},
                    }
                ],
            }

    result = call(
        "com.atproto.repo.createRecord",
        {
            "repo": did,
            "collection": "app.bsky.feed.post",
            "record": record,
        },
        token=token,
    )
    rkey = result["uri"].rsplit("/", 1)[-1]
    print(f"postado: https://bsky.app/profile/{handle}/post/{rkey}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
