#!/usr/bin/env python3
"""Build a GroundBrief: brief.json -> one self-contained HTML file.

    python3 build_brief.py brief.json -o brief.html    build
    python3 build_brief.py brief.json --check          validate and print scores only
    python3 build_brief.py brief.json -o out.html --public
                                                       leave out screenshots, internal blocks
                                                       and your own product's score

Without -o the page goes next to the JSON: brief.html, or brief.public.html with --public.

Python 3.8+, standard library only. The JSON format is in references/schema.md.
"""
import argparse
import base64
import html
import json
import re
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"

SECTION_TITLES = {
    "overview": "Domain overview",
    "users": "Users and mental models",
    "current": "How the job gets done today",
    "workflow": "Workflow map",
    "competitors": "Competitive analysis",
    "business": "Business model and metrics",
    "market": "Market size and constraints",
    "swot": "SWOT and opportunities",
    "next": "Gaps and next steps",
}
# Each role starts from its natural strength. Nothing is dropped, only reordered.
ORDER = {
    "designer": ["overview", "users", "current", "workflow", "competitors",
                 "business", "market", "swot", "next"],
    "pm": ["overview", "market", "competitors", "business", "current",
           "workflow", "users", "swot", "next"],
}
BLIND_SPOT = {"designer": ["business"], "pm": ["users", "current"]}

EVIDENCE = ("sourced", "inferred", "unverified")
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
               ".gif": "image/gif", ".webp": "image/webp"}
COMPETITORS = {"direct": 3, "indirect": 1}  # how many to study
SCREEN_PRODUCTS, SCREENS_EACH = 2, 3  # screens for the strongest direct competitors, and how many for each
SCORES = {"full": 1.0, "partial": 0.5, "none": 0.0, "unknown": None}

# Every fixed word on the page. meta.labels can override any of them.
LABELS = {
    "kind": "GroundBrief: domain and feature research", "made": "Made by", "previous_tab": "Previous", "next_tab": "Next", "maker": "Mahmoud Abdrabo", "skip": "Skip to the brief", "contents": "Contents", "summary": "In short",
    "market": "Market", "product": "Product", "role": "Written for", "date": "Date",
    "designer": "Designer", "pm": "Product manager",
    "blind_spot": "Common blind spot", "blind_spot_designer": "Designers tend to skip this one.",
    "blind_spot_pm": "Product managers tend to skip this one.",
    "evidence_title": "How solid is this brief?",
    "evidence_note": "Every key claim is marked, so you know what to trust and what to check.",
    "sourced": "Sourced", "inferred": "Inferred", "unverified": "Needs checking",
    "sourced_help": "Backed by a linked source.",
    "inferred_help": "Reasoned from evidence, not stated by a source.",
    "unverified_help": "Plausible, but nobody has confirmed it yet.",
    "sources": "Sources", "source": "Source", "accessed": "Accessed",
    "system": "System does", "manual": "Done by hand", "pain": "Where it breaks",
    "critical": "Critical moment", "not_solved": "What this still does not solve",
    "direct": "Direct", "indirect": "Indirect", "own": "Your product",
    "feature": "Feature", "weight": "Weight", "core": "Core", "important": "Important",
    "advanced": "Advanced", "full": "Full", "partial": "Partial", "none": "None",
    "unknown": "Unverified", "total": "Confirmed score",
    "scores_title": "Weighted score", "up_to": "up to",
    "scores_note": "Core features count 3, important 2, advanced 1. Partial support earns half. "
                   "The striped part shows how much higher a score could go if every unverified feature turned out to exist.",
    "matrix_title": "Feature by feature", "target": "Target", "today": "Today",
    "map_title": "Positioning map", "position": "Position",
    "setup": "Setup", "maintenance": "Maintenance",
    "setup_help": "Doing the job for the first time", "maintenance_help": "Keeping it correct afterwards",
    "takeaway": "Takeaway", "enlarge": "Enlarge", "close": "Close", "no_screen": "No screen available",
    "screens_note": "Screenshots belong to their owners. Internal reference only: do not republish.",
    "screens_removed": "Screenshots are left out of this shareable version. Source links are kept.",
    "section_removed": "This section is left out of the shareable version.",
    "team_only": "For your team only", "team_only_note": "Don't share this brief outside your team. It includes an assessment of your product.",
    "strengths": "Strengths", "weaknesses": "Weaknesses",
    "opportunities": "Opportunities", "threats": "Threats",
    "why_now": "Why now", "unlocks": "What it unlocks",
    "when": "When", "how": "How", "outcome": "You leave with",
    "gap": "Research gap", "insight": "Insight", "warning": "Watch out",
    "v1": "V1: reach the target", "v2": "V2: defend it", "more": "More detail",
}

SECTION_TITLES_AR = {
    "overview": "نظرة عامة على المجال",
    "users": "المستخدمون وطريقة تفكيرهم",
    "current": "كيف يُنجز العمل اليوم",
    "workflow": "خريطة سير العمل",
    "competitors": "تحليل المنافسين",
    "business": "نموذج العمل والمؤشرات",
    "market": "حجم السوق والقيود",
    "swot": "تحليل SWOT والفرص",
    "next": "ما ينقصنا والخطوات التالية",
}

