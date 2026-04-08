#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

TEMPLATE = """# Delivery Pack\n\n## Project\n- Listing: {listing}\n- Agent: {agent}\n- Duration target: {duration}\n- Tone: {tone}\n- CTA: {cta}\n\n## Deliverables\n- Main reel: {listing}_main_{duration}.mp4\n- Teaser: {listing}_teaser_15s.mp4\n- Caption pack: {listing}_caption-pack.md\n\n## Hook options\n{hooks}\n\n## Caption options\n{captions}\n\n## CTA options\n{ctas}\n\n## Hashtags\n{hashtags}\n"""


def bulletize(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: generate-delivery-pack.py <brief.json> <output.md>")
        return 1

    brief = json.loads(Path(sys.argv[1]).read_text())
    output = Path(sys.argv[2])
    content = TEMPLATE.format(
        listing=brief.get("listing", "property"),
        agent=brief.get("agent", "agent"),
        duration=brief.get("duration", "30s"),
        tone=brief.get("tone", "clean modern"),
        cta=brief.get("cta", "DM for details"),
        hooks=bulletize(brief.get("hooks", [])),
        captions=bulletize(brief.get("captions", [])),
        ctas=bulletize(brief.get("cta_options", [])),
        hashtags=bulletize(brief.get("hashtags", [])),
    )
    output.write_text(content)
    print(f"Wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
