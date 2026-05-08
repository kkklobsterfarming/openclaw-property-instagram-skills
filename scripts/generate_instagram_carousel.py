#!/usr/bin/env python3
"""Generate Instagram carousel images concurrently via OpenClaw's configured image model.

Workflow requirements:
- Generate slides asynchronously / concurrently for speed.
- Use a polished Singapore property-illustration direction inspired by high-performing
  property-agent Instagram carousels, without copying any creator's exact style.
- Avoid known prompt/text phrases that previously leaked into output.
- Always add a configurable final-slide CTA: "DM me <word> for consultation or advice".
- Before slide generation, do deep research on recent related news/articles so the
  carousel has sharper hooks and practical buyer insights.
- Convert the strongest research-backed “banger” insight into the header/cover slide
  so the post can catch attention from Instagram Explore.
- Add the small username handle “yoursliceofhome” at the top right of every slide.
- Auto-suggest relevant Instagram hashtags, Singapore-first by default.
- Keep research, hooks, advice, and slide framing specific to Singapore buyers, policy,
  housing language, and local property-market context.
- After generation, write a manifest containing each original prompt and a reviewer task
  spec so a separate sub-agent/reviewer can verify every image against its prompt.

Usage:
  python scripts/generate_instagram_carousel.py --topic "New EC rules" --slides slides.json --cta-word echelp
  python scripts/generate_instagram_carousel.py --example > /tmp/slides.json

Note: this script is the durable workflow spec. In live chat, the assistant may call the
first-class image tools directly for generation and then spawn a reviewer sub-agent using
the manifest's review instructions.
"""
from __future__ import annotations

import argparse
import concurrent.futures as futures
import json
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

DEFAULT_MODEL = "openai/gpt-image-2"
DEFAULT_SIZE = "1024x1536"
DEFAULT_QUALITY = "high"
DEFAULT_OUT_DIR = Path("instagram-carousel-output")
DEFAULT_HANDLE = "yoursliceofhome"
DEFAULT_MARKET = "Singapore"
BANNED_PHRASES = [
    "tailored to singapore home buyers",
    "tailored to singaporean home buyers",
    "final slide",
]

BASE_STYLE = (
    "Instagram carousel slide, vertical 4:5 1024x1536. Singapore-context property "
    "advisory content for Singapore home buyers. Polished Singapore property "
    "advisory illustration style inspired by modern local property-agent Instagram "
    "carousels, but do not copy any specific creator, brand, layout, character design, "
    "or trademarked visual identity. Use warm editorial illustrations, friendly human "
    "figures, expressive but professional scenes, clean premium composition, soft cream "
    "backgrounds, deep navy typography, teal and muted gold accents, subtle Singapore "
    "housing context where relevant. Large readable text, safe margins, no logos, no "
    "tiny text, correct spelling, polished Instagram-ready. Include a small, discreet "
    "username handle at the top right of every slide."
)

RESEARCHER_INSTRUCTIONS = (
    "Before writing slides, do extensive deep research with Singapore-specific queries on recent related news articles, "
    "official policy pages, market commentary, and buyer-relevant discussions. Extract "
    "fresh hooks, tension points, risks, opportunities, numbers, policy changes, and "
    "practical implications for potential Singapore home buyers scrolling Instagram. "
    "Use Singapore housing terms and context such as HDB, EC, BTO, MOP, CPF, ABSD, MSR/TDSR, "
    "URA/HDB/MND, OCR/RCR/CCR, new launches, resale, and local affordability constraints where relevant. "
    "Prefer credible sources and recent publication dates. Save sources, dates, URLs, "
    "and distilled insights. Use the insights to make the carousel less generic and "
    "more intriguing, but do not overclaim or present advice as financial/legal advice."
)