LABELS_AR = {
    "kind": "GroundBrief: أبحاث المجالات والميزات", "made": "صنعه", "previous_tab": "السابق", "next_tab": "التالي", "maker": "محمود عبد ربه", "skip": "انتقل إلى الموجز", "contents": "المحتويات", "summary": "الخلاصة",
    "market": "السوق", "product": "المنتج", "role": "كُتب لـ", "date": "التاريخ",
    "designer": "مصمم المنتج", "pm": "مدير المنتج",
    "blind_spot": "نقطة عمياء شائعة", "blind_spot_designer": "كثيرًا ما يتجاوز المصممون هذا القسم.",
    "blind_spot_pm": "كثيرًا ما يتجاوز مديرو المنتجات هذا القسم.",
    "evidence_title": "ما مدى موثوقية هذا الموجز؟",
    "evidence_note": "لكل معلومة رئيسية علامة توضح ما يمكنك الاعتماد عليه وما يحتاج إلى تحقق.",
    "sourced": "موثّق", "inferred": "مستنتج", "unverified": "يحتاج إلى تحقق",
    "sourced_help": "يستند إلى مصدر مذكور.",
    "inferred_help": "استنتاج من الأدلة، ولم يذكره مصدر صراحةً.",
    "unverified_help": "محتمل، لكن لم يؤكده أحد بعد.",
    "sources": "المصادر", "source": "المصدر", "accessed": "تاريخ الاطلاع:",
    "system": "ما يفعله النظام", "manual": "ما يُنجز يدويًا", "pain": "أين يتعثر",
    "critical": "لحظة حاسمة", "not_solved": "ما يبقى دون حل",
    "direct": "مباشر", "indirect": "غير مباشر", "own": "منتجك",
    "feature": "الميزة", "weight": "الوزن", "core": "أساسية", "important": "مهمة",
    "advanced": "متقدمة", "full": "كاملة", "partial": "جزئية", "none": "غير متوفرة",
    "unknown": "غير مؤكدة", "total": "النتيجة المؤكدة",
    "scores_title": "النتيجة الموزونة", "up_to": "حتى",
    "scores_note": "وزن الميزة الأساسية 3، والمهمة 2، والمتقدمة 1. الميزة الجزئية تنال نصف وزنها. "
                   "يوضح الجزء المخطط إلى أي حد قد ترتفع النتيجة لو ثبت وجود كل الميزات غير المؤكدة.",
    "matrix_title": "مقارنة الميزات", "target": "الهدف", "today": "اليوم",
    "map_title": "خريطة التموضع", "position": "الموقع",
    "setup": "الإعداد", "maintenance": "المتابعة",
    "setup_help": "إنجاز العمل لأول مرة", "maintenance_help": "الحفاظ على صحته بعد ذلك",
    "takeaway": "ما نستفيده", "enlarge": "تكبير", "close": "إغلاق", "no_screen": "لا تتوفر صورة للشاشة",
    "screens_note": "صور الشاشات ملك لأصحابها. للاستخدام الداخلي فقط، ولا يجوز نشرها.",
    "screens_removed": "لا تتضمن هذه النسخة صور الشاشات، وروابط المصادر باقية.",
    "section_removed": "لا تتضمن هذه النسخة محتوى هذا القسم.",
    "team_only": "لفريقك فقط", "team_only_note": "لا تشارك هذا الموجز خارج الفريق، ففيه تقييم لمنتجك.",
    "strengths": "نقاط القوة", "weaknesses": "نقاط الضعف",
    "opportunities": "الفرص", "threats": "التهديدات",
    "why_now": "لماذا الآن", "unlocks": "ما يتيحه",
    "when": "متى", "how": "كيف", "outcome": "ما تخرج به",
    "gap": "معلومة ناقصة", "insight": "ملاحظة مهمة", "warning": "انتبه",
    "v1": "الإصدار الأول: بلوغ الهدف", "v2": "الإصدار الثاني: الحفاظ عليه", "more": "مزيد من التفاصيل",
}

# The two supported languages. Direction comes from the language and can't be set apart from it.
LANGUAGES = {
    "en": {"dir": "ltr", "name": "English", "labels": LABELS, "titles": SECTION_TITLES,
           "comma": ", ", "opportunity": ("we should",)},
    "ar": {"dir": "rtl", "name": "العربية", "labels": LABELS_AR, "titles": SECTION_TITLES_AR,
           "comma": "، ", "opportunity": ("علينا", "ينبغي أن")},
}


class BriefError(Exception):
    """The brief cannot be built as written."""


def esc(value):
    return html.escape(str(value), quote=True)


def safe_url(url):
    return bool(re.match(r"https?://[^\s]+$", str(url or ""), re.I))


def inline(text):
    """Escape, then allow **bold**, *emphasis*, `code` and [label](https://...)."""
    out = esc(text)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])", r"<em>\1</em>", out)
    return re.sub(r"\[([^\]]+)\]\((https?://(?:[^\s()]|\([^\s()]*\))+)\)", r'<a href="\2">\1</a>', out)


def arabic_share(*texts):
    """Share of the letters that are Arabic, from 0 to 1. None if there are no letters."""
    letters = [c for t in texts for c in str(t) if c.isalpha()]
    return sum("\u0600" <= c <= "\u06ff" for c in letters) / len(letters) if letters else None


def plain(text):
    """The words alone, for places that can't show formatting."""
    return re.sub(r"<[^>]+>", "", inline(text))


# Names, addresses and codes, which stay as they are in either language.
NOT_PROSE = {"type", "kind", "job", "role", "tone", "evidence", "sources", "scores", "id", "url", "src", "article",
             "name", "competitor", "products", "own"}


def prose(node):
    """Every sentence a reader sees in part of the brief."""
    if isinstance(node, str):
        return [re.sub(r"https?://\S+", "", node)]
    if isinstance(node, dict):
        node = [v for k, v in node.items() if k not in NOT_PROSE]
    return [t for v in node for t in prose(v)] if isinstance(node, list) else []


def has_evidence(node):
    """Whether any claim in here carries an evidence mark."""
    if isinstance(node, dict):
        return bool(node.get("evidence")) or any(has_evidence(v) for v in node.values())
    return isinstance(node, list) and any(has_evidence(v) for v in node)


def as_claim(item):
    return {"text": item} if isinstance(item, str) else item


def compute_scores(block):
    """Return {product: (low, high)} as whole percentages.

    low counts unverified features as absent, high counts them as fully present.
    """
    possible = sum(f["weight"] for f in block["features"])
    result = {}
    for product in block["products"]:
        low = high = 0.0
        for feature in block["features"]:
            share = SCORES[feature["scores"][product]]
            low += feature["weight"] * (share or 0)
            high += feature["weight"] * (1 if share is None else share)
        result[product] = (int(100 * low / possible + .5), int(100 * high / possible + .5))
    return result


def without_own_score(brief):
    """A copy for sharing, where no scorecard says how the user's own product did."""
    brief = json.loads(json.dumps(brief))
    for blocks in brief["sections"].values():
        for block in blocks:
            if block["type"] != "scorecard" or not block.get("own"):
                continue
            own = block.pop("own")
            block["products"] = [p for p in block["products"] if p != own]
            for feature in block["features"]:
                feature["scores"].pop(own, None)
            if not block["products"]:
                block["internal"] = True  # nobody left to compare
    return brief


# ---------------------------------------------------------------- validation

REQUIRED = {
    "text": ["body"], "heading": ["text"], "list": ["items"], "steps": ["items"],
    "callout": ["body"], "table": ["caption", "columns", "rows"], "stats": ["items"],
    "workflow": ["steps", "unsolved"], "mechanics": ["items"],
    "scorecard": ["products", "features"], "map": ["x", "y", "points"],
    "screens": ["items"], "swot": ["opportunities", "threats"],
    "opportunities": ["items"], "activities": ["items"], "roadmap": ["v1", "v2"],
}
ITEM_REQUIRED = {
    "stats": ["value", "label"], "mechanics": ["name", "kind", "steps", "unsolved"],
    "opportunities": ["title", "why_now", "unlocks"],
    "activities": ["name", "why", "when", "how", "outcome"],
    "screens": ["title", "competitor", "kind", "job", "shows"],
}


# Fields that hold plain text, and fields that hold a list of claims. Checked by check_shape.
BLOCK_TEXT = ("title", "body", "text", "caption", "unsolved", "target_evidence")
BLOCK_CLAIMS = {"list": ["items"], "steps": ["items"], "roadmap": ["v1", "v2"],
                "swot": ["strengths", "weaknesses", "opportunities", "threats"]}
PARTS = {"stats": "items", "mechanics": "items", "opportunities": "items", "activities": "items",
         "screens": "items", "workflow": "steps", "scorecard": "features", "map": "points"}
