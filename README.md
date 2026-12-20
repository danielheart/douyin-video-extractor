# douyin-video-extractor

抖音去水印提取 skill：粘贴整段抖音分享文案，提取无水印原视频直链，可直接下载。

## 原理

小程序式「去水印」本质是接口解析，不是 FFmpeg 擦水印：

1. 正则从分享文案抠出短链 `v.douyin.com/...`
2. 跟随 302 跳转，从 Location 取得作品 `aweme_id`
3. 用移动端 UA 请求分享页 `iesdouyin.com/share/video/<aweme_id>/`
4. 解析 SSR JSON 的 `video.play_addr.url_list`
5. 把 URL 里的 `playwm` 换成 `play`，即无水印 CDN 直链

## 用法

```bash
python3 scripts/douyin_extract.py '<整段抖音分享文案或链接>'
python3 scripts/douyin_extract.py '<分享文案>' --download <目录>
```

输出 JSON：作品 ID、文案、作者、无水印直链；下载文件命名为「文案_作者.mp4」。

仅用 Python 标准库，无第三方依赖。抖音改版或风控可能使解析失效。仅提取你有权使用的内容，转载请尊重原作者版权。