COVER_HOOK_INSTRUCTIONS = (
    "After research, identify the single most intriguing, contrarian, urgent, or "
    "buyer-relevant insight. Use it as the cover/header slide so the carousel earns "
    "the swipe from Instagram Explore. The hook should be short, specific, and curiosity-"
    "driven; avoid generic labels like 'New rules explained' when a sharper buyer "
    "tension exists. It must remain accurate and not overclaim."
)

REVIEWER_INSTRUCTIONS = (
    "You are a separate visual QA reviewer. For every generated carousel image, compare "
    "the image against its original prompt. Verify: (1) required text is present and not "
    "polluted by banned phrases, (2) the key visual components requested are present, "
    "(3) it follows the requested non-copying property-illustration direction, (4) the "
    "final slide includes the exact CTA phrase, and (5) it is suitable for Instagram "
    "with readable text and safe margins. Return PASS/FAIL per slide plus concrete fixes."
)

@dataclass(frozen=True)
class Slide:
    number: int
    title: str
    body: str = ""
    visual: str = ""


def clean_text(text: str) -> str:
    out = text
    for phrase in BANNED_PHRASES:
        out = re.sub(re.escape(phrase), "", out, flags=re.IGNORECASE)
    out = re.sub(r"\s+", " ", out).strip()
    return out


def clean_cta_word(word: str) -> str:
    word = re.sub(r"[^A-Za-z0-9_-]+", "", word.strip())
    return word or "plan"


def slugify(value: str, fallback: str = "carousel") -> str:
    value = clean_text(value).lower()
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    return value[:80] or fallback

def fetch_url_text(url: str, timeout: int = 15, max_chars: int = 6000) -> str:
    req = Request(url, headers={"User-Agent": "Mozilla/5.0 OpenClaw carousel research"})
    with urlopen(req, timeout=timeout) as resp:
        raw = resp.read(max_chars * 2)
    text = raw.decode("utf-8", errors="ignore")
    text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_chars]


def duckduckgo_news_search(query: str, max_results: int = 8) -> list[dict[str, str]]:
    """Lightweight research fallback using DuckDuckGo HTML results.

    In live chat, prefer OpenClaw's web_search/web_fetch tools or a researcher sub-agent
    for deeper source quality. This function gives the script a portable research stage.
    """
    url = "https://duckduckgo.com/html/?q=" + quote_plus(query)
    try:
        html = fetch_url_text(url, max_chars=20000)
    except Exception as exc:
        return [{"title": "research_error", "url": "", "snippet": str(exc)}]
    results: list[dict[str, str]] = []
    for m in re.finditer(r'result__a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', html, flags=re.I):
        href = re.sub(r"&amp;", "&", m.group(1))
        title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(2))).strip()
        if title and href:
            results.append({"title": title, "url": href, "snippet": ""})
        if len(results) >= max_results:
            break
    return results


def build_research_brief(topic: str, extra_queries: list[str], max_results: int, market: str = DEFAULT_MARKET) -> dict[str, Any]:
    market = clean_text(market) or DEFAULT_MARKET
    queries = [
        f"{market} property {topic} recent news home buyers HDB EC CPF",
        f"{market} {topic} policy changes buyers implications MND HDB URA",
        f"{market} {topic} affordability first-time buyers property market analysis",
        *[clean_text(q) for q in extra_queries if clean_text(q)],
    ]
    seen: set[str] = set()
    sources: list[dict[str, str]] = []
    for query in queries:
        for item in duckduckgo_news_search(query, max_results=max_results):
            key = item.get("url") or item.get("title", "")
            if not key or key in seen:
                continue
            seen.add(key)
            item["query"] = query
            sources.append(item)
            if len(sources) >= max_results:
                break
        if len(sources) >= max_results:
            break
    return {
        "instructions": RESEARCHER_INSTRUCTIONS,
        "topic": topic,
        "queries": queries,
        "sources": sources,
        "insightPrompt": (
            "Use these sources to identify fresh buyer hooks, practical implications, "
            "risks, tradeoffs, numbers, and contrarian angles before drafting slide text."
        ),
    }