PART_TEXT = {
    "stats": ["value", "label"], "mechanics": ["name", "summary", "unsolved"],
    "opportunities": ["title", "why_now", "unlocks"], "activities": ["name", "why", "when", "outcome"],
    "screens": ["title", "competitor", "shows", "takeaway", "missing_reason", "alt", "article", "src", "url"],
    "workflow": ["who", "action", "system", "manual", "pain"],
    "scorecard": ["name", "category"], "map": ["name"],
}
PART_CLAIMS = {"mechanics": ["steps"], "activities": ["how"]}


def is_blank(value):
    return value is None or value == [] or (isinstance(value, str) and not value.strip())


def check_text(value, where, err):
    if value is not None and (isinstance(value, bool) or not isinstance(value, (str, int, float))):
        err(f"{where} must be plain text. Evidence marks don't work in this field.")


def check_claims(items, where, err, allow_blank=False):
    """A list of claims: each one text, or an object with text."""
    if items is None:
        return
    if not isinstance(items, list):
        err(f"{where} must be a list, even for one item.")
        return
    for i, item in enumerate(items):
        text = item.get("text") if isinstance(item, dict) else item
        if not isinstance(text, (str, int, float)) or isinstance(text, bool) or (is_blank(text) and not allow_blank):
            err(f"{where}[{i}] must be text, or an object with text.")


def check_outline(brief):
    """Say where the outer structure has the wrong type. The other checks rely on it."""
    problems = []

    def need(value, kind, where):
        if value is not None and not isinstance(value, kind):
            problems.append(f'{where} must be {"an object, in braces" if kind is dict else "a list, in square brackets"}.')
            return False
        return value is not None

    for key in ("meta", "summary", "takeaways"):
        need(brief.get(key), dict, key)
    if isinstance(brief.get("meta"), dict):
        for key in ("product", "alternate", "labels", "section_titles"):
            need(brief["meta"].get(key), dict, f"meta.{key}")
    if need(brief.get("sources"), list, "sources"):
        for i, source in enumerate(brief["sources"]):
            if not isinstance(source, dict):
                problems.append(f"sources[{i}] must be an object, in braces.")
    if need(brief.get("sections"), dict, "sections"):
        for key, blocks in brief["sections"].items():
            for i, block in enumerate(blocks if need(blocks, list, f"sections.{key}") else []):
                if not isinstance(block, dict):
                    problems.append(f"{key}[{i}] must be an object with a type.")
    return problems


def check_shape(kind, block, where, err):
    """Catch values of the wrong type, which would otherwise print as code or single letters."""
    for field in BLOCK_TEXT:
        check_text(block.get(field), f"{where}.{field}", err)
    for field in BLOCK_CLAIMS.get(kind, ()):
        check_claims(block.get(field), f"{where}.{field}", err)
    if kind == "table":
        for field in ("columns", "rows"):
            if not isinstance(block[field], list):
                err(f"{where}.{field} must be a list.")
                return
        for i, column in enumerate(block["columns"]):
            check_text(column, f"{where}.columns[{i}]", err)
        for i, row in enumerate(block["rows"]):
            check_claims(row if row is not None else "", f"{where}.rows[{i}]", err, allow_blank=True)
    if kind == "scorecard" and not isinstance(block["products"], list):
        err(f"{where}.products must be a list.")
    elif kind == "scorecard":
        for i, name in enumerate(block["products"]):
            if not isinstance(name, str) or is_blank(name):
                err(f"{where}.products[{i}] must be a product name.")
    if kind == "map":
        for axis in ("x", "y"):
            if not isinstance(block[axis], dict):
                err(f"{where}.{axis} must be an object with low and high labels.")
    if kind in PARTS:
        parts = block[PARTS[kind]]
        if not isinstance(parts, list):
            err(f"{where}.{PARTS[kind]} must be a list, even for one item.")
            return
        for i, part in enumerate(parts):
            label = f"{where}.{PARTS[kind]}[{i}]"
            if not isinstance(part, dict):
                err(f"{label} must be an object.")
                continue
            for field in PART_TEXT[kind]:
                check_text(part.get(field), f"{label}.{field}", err)
            if kind == "scorecard" and not isinstance(part.get("scores") or {}, dict):
                err(f"{label}.scores must be an object with one score per product.")
            for field in PART_CLAIMS.get(kind, ()):
                check_claims(part.get(field), f"{label}.{field}", err)


