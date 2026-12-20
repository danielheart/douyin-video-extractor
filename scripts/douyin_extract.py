#!/usr/bin/env python3
"""Extract a watermark-free Douyin video URL from share text.

Principle: regex the short link out of the share text, follow the 302 to
get the aweme_id, fetch the work page with a mobile UA, parse the SSR
JSON for play_addr.url_list, and replace `playwm` with `play` to get the
watermark-free CDN URL. No ffmpeg watermark removal involved.
"""
import argparse
import json
import re
import sys
import urllib.request

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
      "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 "
      "Mobile/15E148 Safari/604.1")
URL_RE = re.compile(r"https?://[^\s，。；、\"'<>]+")


def fetch(url, follow=True):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    opener = urllib.request.build_opener(
        urllib.request.HTTPRedirectHandler() if follow else _NoRedirect())
    with opener.open(req, timeout=30) as resp:
        return resp.status, resp.headers, resp.read().decode("utf-8", "ignore")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def resolve_aweme_id(text):
    m = URL_RE.search(text)
    if not m:
        raise ValueError("分享文案里没找到链接")
    url = m.group(0)
    idm = re.search(r"/video/(\d+)", url)
    if idm:
        return idm.group(1), url
    try:
        fetch(url, follow=False)
    except urllib.error.HTTPError as e:
        loc = e.headers.get("Location", "")
        idm = re.search(r"/video/(\d+)", loc)
        if idm:
            return idm.group(1), loc
    # fall back: follow and inspect final page
    _, _, body = fetch(url)
    idm = re.search(r'"aweme_id"\s*:\s*"(\d+)"', body)
    if idm:
        return idm.group(1), url
    raise ValueError("没能从链接解析出作品 ID")


def find_play_urls(node, out):
    if isinstance(node, dict):
        pa = node.get("play_addr")
        if isinstance(pa, dict):
            for u in pa.get("url_list") or []:
                out.append(u)
        for v in node.values():
            find_play_urls(v, out)
    elif isinstance(node, list):
        for v in node:
            find_play_urls(v, out)


def extract(text):
    aweme_id, page_url = resolve_aweme_id(text)
    _, _, body = fetch(f"https://www.iesdouyin.com/share/video/{aweme_id}/")
    urls = []
    for blob in re.findall(r"<script[^>]*>(.*?)</script>", body, re.S):
        blob = blob.strip()
        if "play_addr" not in blob:
            continue
        for candidate in (blob, blob[blob.find("{"):blob.rfind("}") + 1]):
            try:
                find_play_urls(json.loads(candidate), urls)
                break
            except Exception:
                continue
    if not urls:  # last resort: raw regex over the page
        urls = re.findall(r"https?://[^\"'\\ ]*playwm[^\"'\\ ]*", body)
    if not urls:
        raise ValueError("页面里没解析到播放地址，抖音可能改版或触发风控")
    clean = []
    for u in urls:
        u = u.replace("\\u002F", "/").replace("playwm", "play")
        if u not in clean:
            clean.append(u)
    desc = re.search(r'"desc"\s*:\s*"([^"]*)"', body)
    author = re.search(r'"nickname"\s*:\s*"([^"]*)"', body)
    return {
        "aweme_id": aweme_id,
        "page_url": page_url,
        "desc": desc.group(1) if desc else "",
        "author": author.group(1) if author else "",
        "video_urls": clean,
    }


def safe_filename(desc, author, ext=".mp4"):
    base = re.sub(r"#\S+", "", desc or "").strip()
    base = re.sub(r'[\\/:*?"<>|]', "", base)[:40].strip() or "douyin-video"
    if author:
        base = f"{base}_{re.sub(r'[\\\\/:*?\"<>|]', '', author)}"
    return base + ext


def main():
    ap = argparse.ArgumentParser(description="抖音去水印提取")
    ap.add_argument("text", help="抖音分享文案或链接")
    ap.add_argument("--download", metavar="DIR", help="下载视频到该目录")
    args = ap.parse_args()
    try:
        result = extract(args.text)
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
        return 1
    if args.download:
        import os
        os.makedirs(args.download, exist_ok=True)
        name = safe_filename(result["desc"], result["author"])
        path = os.path.join(args.download, name)
        req = urllib.request.Request(result["video_urls"][0],
                                     headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=120) as r, open(path, "wb") as f:
            f.write(r.read())
        result["saved_to"] = path
    print(json.dumps({"ok": True, **result}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
