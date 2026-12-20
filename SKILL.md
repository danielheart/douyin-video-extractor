# Douyin Video Extractor（抖音去水印提取）

Use when the user pastes Douyin share text or a Douyin link and wants the
original / watermark-free video, its direct CDN URL, author, caption, or
to download it. Also use to explain how WeChat mini-program Douyin
watermark removal works.

## How it works

Mini-program "watermark removal" is interface parsing, not ffmpeg
erasing pixels:

1. Regex the short link (`v.douyin.com/...`) out of the share text.
2. Follow the 302 redirect; the Location carries the `aweme_id`.
3. Fetch the share page `https://www.iesdouyin.com/share/video/<aweme_id>/`
   with a mobile User-Agent (the desktop `douyin.com/video/<id>` page no
   longer embeds the play address in SSR JSON).
4. Parse the SSR JSON for `video.play_addr.url_list`.
5. Replace `playwm` with `play` in the URL: that is the watermark-free
   CDN direct link. Download it as-is.

Parsing must run server-side / in a script, not in a web page (CORS).
Douyin redesigns and risk control can break the rules at any time; if
parsing returns nothing, say so plainly instead of inventing a link.

## Run it

```bash
python3 scripts/douyin_extract.py '<整段抖音分享文案或链接>'
python3 scripts/douyin_extract.py '<分享文案>' --download <目录>
```

Output JSON: `aweme_id`, `desc`, `author`, `video_urls` (watermark-free
direct links), and `saved_to` when downloading. Downloaded files are
named human-readably: `文案_作者.mp4` (hashtags, links and illegal
characters stripped, lowercase `.mp4`).

## Notes

- Original quality can be very large (4K vertical, tens of MB); offer a
  smaller ratio when the user only needs to save/share quickly.
- iOS web pages cannot silently write to the photo album; hand the file
  to the system share sheet and let the user pick "存储视频".
- Only extract content the user has the right to use; respect the
  original author's copyright when reposting.