def validate(brief, base):
    """Return (errors, warnings). Errors stop the build."""
    errors, warnings = [], []
    err, warn = errors.append, warnings.append

    if not isinstance(brief, dict):
        return ["The file must contain one JSON object."], []
    outline = check_outline(brief)
    if outline:
        return outline, []
    meta = brief.get("meta") or {}
    for key in ("title", "market", "role", "date"):
        if not meta.get(key):
            err(f"meta.{key} is missing.")
    if meta.get("role") and meta["role"] not in ORDER:
        err('meta.role must be "designer" or "pm".')
    lang = meta.get("lang")
    if lang not in LANGUAGES:
        err('meta.lang must be "en" or "ar". Ask the user which one they want.')
    else:
        summary = brief.get("summary") or {}
        points = summary.get("points")
        check_text(summary.get("headline"), "summary.headline", err)
        check_claims(points, "summary.points", err)
        texts = [summary.get("headline", "")] + [
            as_claim(p).get("text", "") for p in (points if isinstance(points, list) else []) if isinstance(p, (str, dict))]
        share = arabic_share(*texts)
        if share is not None and (share > .5) != (lang == "ar"):
            err(f'meta.lang is "{lang}", but the summary is written in another language. Make them match.')
        if meta.get("dir", LANGUAGES[lang]["dir"]) != LANGUAGES[lang]["dir"]:
            err("Remove meta.dir. The direction follows meta.lang.")
    other = meta.get("alternate")
    if other is not None:
        if other.get("lang") not in LANGUAGES or other.get("lang") == lang:
            err("meta.alternate.lang must be the other language.")
        if not (safe_url(other.get("href")) or re.fullmatch(r"[\w-][\w.-]*\.html", str(other.get("href") or ""))):
            err("meta.alternate.href must be an .html file name in the same folder, or a web address.")
    product = meta.get("product") or {}
    status = product.get("status")
    if status not in ("existing", "planned", "none"):
        err('meta.product.status must be "existing", "planned" or "none".')
    if status in ("existing", "planned") and not product.get("name"):
        err("meta.product.name is missing.")
    if not (brief.get("summary") or {}).get("headline"):
        err("summary.headline is missing.")
    for key in (meta.get("labels") or {}):
        if key not in LABELS:
            warn(f'meta.labels has an unknown key "{key}".')

    source_ids = set()
    for i, src in enumerate(brief.get("sources") or []):
        if not src.get("id") or not src.get("title"):
            err(f"sources[{i}] needs an id and a title.")
        elif src["id"] in source_ids:
            err(f'Source id "{src["id"]}" is used twice.')
        source_ids.add(src.get("id"))
        if src.get("url") and not safe_url(src["url"]):
            err(f"sources[{i}].url must start with http:// or https://.")

    cited = set()

    def walk(node, where):
        """Check evidence marks and citations wherever they appear."""
        if isinstance(node, dict):
            mark = node.get("evidence")
            if mark is not None and mark not in EVIDENCE:
                err(f'{where}: evidence must be one of {", ".join(EVIDENCE)}.')
            refs = node.get("sources") or []
            if not isinstance(refs, list) or not all(isinstance(r, str) for r in refs):
                err(f'{where}.sources must be a list of source ids, such as ["s1"].')
                refs = []
            for ref in refs:
                cited.add(ref)
                if ref not in source_ids:
                    err(f'{where}: cites unknown source "{ref}".')
            if mark == "sourced" and not refs:
                err(f"{where}: marked sourced but cites nothing. Add a source or mark it inferred.")
            for key, value in node.items():
                walk(value, f"{where}.{key}")
        elif isinstance(node, list):
            for i, value in enumerate(node):
                walk(value, f"{where}[{i}]")

    walk(brief.get("summary") or {}, "summary")
    takeaways = brief.get("takeaways") or {}
    walk(takeaways, "takeaways")
    for key in SECTION_TITLES:
        point = as_claim(takeaways.get(key) or "").get("text", "")
        if is_blank(point) or not isinstance(point, str):
            err(f'takeaways.{key} is missing. Say the main point of the section in one sentence.')
        elif len(point.split()) > 30:
            warn(f"takeaways.{key} has {len(point.split())} words. Keep it under 30.")
    sections = brief.get("sections") or {}
    if lang in LANGUAGES:
        for key in SECTION_TITLES:
            for where, part in ((f"takeaways.{key}", as_claim(takeaways.get(key) or "")), (f"sections.{key}", sections.get(key))):
                share = arabic_share(*prose(part))
                if share is not None and (share if lang == "ar" else 1 - share) < .3:  # room for product names and quotes
                    err(f'meta.lang is "{lang}", but {where} is written in another language. Make them match.')
    if not has_evidence(sections) and not has_evidence(takeaways):
        warn("No claim in the sections has an evidence mark, so readers can't tell facts from guesses. "
             "Mark each claim a decision could rest on as sourced, inferred or unverified.")
    for key in sections:
        if key not in SECTION_TITLES:
            err(f'Unknown section "{key}".')
    seen = set()
    for key in SECTION_TITLES:
        blocks = sections.get(key)
        if not blocks:
            err(f'Section "{key}" is missing. If you found nothing, add a callout with tone "gap".')
            continue
        for i, block in enumerate(blocks):
            where = f"{key}[{i}]"
            kind = block.get("type")
            if kind not in REQUIRED:
                err(f'{where}: unknown block type "{kind}".')
                continue
            seen.add(kind)
            missing = [f for f in REQUIRED[kind] if not block.get(f) or is_blank(block[f])]
            if missing:
                err(f'{where} ({kind}): missing {", ".join(missing)}.')
                continue
            known = len(errors)
            check_shape(kind, block, where, err)
            if len(errors) > known:
                continue  # the checks below need the right types
            for j, item in enumerate(block.get("items", []) if kind in ITEM_REQUIRED else []):
                for field in ITEM_REQUIRED[kind]:
                    if is_blank(item.get(field)):
                        err(f"{where}.items[{j}]: missing {field}.")
            if kind in ("table", "heading") and block.get("title"):
                warn(f'{where}: a {kind} does not show its title. Put the words in {REQUIRED[kind][0]} instead.')
            walk(block, where)
            check_block(kind, block, where, product, lang, base, err, warn)

    for kind, why in (("workflow", "the workflow map"), ("mechanics", "how competitors do it"),
                      ("scorecard", "the weighted score"), ("map", "the positioning map"),
                      ("swot", "the SWOT")):
        if kind not in seen:
            warn(f"No {kind} block, so the brief has no {why.replace('the ', '')}.")
    blocks = [b for key in SECTION_TITLES for b in sections.get(key) or []]

    def items_of(kind):
        found = [i for b in blocks if b.get("type") == kind for i in (b["items"] if isinstance(b.get("items"), list) else [])]
        return [i for i in found if isinstance(i, dict)]
    direct = {str(i.get("name")) for i in items_of("mechanics") if i.get("kind") == "direct"}
    screens = [str(i.get("competitor")) for i in items_of("screens")]
    needed = min(SCREEN_PRODUCTS, len(direct))
    if len(direct & set(screens)) < needed:
        err(f"Show screens for the {needed} strongest direct competitors. Add them from the help center, "
            "or add an entry with missing_reason saying where you looked.")
    # A product with only a missing_reason doesn't count: the next strongest shows its screens instead.
    shown = {str(i.get("competitor")) for i in items_of("screens") if i.get("src")}
    if len(shown) > SCREEN_PRODUCTS:
        warn(f"{len(shown)} products have screens. Keep the {SCREEN_PRODUCTS} strongest direct competitors.")
    for name in sorted(set(screens)):
        if screens.count(name) > SCREENS_EACH:
            warn(f"{name} has {screens.count(name)} screens. Keep the {SCREENS_EACH} that show the core feature best.")
    for unused in sorted(str(s) for s in source_ids - cited if s):
        warn(f'Source "{unused}" is never cited.')
    return errors, warnings


