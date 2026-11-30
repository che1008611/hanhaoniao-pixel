# 《寒号鸟》华丽像素风音乐剧

<img src="examples/readme-preview.webp" alt="松鼠与喜鹊像素精灵" width="100%">

像素风竖屏音乐剧：逻辑画幅 `270×480`，`×4` 最近邻放大到 `1080×1920`，30fps。

## 运行

```bash
python -m http.server 8080
```

打开 `http://127.0.0.1:8080/`。Windows 也可以直接运行 `启动预览.cmd`。

## 目录

| 路径 | 内容 |
|---|---|
| `index.html` | 预览入口 |
| `src/engine.js` | 像素画布、角色、粒子、相机等引擎 |
| `src/scene_cave.js` | 山洞场景 |
| `src_from_user/hanhaoniao-pixel/` | 项目自有素材与生成脚本 |
| `assets/` | 像素字体等轻量素材 |
| `tools/` | 预览服务器与渲染脚本 |

## 关键规则

- 顶部标题只在开场 `0.8s–6.2s` 出现一次，之后完全退场。
- 底部歌词只在有人声演唱时显示；前奏、间奏、尾奏隐藏。
- 口型遵守 `LEAD = 0.18s`：静音与旁白时闭嘴，独唱/对白时按真实人声 RMS 四态开合。
- 不使用与故事无关的元标签。

## 未包含

- `out/` 渲染产物、预览视频。
- `src_from_user/hypit/` 第三方 Hypit 引擎；如需完整跑通，请按上游项目获取。

## 许可证

代码与文档采用 MIT License，见 `LICENSE`。
第三方引擎、字体、素材按各自来源授权。