from __future__ import annotations

import argparse
import json
from pathlib import Path
from .models import BookBrief
from .utils import split_csv, slugify, read_json, ensure_dir, write_json
from .pipeline import list_styles_data, write_style_recommendations, generate_covers


def build_brief_from_args(args) -> BookBrief:
    if getattr(args, "brief", None):
        data = read_json(args.brief)
        # CLI args override brief file only when provided.
        for key in [
            "title", "subtitle", "author", "genre", "language", "synopsis", "audience", "tone", "format",
            "title_zh", "subtitle_zh", "author_zh", "title_en", "subtitle_en", "author_en", "series", "publisher",
        ]:
            value = getattr(args, key, None)
            if value:
                data[key] = value
        if getattr(args, "keywords", None):
            data["keywords"] = split_csv(args.keywords)
        if getattr(args, "negative_elements", None):
            data["negative_elements"] = split_csv(args.negative_elements)
        return BookBrief.from_dict(data)
    return BookBrief(
        title=args.title,
        subtitle=args.subtitle or "",
        author=args.author or "",
        genre=args.genre or "nonfiction",
        language=args.language or "zh-CN",
        synopsis=args.synopsis or "",
        audience=args.audience or "general readers",
        tone=args.tone or "premium, intelligent, memorable",
        keywords=split_csv(args.keywords),
        title_zh=args.title_zh or "",
        subtitle_zh=args.subtitle_zh or "",
        author_zh=args.author_zh or "",
        title_en=args.title_en or "",
        subtitle_en=args.subtitle_en or "",
        author_en=args.author_en or "",
        format=args.format or "ebook-cover",
        series=args.series or "",
        publisher=args.publisher or "",
        negative_elements=split_csv(args.negative_elements),
    )


def add_brief_args(parser: argparse.ArgumentParser, require_title: bool = True) -> None:
    parser.add_argument("--brief", help="Path to brief.json. CLI fields override matching brief fields.")
    parser.add_argument("--title", required=require_title, help="Book title. For bilingual projects, also use --title-zh/--title-en.")
    parser.add_argument("--subtitle", default=None, help="Book subtitle.")
    parser.add_argument("--author", default=None, help="Author name.")
    parser.add_argument("--genre", default=None, help="Book genre, e.g. sci-fi, business, literary, thriller.")
    parser.add_argument("--language", default=None, choices=["zh-CN", "zh", "en", "en-US"], help="Cover text language mode.")
    parser.add_argument("--synopsis", default=None, help="Short book synopsis.")
    parser.add_argument("--audience", default=None, help="Target readers.")
    parser.add_argument("--tone", default=None, help="Cover tone.")
    parser.add_argument("--keywords", default=None, help="Comma-separated keywords.")
    parser.add_argument("--title-zh", default=None, help="Chinese title for Chinese covers.")
    parser.add_argument("--subtitle-zh", default=None, help="Chinese subtitle for Chinese covers.")
    parser.add_argument("--author-zh", default=None, help="Chinese author name for Chinese covers.")
    parser.add_argument("--title-en", default=None, help="English title for English covers.")
    parser.add_argument("--subtitle-en", default=None, help="English subtitle for English covers.")
    parser.add_argument("--author-en", default=None, help="English author name for English covers.")
    parser.add_argument("--format", default=None, choices=["ebook-cover", "print-front-cover", "full-wrap-cover", "square-preview", "social-preview", "wechat-cover"])
    parser.add_argument("--series", default=None)
    parser.add_argument("--publisher", default=None)
    parser.add_argument("--negative-elements", default=None, help="Comma-separated elements to avoid.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AI-native book cover generation skill")
    sub = parser.add_subparsers(dest="command", required=True)

    list_p = sub.add_parser("list-styles", help="List available book cover styles")
    list_p.add_argument("--json", action="store_true")

    rec_p = sub.add_parser("recommend-styles", help="Recommend styles before final generation")
    add_brief_args(rec_p, require_title=False)
    rec_p.add_argument("--output-dir", default="")
    rec_p.add_argument("--limit", type=int, default=4)

    gen_p = sub.add_parser("generate", help="Generate final cover images with selected style")
    add_brief_args(gen_p, require_title=False)
    gen_p.add_argument("--style", default="", help="Required selected style ID. Use recommend-styles first.")
    gen_p.add_argument("--concepts", type=int, default=3)
    gen_p.add_argument("--provider", default="mock", choices=["mock", "openai", "gemini", "openai-compatible"])
    gen_p.add_argument("--model", default="")
    gen_p.add_argument("--base-url", default="", help="Optional custom API base URL for openai or openai-compatible providers (overrides OPENAI_BASE_URL).")
    gen_p.add_argument("--output-dir", default="")
    gen_p.add_argument("--overwrite", action="store_true")
    gen_p.add_argument("--text-reviews", help="JSON mapping concept IDs to independent visual/OCR review receipts")

    args = parser.parse_args(argv)

    if args.command == "list-styles":
        data = list_styles_data()
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            for style in data:
                print(f"{style['id']} - {style['name']}: {style['summary']}")
        return 0

    if args.command == "recommend-styles":
        brief = build_brief_from_args(args)
        out = Path(args.output_dir or f"outputs/{slugify(brief.title or 'style-recommendations')}")
        result = write_style_recommendations(brief, out, limit=args.limit)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if args.command == "generate":
        brief = build_brief_from_args(args)
        out = Path(args.output_dir or f"outputs/{slugify(brief.title)}")
        style_id = args.style
        if not style_id:
            ensure_dir(out)
            result = write_style_recommendations(brief, out, limit=4)
            result["status"] = "style-selection-required"
            result["message"] = "Choose one of the four recommended style IDs, then run generate --style <style-id>."
            write_json(out / "reports" / "style-selection-required.json", result)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 2
        report = generate_covers(
            brief=brief,
            output_dir=out,
            style_id=style_id,
            concepts_count=args.concepts,
            provider_name=args.provider,
            model=args.model,
            base_url=args.base_url,
            overwrite=args.overwrite,
            text_reviews=read_json(args.text_reviews) if args.text_reviews else None,
        )
        print(json.dumps({"status": report["status"], "ready_for_publication": report["ready_for_publication"], "output_dir": str(out), "report": str(out / 'reports' / 'generation-report.json')}, ensure_ascii=False, indent=2))
        return 1 if report["status"] == "failed" else 0

    parser.error("unknown command")
    return 1
