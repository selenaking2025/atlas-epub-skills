from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from .models import Chapter, Part

TOC_MODES = ("chronological", "logical")


@dataclass
class TocBuildResult:
    mode: str
    chapters: list[Chapter]
    parts: list[Part]


def normalize_toc_mode(mode: str | None) -> str:
    value = (mode or "chronological").strip().lower()
    if value not in TOC_MODES:
        raise ValueError(f"toc_mode must be one of: {', '.join(TOC_MODES)}")
    return value


def build_toc_structure(chapters: list[Chapter], mode: str = "chronological", language: str = "zh-CN") -> TocBuildResult:
    mode = normalize_toc_mode(mode)
    ordered = sorted(chapters, key=lambda ch: ch.order or 0)
    if mode == "chronological":
        return TocBuildResult(mode=mode, chapters=ordered, parts=[])
    return TocBuildResult(mode=mode, chapters=[], parts=group_chapters_logically(ordered, language=language))


def _is_zh(language: str) -> bool:
    return (language or "").lower().startswith("zh")


def _signals(chapter: Chapter) -> str:
    return " ".join([chapter.title, chapter.summary, chapter.markdown[:1200]]).lower()


def _classify(chapter: Chapter, language: str) -> tuple[str, int]:
    text = _signals(chapter)
    zh = _is_zh(language)
    groups = [
        (
            "第一部分：背景与基础" if zh else "Part I: Foundations",
            10,
            ["intro", "introduction", "overview", "background", "basic", "foundation", "why", "入门", "基础", "背景", "概览", "为什么", "定义"],
        ),
        (
            "第二部分：方法与流程" if zh else "Part II: Methods and Workflows",
            20,
            ["method", "workflow", "process", "pipeline", "how", "guide", "操作", "方法", "流程", "工作流", "步骤", "实践", "如何"],
        ),
        (
            "第三部分：工具与实现" if zh else "Part III: Tools and Implementation",
            30,
            ["tool", "code", "implementation", "api", "script", "architecture", "工具", "代码", "实现", "架构", "接口", "脚本", "系统"],
        ),
        (
            "第四部分：出版与交付" if zh else "Part IV: Publishing and Delivery",
            40,
            ["publish", "epub", "book", "cover", "release", "delivery", "出版", "发布", "电子书", "封面", "交付", "目录"],
        ),
    ]
    for title, rank, keywords in groups:
        if any(keyword in text for keyword in keywords):
            return title, rank
    return ("核心内容" if zh else "Core Material", 50)


def group_chapters_logically(chapters: Iterable[Chapter], language: str = "zh-CN") -> list[Part]:
    buckets: dict[str, list[Chapter]] = {}
    order: dict[str, int] = {}
    for chapter in chapters:
        title, rank = _classify(chapter, language)
        buckets.setdefault(title, []).append(chapter)
        order.setdefault(title, rank)
    parts: list[Part] = []
    for title in sorted(buckets, key=lambda key: order[key]):
        parts.append(Part(title=title, chapters=buckets[title]))
    return parts