def check_block(kind, block, where, product, lang, base, err, warn):
    status = product.get("status")
    if kind == "text":
        for part in re.split(r"\n\s*\n", block["body"]):
            if len(part.split()) > 60:
                warn(f"{where}: a paragraph has {len(part.split())} words. Split it, or turn it into a list.")
    elif kind == "list" and len(block["items"]) > 7:
        warn(f"{where}: {len(block['items'])} items. Keep the strongest 7 or fewer.")
    elif kind == "table":
        for j, row in enumerate(block["rows"]):
            if len(row) != len(block["columns"]):
                err(f"{where}.rows[{j}]: {len(row)} cells for {len(block['columns'])} columns.")
    elif kind == "workflow":
        for j, step in enumerate(block["steps"]):
            for field in ("who", "action"):
                if not step.get(field):
                    err(f"{where}.steps[{j}]: missing {field}.")
    elif kind == "mechanics":
        for item in block["items"]:
            if item.get("kind") not in ("direct", "indirect"):
                err(f'{where}: {item.get("name")} needs kind "direct" or "indirect".')
        for name, wanted in COMPETITORS.items():
            found = sum(i.get("kind") == name for i in block["items"])
            if found < wanted:
                warn(f"{where}: {found} {name} competitors instead of {wanted}. Add one, or say why the market has fewer.")
            elif found > wanted:
                warn(f"{where}: {found} {name} competitors instead of {wanted}. Keep the ones this market uses most.")
    elif kind == "scorecard":
        products, own = block["products"], block.get("own")
        for name in sorted({p for p in products if products.count(p) > 1}):
            err(f"{where}: {name} is in products more than once.")
        if status == "existing" and own not in products:
            err(f"{where}: your product exists, so list it in products and name it in own.")
        if status != "existing" and own:
            err(f"{where}: own must be left out, because there is no shipped product to score.")
        if status != "existing" and product.get("name") and product["name"] in products:
            err(f'{where}: leave {product["name"]} out of products, because it has not shipped yet.')
        for j, feature in enumerate(block["features"]):
            label = f"{where}.features[{j}]"
            if not feature.get("name"):
                err(f"{label}: missing name.")
            if feature.get("weight") not in (1, 2, 3):
                err(f"{label}: weight must be 3 (core), 2 (important) or 1 (advanced).")
            scores = feature.get("scores") or {}
            for name in products:
                if scores.get(name) not in SCORES:
                    err(f'{label}: score for "{name}" must be one of {", ".join(SCORES)}.')
            for name in scores:
                if name not in products:
                    err(f'{label}: scores "{name}", which is not in products.')
        if not 10 <= len(block["features"]) <= 14:
            warn(f"{where}: {len(block['features'])} features. 10 to 14 works best.")
    elif kind == "map":
        for axis in ("x", "y"):
            if not (block[axis].get("low") and block[axis].get("high")):
                err(f"{where}.{axis}: needs low and high labels.")
        points = block["points"]
        for point in points:
            for axis in ("x", "y"):
                v = point.get(axis)
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 100:
                    err(f'{where}: {point.get("name")}.{axis} must be a number from 0 to 100.')
                    return
            if not point.get("name"):
                err(f"{where}: every point needs a name.")
        for i, a in enumerate(points):
            for b in points[i + 1:]:
                if abs(a["x"] - b["x"]) < 18 and abs(a["y"] - b["y"]) < 14:
                    warn(f"{where}: {a['name']} and {b['name']} overlap. Move one if the evidence allows.")
        if not any(p.get("role") == "target" for p in points):
            warn(f'{where}: no point has role "target".')
        if not block.get("target_evidence"):
            warn(f"{where}: add target_evidence. An empty quadrant can be empty because nobody wants it.")
    elif kind == "screens":
        flows = {}
        for item in block["items"]:
            flows.setdefault((item.get("competitor"), item.get("job")), []).append(item)
        for (name, job), items in flows.items():
            if not any(i.get("takeaway") for i in items):
                err(f"{where}: {name} ({job}) needs a takeaway on at least one screen.")
        for j, item in enumerate(block["items"]):
            label = f"{where}.items[{j}]"
            if item.get("kind") not in ("direct", "indirect"):
                err(f'{label}: kind must be "direct" or "indirect".')
            if item.get("job") not in ("setup", "maintenance"):
                err(f'{label}: job must be "setup" or "maintenance".')
            if item.get("url") and not safe_url(item["url"]):
                err(f"{label}: url must start with http:// or https://.")
            if not item.get("src"):
                if not item.get("missing_reason"):
                    err(f"{label}: add src, or missing_reason if no screen could be found.")
                continue
            if not item.get("alt"):
                err(f"{label}: alt is missing. Describe what the screen shows.")
            if not item.get("url"):
                err(f"{label}: url is missing. Every screenshot needs its source.")
            path = base / item["src"]
            if not path.is_file():
                err(f"{label}: image not found: {item['src']}")
            elif path.suffix.lower() not in IMAGE_TYPES:
                err(f"{label}: use a PNG, JPEG, GIF or WebP image: {item['src']}")
            elif path.stat().st_size > 1_500_000:
                warn(f"{label}: {item['src']} is over 1.5 MB. Resize it to about 1400px wide.")
    elif kind == "swot":
        if status != "none" and not (block.get("strengths") and block.get("weaknesses")):
            warn(f"{where}: strengths or weaknesses are empty.")
        if status == "none" and (block.get("strengths") or block.get("weaknesses")):
            err(f"{where}: with no product there is no internal side. Keep opportunities and threats only.")
        for item in block["opportunities"]:
            text = as_claim(item).get("text", "")
            starts = LANGUAGES.get(lang, LANGUAGES["en"])["opportunity"]
            if not text.lower().startswith(starts):
                warn(f'{where}: opportunity should start with "{starts[0]}": "{text[:50]}"')


# ----------------------------------------------------------------- rendering