def load_slides(path: Path) -> list[Slide]:
    data = json.loads(path.read_text())
    raw_slides = data.get("slides", data if isinstance(data, list) else [])
    slides: list[Slide] = []
    for i, item in enumerate(raw_slides, 1):
        slides.append(Slide(
            number=int(item.get("number", i)),
            title=clean_text(str(item.get("title", ""))),
            body=clean_text(str(item.get("body", ""))),
            visual=clean_text(str(item.get("visual", ""))),
        ))
    if not slides:
        raise SystemExit("No slides found. Provide JSON with a slides array.")
    return sorted(slides, key=lambda s: s.number)


def add_final_cta(slides: list[Slide], cta_word: str) -> list[Slide]:
    if not slides:
        return slides
    exact_cta = f"DM me {clean_cta_word(cta_word)} for consultation or advice"
    last = slides[-1]
    body = clean_text(last.body)
    if exact_cta.lower() not in body.lower():
        body = clean_text(f"{body} {exact_cta}") if body else exact_cta
    return [*slides[:-1], Slide(last.number, last.title, body, last.visual)]

def infer_cover_hook(topic: str, slides: list[Slide], research_brief: dict[str, Any] | None) -> dict[str, str]:
    """Create a deterministic cover-hook brief for a later researcher/copywriter pass.

    The script cannot reliably synthesize nuanced copy without an LLM, so it records a
    concrete instruction and source context. In live use, the assistant/researcher
    sub-agent should replace slide 1 with the best research-backed hook before generation.
    """
    source_titles = []
    if research_brief:
        source_titles = [clean_text(s.get("title", "")) for s in research_brief.get("sources", []) if s.get("title")]
    existing = slides[0].title if slides else topic
    return {
        "instructions": COVER_HOOK_INSTRUCTIONS,
        "currentCoverTitle": existing,
        "sourceSignals": source_titles[:8],
        "desiredCoverPattern": "Short banger insight / buyer tension / curiosity gap, not a generic topic label",
        "examplesOfDirection": "Examples of form only: 'Your EC exit plan just got longer', 'The 10-year catch most buyers miss', 'This EC change rewards patient buyers'. Do not fabricate specifics beyond sources.",
    }


def build_prompt(topic: str, slide: Slide, is_last: bool, cta_word: str, research_brief: dict[str, Any] | None = None, cover_hook_brief: dict[str, str] | None = None, handle: str = DEFAULT_HANDLE, market: str = DEFAULT_MARKET) -> str:
    safe_handle = clean_text(handle).lstrip("@") or DEFAULT_HANDLE
    parts = [BASE_STYLE, f"Market/context: {clean_text(market) or DEFAULT_MARKET}.", f"Topic: {clean_text(topic)}.", f"Slide {slide.number} of carousel.", f"Place small username handle @{safe_handle} at the top right."]
    parts.append("All advice, terminology, examples and buyer implications must be relevant to Singapore property buyers.")
    if slide.number == 1 and cover_hook_brief:
        parts.append(f"Cover hook requirement: {cover_hook_brief.get('instructions', COVER_HOOK_INSTRUCTIONS)}")
        parts.append(f"Cover hook direction: {cover_hook_brief.get('desiredCoverPattern', 'Use the strongest buyer insight as the header.')}")
    if research_brief:
        source_titles = "; ".join(clean_text(s.get("title", "")) for s in research_brief.get("sources", [])[:5] if s.get("title"))
        if source_titles:
            parts.append(f"Research-informed context from recent related sources: {source_titles}.")
        parts.append("Make the slide insight-led for a scrolling potential home buyer: specific, intriguing, practical, and not generic.")
    if slide.title:
        parts.append(f"Main text: {slide.title}.")
    if slide.body:
        parts.append(f"Supporting text: {slide.body}.")
    if is_last:
        parts.append(f"Mandatory CTA text on this slide: DM me {clean_cta_word(cta_word)} for consultation or advice.")
    if slide.visual:
        parts.append(f"Visual direction: {slide.visual}.")
    return clean_text(" ".join(parts))


