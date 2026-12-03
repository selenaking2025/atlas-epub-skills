# 封面文字核对

生成报告中的 `structure_valid` 只表示图片可解码且满足最低尺寸。真实封面必须独立读图或 OCR 核对书名、副标题、作者，不可复制 brief 后宣称已经看过图片。

使用 `--text-reviews review.json` 传入按 concept ID 索引的记录。记录中的 `image_sha256` 必须来自实际图片；图片变化后旧审核失效。核对通过才能得到 `ready_for_publication=true`；mock 始终为 false。

```json
{
  "concept-1": {
    "image_sha256": "actual-image-sha256",
    "method": "visual",
    "reviewer": "reviewing-agent-or-person",
    "observed_text": {"title": "实际读到的书名", "subtitle": "实际读到的副标题", "author": "实际读到的作者"}
  }
}
```

concept ID 以实际 generation-report 为准。OCR 有不确定字时先读图确认，不能直接把近似结果标为通过。复用原输出目录和原生成参数提交审核记录即可，不会重复调用模型。更换文字、风格、模型或图片时使用新目录，或用 `--overwrite` 保留历史再生成。