class Renderer:
    def __init__(self, brief, base, public=False):
        if public:
            brief = without_own_score(brief)
        self.brief, self.base, self.public = brief, base, public
        self.meta = brief["meta"]
        self.lang = LANGUAGES[self.meta["lang"]]
        self.labels = {**self.lang["labels"], **(self.meta.get("labels") or {})}
        self.sources = brief.get("sources") or []
        if public:
            cited = self.cited()
            self.sources = [s for s in self.sources if s["id"] in cited]
        self.numbers = {s["id"]: i for i, s in enumerate(self.sources, 1)}
        self.counts = dict.fromkeys(EVIDENCE, 0)

    def t(self, key):
        return esc(self.labels[key])

    def removed(self, key):
        """A section with nothing left to share. Its takeaway would give the content away."""
        return self.public and all(b.get("internal") for b in self.brief["sections"][key])

    def cited(self):
        """Ids of the sources that the shareable version still cites."""
        found, queue = set(), [self.brief["summary"]]
        for key in SECTION_TITLES:
            if not self.removed(key):
                queue.append(self.brief["takeaways"][key])
                queue += [b for b in self.brief["sections"][key] if not b.get("internal")]
        while queue:
            node = queue.pop()
            if isinstance(node, dict):
                found.update(node.get("sources") or [])
                queue += node.values()
            elif isinstance(node, list):
                queue += node
        return found

    def marks(self, node):
        """Evidence tag and source links that follow a claim."""
        out = []
        mark = node.get("evidence")
        if mark:
            self.counts[mark] += 1
            out.append(f'<span class="ev ev-{mark}">{self.t(mark)}</span>')
        refs = node.get("sources") or []
        if refs:
            links = " ".join(
                f'<a href="#source-{self.numbers[r]}" aria-label="{self.t("source")} {self.numbers[r]}">{self.numbers[r]}</a>'
                for r in refs)
            out.append(f'<span class="cites">{links}</span>')
        # A few numbers stay on the same line as their mark. A long row may wrap.
        cls = "marks" if len(refs) < 4 else "marks long"
        return f' <span class="{cls}">{" ".join(out)}</span>' if out else ""

    def claim(self, item):
        item = as_claim(item)
        return inline(item.get("text", "")) + self.marks(item)

    def bullets(self, items, tag="ul", cls=""):
        cls = f' class="{cls}"' if cls else ""
        return f"<{tag}{cls}>" + "".join(f"<li>{self.claim(i)}</li>" for i in items) + f"</{tag}>"

    def title(self, block, default=None, tag="h3"):
        text = block.get("title") or default
        return f"<{tag}>{inline(text)}</{tag}>" if text else ""

    def block(self, block):
        if self.public and block.get("internal"):
            return ""
        return f'<div class="block b-{block["type"]}">{getattr(self, "b_" + block["type"])(block)}</div>'

    def b_text(self, b):
        parts = [p for p in re.split(r"\n\s*\n", b["body"].strip()) if p]
        parts = [inline(p) for p in parts]
        parts[-1] += self.marks(b)
        return self.title(b) + "".join(f"<p>{p}</p>" for p in parts)

    def b_heading(self, b):
        return f"<h3>{inline(b['text'])}</h3>"

    def b_list(self, b):
        return self.title(b) + self.bullets(b["items"])

    def b_steps(self, b):
        return self.title(b) + self.bullets(b["items"], "ol", "steps")

    def b_callout(self, b):
        tone = b.get("tone") if b.get("tone") in ("insight", "warning", "gap") else "insight"
        head = f'<p class="tone">{self.t(tone)}</p>'
        return f'<div class="callout {tone}">{head}{self.title(b)}<p>{inline(b["body"])}{self.marks(b)}</p></div>'

    def fold(self, label, inner):
        return f'<details class="more"><summary>{plain(label)}</summary>{inner}</details>'

    def blocks(self, blocks):
        """Render a section. Neighbouring blocks marked "detail" share one fold."""
        out, held, names = "", "", []

        def release():
            label = self.labels["more"] + (": " + self.lang["comma"].join(names) if names else "")
            return self.fold(label, held) if held else ""
        for block in blocks:
            inner = self.block(block)
            if not inner:
                continue
            if block.get("detail"):
                held += inner
                name = block.get("title") or block.get("caption")
                if name:
                    names.append(name)
            else:
                out, held, names = out + release() + inner, "", []
        return out + release()

    def scroll(self, label, inner):
        return f'<div class="scroll" role="region" aria-label="{plain(label)}" tabindex="0">{inner}</div>'

    def b_table(self, b):
        head = "".join(f'<th scope="col">{inline(c)}</th>' for c in b["columns"])
        rows = ""
        for row in b["rows"]:
            rows += f'<tr><th scope="row">{self.claim(row[0])}</th>' + "".join(
                f'<td data-label="{plain(name)}">{self.claim(c)}</td>' for name, c in zip(b["columns"][1:], row[1:])) + "</tr>"
        table = (f'<table class="stacked"><caption>{inline(b["caption"])}</caption><thead><tr>{head}</tr></thead>'
                 f'<tbody>{rows}</tbody></table>')
        return self.scroll(b["caption"], self.with_roles(table))

    def with_roles(self, table):
        """Rows become cards when space is tight. The roles keep it a table for screen readers there."""
        for tag, role in (("table", "table"), ("thead", "rowgroup"), ("tbody", "rowgroup"), ("tfoot", "rowgroup"),
                          ("tr", "row"), ("td", "cell"), ('th scope="col"', "columnheader"),
                          ('th scope="row"', "rowheader"), ('th scope="rowgroup"', "rowheader")):
            table = re.sub(rf"<{tag}(?=[ >])", f'<{tag} role="{role}"', table)
        return table

    def b_stats(self, b):
        items = "".join(
            f'<li><strong class="num">{esc(i["value"])}</strong><span>{inline(i["label"])}{self.marks(i)}</span></li>'
            for i in b["items"])
        return f'{self.title(b)}<ul class="stats">{items}</ul>'

    def b_workflow(self, b):
        out = ""
        for step in b["steps"]:
            rows = "".join(
                f'<div class="wf-{k}"><dt>{self.t(k)}</dt><dd>{inline(step[k])}</dd></div>'
                for k in ("system", "manual", "pain") if step.get(k))
            flag = f'<span class="flag">{self.t("critical")}</span>' if step.get("critical") else ""
            cls = ' class="is-critical"' if step.get("critical") else ""
            marks = self.marks(step)
            marks = f'<p class="meta-line">{marks}</p>' if marks else ""
            out += (f'<li{cls}><div class="wf-step"><p class="who">{inline(step["who"])}{flag}</p>'
                    f'<p class="action">{inline(step["action"])}</p>{marks}</div>'
                    + (f"<dl>{rows}</dl>" if rows else "") + "</li>")
        return f'{self.title(b)}<ol class="workflow">{out}</ol>{self.unsolved(b)}'

    def unsolved(self, b):
        return f'<p class="unsolved"><strong>{self.t("not_solved")}:</strong> {inline(b["unsolved"])}</p>'

    def b_mechanics(self, b):
        out = ""
        for item in b["items"]:
            summary = f'<p class="lede">{inline(item["summary"])}</p>' if item.get("summary") else ""
            marks = self.marks(item)
            out += (f'<article><h4>{esc(item["name"])} <span class="chip">{self.t(item["kind"])}</span></h4>'
                    f'{summary}{self.bullets(item["steps"], "ol", "steps")}{self.unsolved(item)}'
                    + (f'<p class="meta-line">{marks}</p>' if marks else "") + "</article>")
        return f'{self.title(b)}<div class="mechanics">{out}</div>'

    def b_scorecard(self, b):
        scores, own = compute_scores(b), b.get("own")
        ranked = sorted(b["products"], key=lambda p: (-scores[p][0], -scores[p][1]))
        bars = ""
        for name in ranked:
            low, high = scores[name]
            more = f' <span class="upto">{self.t("up_to")} {high}%</span>' if high > low else ""
            chip = f' <span class="chip chip-own">{self.t("own")}</span>' if name == own else ""
            bars += (f'<li{" class=own" if name == own else ""}><span class="bar-name">{esc(name)}{chip}</span>'
                     f'<span class="bar" aria-hidden="true"><i class="high" style="width:{high}%"></i>'
                     f'<i class="low" style="width:{low}%"></i></span>'
                     f'<span class="bar-value"><b>{low}%</b>{more}</span></li>')
        out = (f'<h3>{inline(b.get("title") or self.labels["scores_title"])}</h3>'
               f'<ol class="bars">{bars}</ol><p class="note">{self.t("scores_note")}</p>')

        weights = {3: "core", 2: "important", 1: "advanced"}
        head = "".join(f'<th scope="col">{esc(p)}</th>' for p in b["products"])
        groups = {}
        for feature in b["features"]:
            groups.setdefault(feature.get("category", ""), []).append(feature)
        body = ""
        for category, features in groups.items():
            body += "<tbody>"
            if category:
                body += f'<tr class="group"><th scope="rowgroup" colspan="{len(b["products"]) + 2}">{inline(category)}</th></tr>'
            for f in features:
                cells = "".join(
                    f'<td data-label="{plain(p)}"><span class="sc sc-{f["scores"][p]}">{self.t(f["scores"][p])}</span></td>'
                    for p in b["products"])
                body += (f'<tr><th scope="row">{inline(f["name"])}{self.marks(f)}</th>'
                         f'<td data-label="{self.t("weight")}">{self.t(weights[f["weight"]])} ({f["weight"]})</td>{cells}</tr>')
            body += "</tbody>"
        totals = "".join(f'<td data-label="{plain(p)}"><strong>{scores[p][0]}%</strong></td>' for p in b["products"])
        label = self.labels["matrix_title"]
        table = (f'<table class="matrix"><caption>{esc(label)}</caption><thead><tr><th scope="col">{self.t("feature")}</th>'
                 f'<th scope="col">{self.t("weight")}</th>{head}</tr></thead>{body}'
                 f'<tfoot><tr><th scope="row" colspan="2">{self.t("total")}</th>{totals}</tr></tfoot></table>')
        return out + f"<h4>{esc(label)}</h4>" + self.scroll(label, self.with_roles(table))

    def b_map(self, b):
        x, y = b["x"], b["y"]
        dots = keys = ""

        def side(value, axis):
            return axis["low"] if value < 50 else axis["high"]

        for p in b["points"]:
            role = p.get("role") if p.get("role") in ("today", "target") else "other"
            tag = f' <em>{self.t(role)}</em>' if role != "other" else ""
            dots += (f'<span class="dot dot-{role}" style="left:{p["x"]}%;bottom:{p["y"]}%">'
                     f'<b dir="auto">{esc(p["name"])}{tag}</b></span>')
            chip = f' ({self.t(role)})' if role != "other" else ""
            keys += (f'<li>{esc(p["name"])}{chip}: '
                     f'{esc(side(p["x"], x))}{self.lang["comma"]}{esc(side(p["y"], y))}</li>')
        note = (f'<p>{inline(b["target_evidence"])}{self.marks(b)}</p>' if b.get("target_evidence") else "")
        return (f'<h3>{inline(b.get("title") or self.labels["map_title"])}</h3><div class="map">'
                f'<div class="plot-wrap" aria-hidden="true" dir="ltr"><span class="ax ax-top">{esc(y["high"])}</span>'
                f'<span class="ax ax-low">{esc(x["low"])}</span><div class="plot"><div class="plot-in">{dots}</div></div>'
                f'<span class="ax ax-high">{esc(x["high"])}</span><span class="ax ax-bottom">{esc(y["low"])}</span></div>'
                f'<ul class="sr">{keys}</ul></div>{note}')

    def image(self, item):
        path = self.base / item["src"]
        mime = IMAGE_TYPES[path.suffix.lower()]
        return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"

    def b_screens(self, b):
        out = self.title(b)
        out += f'<p class="note">{self.t("screens_removed" if self.public else "screens_note")}</p>'
        for job in ("setup", "maintenance"):
            items = [i for i in b["items"] if i["job"] == job]
            if not items:
                continue
            flows = {}
            for i in items:
                flows.setdefault(i["competitor"], []).append(i)
            out += f'<h4 class="job">{self.t(job)} <small>{self.t(job + "_help")}</small></h4>'
            for name, steps in flows.items():
                out += self.flow(name, steps)
        return out

    def flow(self, name, steps):
        """One competitor's screens, in the order a person meets them."""
        bare = not any(i.get("src") for i in steps)
        cards, links = "", {}
        for n, i in enumerate(steps, 1):
            if i.get("url"):
                links[i["url"]] = i.get("article") or name
            media = ""
            if i.get("src") and not self.public:
                media = (f'<button type="button" class="shot"><img src="{self.image(i)}" alt="{esc(i["alt"])}">'
                         f'<span class="shot-label">{self.t("enlarge")}</span></button>')
            elif not i.get("src"):
                media = f'<p class="noshot"><strong>{self.t("no_screen")}</strong>{inline(i["missing_reason"])}</p>'
            number = f'<span class="step-n" aria-hidden="true">{n}</span>' if len(steps) > 1 else ""
            cards += (f'<li>{media}<div class="shot-body">{number}<div><p class="shot-title">{inline(i["title"])}</p>'
                      f'<p>{inline(i["shows"])}</p></div></div></li>')
        lessons = [i["takeaway"] for i in steps if i.get("takeaway")]
        lesson = f' {inline(lessons[0])}' if len(lessons) == 1 else self.bullets(lessons)
        found = " ".join(f'<a href="{esc(u)}">{self.t("source")}: {esc(t)}</a>' for u, t in links.items())
        return (f'<section class="flow{" is-bare" if bare else ""}"><h5>{esc(name)} <span class="chip">{self.t(steps[0]["kind"])}</span></h5>'
                f'<ol class="screens">{cards}</ol><div class="lesson"><strong>{self.t("takeaway")}:</strong>'
                f'{lesson}</div>' + (f'<p class="flow-links">{found}</p>' if found else "") + "</section>")

    def b_swot(self, b):
        out = ""
        for key in ("strengths", "weaknesses", "opportunities", "threats"):
            if b.get(key):
                out += f'<section class="q q-{key}"><h4>{self.t(key)}</h4>{self.bullets(b[key])}</section>'
        return f'{self.title(b)}<div class="swot">{out}</div>'

    def b_opportunities(self, b):
        out = "".join(
            f'<li><h4>{inline(i["title"])}{self.marks(i)}</h4><dl><div><dt>{self.t("why_now")}</dt><dd>{inline(i["why_now"])}</dd></div>'
            f'<div><dt>{self.t("unlocks")}</dt><dd>{inline(i["unlocks"])}</dd></div></dl></li>' for i in b["items"])
        return f'{self.title(b)}<ol class="opps">{out}</ol>'

    def b_roadmap(self, b):
        return (f'{self.title(b)}<div class="swot"><section class="q"><h4>{self.t("v1")}</h4>{self.bullets(b["v1"])}</section>'
                f'<section class="q"><h4>{self.t("v2")}</h4>{self.bullets(b["v2"])}</section></div>')

    def b_activities(self, b):
        out = ""
        for i in b["items"]:
            out += (f'<li><h4>{inline(i["name"])}</h4><p>{inline(i["why"])}</p><dl>'
                    f'<div><dt>{self.t("when")}</dt><dd>{inline(i["when"])}</dd></div>'
                    f'<div><dt>{self.t("how")}</dt><dd>{self.bullets(i["how"])}</dd></div>'
                    f'<div><dt>{self.t("outcome")}</dt><dd>{inline(i["outcome"])}</dd></div></dl></li>')
        return f'{self.title(b)}<ol class="opps">{out}</ol>'

    # page

    def team_only(self):
        """A reminder on the full version, when it says how the user's own product is doing."""
        judged = any(b.get("own") or b.get("strengths") or b.get("weaknesses")
                     for blocks in self.brief["sections"].values() for b in blocks)
        if self.public or not judged:
            return ""
        return (f'<div class="callout warning team-only" role="note"><p><strong>{self.t("team_only")}.</strong> '
                f'{self.t("team_only_note")}</p></div>')

    def page(self):
        meta, role = self.meta, self.meta["role"]
        titles = {**self.lang["titles"], **(meta.get("section_titles") or {})}
        summary = self.brief["summary"]
        marks = self.marks(summary)
        headline_marks = f'<p class="headline-marks">{marks}</p>' if marks else ""
        summary_html = (f'<section class="summary" id="summary" aria-labelledby="h-summary"><h2 id="h-summary">{self.t("summary")}</h2>'
                        f'<p class="headline">{inline(summary["headline"])}</p>{headline_marks}'
                        + (self.bullets(summary["points"]) if summary.get("points") else "") + "</section>")
        nav = f'<li><a href="#summary">{self.t("summary")}</a></li>'
        body = ""
        for key in ORDER[role]:
            point = (f'<p class="note">{self.t("section_removed")}</p>' if self.removed(key)
                     else f'<p class="point">{self.claim(self.brief["takeaways"][key])}</p>')
            blocks = self.blocks(self.brief["sections"][key])
            blind = ""
            if key in BLIND_SPOT[role]:
                blind = f'<p class="blind"><strong>{self.t("blind_spot")}.</strong> {self.t("blind_spot_" + role)}</p>'
            nav += f'<li><a href="#{key}">{esc(titles[key])}</a></li>'
            body += (f'<section class="sec" id="{key}" aria-labelledby="h-{key}"><div class="lead"><h2 id="h-{key}">'
                     f'{esc(titles[key])}</h2>{point}{blind}</div>{blocks}</section>')
        if self.sources:
            items = ""
            for n, s in enumerate(self.sources, 1):
                name = f'<a href="{esc(s["url"])}">{esc(s["title"])}</a>' if s.get("url") else esc(s["title"])
                extra = self.lang["comma"].join(esc(s[k]) for k in ("publisher", "date") if s.get(k))
                accessed = f'{self.t("accessed")} {esc(s["accessed"])}' if s.get("accessed") else ""
                tail = ". ".join(x for x in (extra, accessed) if x)
                items += f'<li id="source-{n}" tabindex="-1">{name}{". " + tail if tail else ""}</li>'
            nav += f'<li><a href="#sources">{self.t("sources")}</a></li>'
            body += f'<section class="sec sources" id="sources" aria-labelledby="h-sources"><div class="lead"><h2 id="h-sources">{self.t("sources")}</h2><ol>{items}</ol></div></section>'

        facts = [("market", meta["market"])]
        if (meta.get("product") or {}).get("name"):
            facts.append(("product", meta["product"]["name"]))
        facts += [("role", self.labels[role]), ("date", meta["date"])]
        facts_html = "".join(f'<div class="f-{k}"><dt>{self.t(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in facts)
        subtitle = f'<p class="sub">{inline(meta["subtitle"])}</p>' if meta.get("subtitle") else ""

        switch = ""
        if meta.get("alternate"):
            other = meta["alternate"]
            href = public_name(other["href"]) if self.public else other["href"]
            switch = (f'<p class="switch"><a href="{esc(href)}" lang="{other["lang"]}" hreflang="{other["lang"]}">'
                      f'{LANGUAGES[other["lang"]]["name"]}</a></p>')

        total = sum(self.counts.values())
        meter = ""
        if total:
            segs = "".join(f'<i class="seg-{k}" style="flex-grow:{v}"></i>' for k, v in self.counts.items() if v)
            legend = "".join(f'<li><span class="ev ev-{k}">{self.t(k)}</span> <b>{v}</b><small>{self.t(k + "_help")}</small></li>'
                             for k, v in self.counts.items())
            meter = (f'<section class="evidence" aria-labelledby="h-ev"><div class="ev-head"><h2 id="h-ev">{self.t("evidence_title")}</h2>'
                     f'<p>{self.t("evidence_note")}</p></div><div class="ev-body"><div class="meter" aria-hidden="true">{segs}</div><ul>{legend}</ul></div></section>')
        css = (ASSETS / "brief.css").read_text("utf-8")
        js = (ASSETS / "brief.js").read_text("utf-8")
        return f"""<!DOCTYPE html>
<html lang="{meta['lang']}" dir="{self.lang['dir']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(meta['title'])}</title>
<style>
{css}</style>
</head>
<body>
<a class="skip" href="#main">{self.t('skip')}</a>
<header class="wrap"><div class="hero"><div class="cover-top"><p>{self.t('kind')}</p>{switch}</div><div><h1>{esc(meta['title'])}</h1>{subtitle}</div><dl class="facts">{facts_html}</dl></div></header>
<div class="wrap layout">
<nav class="toc" aria-label="{self.t('contents')}"><p>{self.t('contents')}</p><ol>{nav}</ol></nav>
<main id="main" tabindex="-1"><div class="opening">{self.team_only()}{summary_html}{meter}</div>{body}
<nav class="pager" aria-label="{self.t('previous_tab')}, {self.t('next_tab')}" hidden><a class="prev" href="#summary"><small>{self.t('previous_tab')}</small><b></b></a><a class="next" href="#summary"><small>{self.t('next_tab')}</small><b></b></a></nav></main>
</div>
<footer class="wrap made"><p>{self.t('made')} <a href="https://imabdrabo.com">{self.t('maker')}</a></p></footer>
<dialog class="lightbox" aria-labelledby="lb-title"><div class="lb-bar"><p id="lb-title"></p><button type="button">{self.t('close')}</button></div><div class="lb-view" tabindex="0" role="region" aria-labelledby="lb-title"><img alt=""></div></dialog>
<script>
{js}</script>
</body>
</html>
"""


def public_name(href):
    """brief.ar.html -> brief.ar.public.html, so a shareable page never opens an internal one."""
    if safe_url(href) or href.endswith(".public.html"):
        return href
    return href[:-len(".html")] + ".public.html"


def use_utf8():
    """Windows may default to an encoding without Arabic, which would stop the script mid-print."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def load(path):
    try:
        return json.loads(Path(path).read_text("utf-8"))
    except FileNotFoundError:
        raise BriefError(f"File not found: {path}")
    except json.JSONDecodeError as e:
        raise BriefError(f"{path} is not valid JSON: line {e.lineno}, column {e.colno}: {e.msg}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build a GroundBrief from JSON.")
    parser.add_argument("brief", help="path to brief.json")
    parser.add_argument("-o", "--output", help="HTML file to write (default: next to the JSON)")
    parser.add_argument("--check", action="store_true", help="validate and print scores, write nothing")
    parser.add_argument("--public", action="store_true", help="leave out screenshots, blocks marked internal and your own product's score")
    args = parser.parse_args(argv)
    use_utf8()
    source = Path(args.brief)
    try:
        brief = load(source)
        errors, warnings = validate(brief, source.parent)
    except BriefError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except (AttributeError, TypeError, KeyError) as e:
        print(f"Error: the JSON does not have the expected shape ({e}). See references/schema.md.", file=sys.stderr)
        return 1
    for w in warnings:
        print(f"Warning: {w}", file=sys.stderr)
    for e in errors:
        print(f"Error: {e}", file=sys.stderr)
    if errors:
        print(f"\n{len(errors)} error(s). Nothing was built.", file=sys.stderr)
        return 1
    for blocks in brief["sections"].values():
        for block in blocks:
            if block["type"] == "scorecard":
                print("Scores:")
                for name, (low, high) in compute_scores(block).items():
                    print(f"  {name}: {low}%" + (f" (up to {high}%)" if high > low else ""))
    if args.check:
        print("The brief is valid.")
        return 0
    output = Path(args.output) if args.output else source.with_suffix(".public.html" if args.public else ".html")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(Renderer(brief, source.parent, args.public).page(), "utf-8")
    print(f"Built {output}")
    other = brief["meta"].get("alternate")
    if args.public and other:
        print(f'Warning: the language switch opens {public_name(other["href"])}. '
              "Build that version with --public too before sharing.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