def suggest_hashtags(topic: str, research_brief: dict[str, Any] | None, market: str = DEFAULT_MARKET, max_tags: int = 18) -> list[str]:
    """Suggest Singapore-context Instagram hashtags for the carousel caption."""
    slide_blob = ""
    if research_brief and research_brief.get("slidesText"):
        slide_blob = str(research_brief.get("slidesText", ""))
    text = " ".join([topic, market, slide_blob, " ".join(s.get("title", "") for s in (research_brief or {}).get("sources", []))]).lower()
    compact = re.sub(r"[^a-z0-9]+", " ", text)
    base = [
        "#SingaporeProperty", "#SingaporeHomes", "#SGProperty", "#PropertySingapore",
        "#SingaporeRealEstate", "#HomeBuyersSG", "#FirstHomeSG", "#SGHomeBuyers",
    ]
    topic_tags = []
    if any(k in compact.split() for k in ["ec", "ecs", "mop"]) or any(k in text for k in ["executive condominium", "deferred payment"]):
        topic_tags += ["#ExecutiveCondo", "#ExecutiveCondominium", "#SingaporeEC", "#ECLaunch", "#ECBuyer", "#MOP", "#FirstTimerBuyer"]
    if any(k in text for k in ["hdb", "bto"]):
        topic_tags += ["#HDB", "#BTO", "#HDBUpgrade", "#HDBResale"]
    if any(k in text for k in ["cpf", "loan", "cash", "affordability", "msr", "tdsr"]):
        topic_tags += ["#CPF", "#HomeLoan", "#PropertyPlanning", "#Affordability", "#MSR", "#TDSR"]
    if any(k in text for k in ["new launch", "launch", "condo"]):
        topic_tags += ["#NewLaunchSG", "#SingaporeCondo", "#CondoSingapore"]
    closing = ["#PropertyTipsSG", "#RealEstateTipsSG", "#HomePlanning", "#YourSliceOfHome"]
    seen = set()
    tags = []
    for tag in base + topic_tags + closing:
        key = tag.lower()
        if key not in seen:
            seen.add(key)
            tags.append(tag)
        if len(tags) >= max_tags:
            break
    return tags


def run_image_generation(prompt: str, filename: str, model: str, size: str, quality: str) -> dict[str, Any]:
    payload = {
        "action": "generate",
        "prompt": prompt,
        "model": model,
        "filename": filename,
        "size": size,
        "quality": quality,
        "outputFormat": "png",
        "count": 1,
        "timeoutMs": 240000,
        "openai": {"background": "opaque", "moderation": "auto", "outputCompression": 100},
    }
    cmd = ["openclaw", "tool", "image_generate", json.dumps(payload)]
    proc = subprocess.run(cmd, text=True, capture_output=True, timeout=270)
    if proc.returncode != 0:
        return {"ok": False, "filename": filename, "stderr": proc.stderr.strip(), "stdout": proc.stdout.strip(), "cmd": " ".join(cmd[:3])}
    return {"ok": True, "filename": filename, "stdout": proc.stdout.strip()}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", default="Instagram carousel topic")
    parser.add_argument("--slides", type=Path, help="JSON file with slides array")
    parser.add_argument("--cta-word", default="plan", help="Word in: DM me <word> for consultation or advice")
    parser.add_argument("--handle", default=DEFAULT_HANDLE, help="Small username handle to place top right on every slide")
    parser.add_argument("--market", default=DEFAULT_MARKET, help="Market/context for research, advice, and hashtags; default Singapore")
    parser.add_argument("--hashtag-count", type=int, default=18)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--size", default=DEFAULT_SIZE)
    parser.add_argument("--quality", default=DEFAULT_QUALITY)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--concurrency", type=int, default=5)
    parser.add_argument("--example", action="store_true")
    parser.add_argument("--research", action="store_true", default=True, help="Run lightweight related-news research and include it in the manifest/prompts")
    parser.add_argument("--no-research", dest="research", action="store_false", help="Skip research stage")
    parser.add_argument("--research-query", action="append", default=[], help="Extra related-news search query; can repeat")
    parser.add_argument("--research-results", type=int, default=8)
    parser.add_argument("--no-generate", action="store_true", help="Only write prompts/manifest; do not call image generation")
    args = parser.parse_args()

    if args.example:
        print(json.dumps({"slides": [
            {"number": 1, "title": "NEW EC RULES", "body": "What first-home buyers must know", "visual": "Singapore couple viewing an EC"},
            {"number": 2, "title": "MOP IS NOW 10 YEARS", "body": "Plan to stay longer before selling or renting", "visual": "Calendar and keys"},
            {"number": 3, "title": "WHAT TO CHECK BEFORE BOOKING", "body": "CPF, cashflow, loan comfort", "visual": "Budget planning with keys"},
        ]}, indent=2))
        return 0

    if not args.slides:
        raise SystemExit("--slides is required unless --example is used")

    slides = add_final_cta(load_slides(args.slides), args.cta_word)
    research_brief = build_research_brief(args.topic, args.research_query, args.research_results, args.market) if args.research else None
    if research_brief is not None:
        research_brief["slidesText"] = " ".join(f"{s.title} {s.body} {s.visual}" for s in slides)
    else:
        research_brief = {"slidesText": " ".join(f"{s.title} {s.body} {s.visual}" for s in slides)}
    hashtags = suggest_hashtags(args.topic, research_brief, args.market, args.hashtag_count)
    cover_hook_brief = infer_cover_hook(args.topic, slides, research_brief)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    topic_slug = slugify(args.topic)

    jobs = []
    for idx, slide in enumerate(slides):
        prompt = build_prompt(args.topic, slide, idx == len(slides) - 1, args.cta_word, research_brief, cover_hook_brief, args.handle, args.market)
        filename = f"{topic_slug}-slide-{slide.number}-{slugify(slide.title, 'slide')}-{run_id}.png"
        jobs.append({"slide": slide.number, "prompt": prompt, "filename": filename})

    results: list[dict[str, Any]] = []
    if args.no_generate:
        results = [{"ok": None, **job} for job in jobs]
    else:
        with futures.ThreadPoolExecutor(max_workers=max(1, args.concurrency)) as pool:
            future_map = {
                pool.submit(run_image_generation, job["prompt"], job["filename"], args.model, args.size, args.quality): job
                for job in jobs
            }
            for fut in futures.as_completed(future_map):
                job = future_map[fut]
                result = fut.result()
                result.update({"slide": job["slide"], "prompt": job["prompt"]})
                results.append(result)

    manifest = {
        "topic": args.topic,
        "model": args.model,
        "size": args.size,
        "quality": args.quality,
        "ctaWord": clean_cta_word(args.cta_word),
        "handle": clean_text(args.handle).lstrip("@") or DEFAULT_HANDLE,
        "market": clean_text(args.market) or DEFAULT_MARKET,
        "suggestedHashtags": hashtags,
        "mandatoryFinalSlideCta": f"DM me {clean_cta_word(args.cta_word)} for consultation or advice",
        "bannedPhrases": BANNED_PHRASES,
        "createdAt": run_id,
        "researcherInstructions": RESEARCHER_INSTRUCTIONS,
        "coverHookInstructions": COVER_HOOK_INSTRUCTIONS,
        "coverHookBrief": cover_hook_brief,
        "researchBrief": research_brief,
        "reviewerInstructions": REVIEWER_INSTRUCTIONS,
        "results": sorted(results, key=lambda r: r["slide"]),
    }
    manifest_path = args.out_dir / f"{topic_slug}-{run_id}.manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))
    return 0 if all(r.get("ok") is not False for r in results) else 1

if __name__ == "__main__":
    raise SystemExit(main())
