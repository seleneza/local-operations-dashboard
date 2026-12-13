#!/usr/bin/env python3
"""Sanitized, CSV-only adaptation of the local hospitality operations classifier.

This is a documented derivative, not a byte-for-byte copy of the operational file.
It never reads WhatsApp, Contacts, cloud storage, or the original SQLite database.
"""
from __future__ import annotations
import argparse, csv, json, re
from collections import Counter
from datetime import date, datetime
from pathlib import Path

CATEGORIES = {
    "reservations": "Reservations & events", "operations": "Operations & service",
    "hr": "People & staffing", "revenue": "Revenue & costs",
    "projects": "Projects", "incidents": "Guest issues", "vendors": "Vendors",
    "meetings": "Meetings & decisions", "group": "Group operations", "inbox": "Needs review",
}
CATEGORY_RULES = [
    ("reservations", r"\b(reserv|booking|guest list|event|party|vip|dinner|covers?)\b"),
    ("hr", r"\b(staff|team|schedule|shift|hiring|employee|training|payroll)\b"),
    ("revenue", r"\b(revenue|sales|invoice|payment|cost|budget|forecast)\b"),
    ("projects", r"\b(project|renovation|opening|launch|marketing|development)\b"),
    ("incidents", r"\b(incident|complaint|camera|injury|claim)\b"),
    ("vendors", r"\b(vendor|supplier|compliance|purchase order)\b"),
    ("meetings", r"\b(meeting|minutes|recap|action item|follow.?up|decision)\b"),
    ("operations", r"\b(service|operations|opening|closing|maintenance|inventory|quality)\b"),
]
STOPWORDS = set("the and for from with this that what when were your you are was have has had our their they them then than into onto over under after before here there about would could should please thanks team staff guest venue date day night dinner event meeting request confirm send status done open new".split())
EVENT_CONTEXT = re.compile(r"\b(dinner|lunch|brunch|reservation|booking|event|party|wedding|meeting|deadline|due date|scheduled|planned|visit|launch|opening)\b", re.I)
FUTURE_CONTEXT = re.compile(r"\b(upcoming|future|next|planning|planned|will)\b", re.I)
MONTHS = {"january":1,"february":2,"march":3,"april":4,"may":5,"june":6,"july":7,"august":8,"september":9,"october":10,"november":11,"december":12}

def site_for(text: str, channel: str, sites: list[str]) -> str:
    hay = f"{channel} {text}".casefold()
    for site in sites:
        if site.casefold() not in {"group", "unassigned"} and site.casefold() in hay:
            return site
    if "manager" in channel.casefold() or "group" in channel.casefold():
        return next((s for s in sites if s.casefold() == "group"), "Unassigned")
    return next((s for s in sites if s.casefold() == "unassigned"), "Unassigned")

def category_for(text: str, channel: str) -> str:
    ch = channel.casefold()
    if "reservation" in ch: return "reservations"
    if "hr" in ch: return "hr"
    for category, pattern in CATEGORY_RULES:
        if re.search(pattern, text, re.I): return category
    return "group" if "manager" in ch or "group" in ch else "inbox"

def tokens(text: str) -> set[str]:
    return {w.casefold() for w in re.findall(r"[A-Za-z][A-Za-z0-9'-]{3,}", text or "") if w.casefold() not in STOPWORDS}

def event_dates(text: str, today: date) -> list[date]:
    found = []
    patterns = [r"(?<!\d)(20\d{2})-(\d{1,2})-(\d{1,2})(?!\d)", r"(?<!\d)(\d{1,2})\.(\d{1,2})\.(20\d{2})(?!\d)"]
    for pattern in patterns:
        for m in re.finditer(pattern, text):
            try:
                y, mo, d = map(int, m.groups()) if pattern == patterns[0] else (int(m.group(3)), int(m.group(2)), int(m.group(1)))
                when = date(y, mo, d)
                if EVENT_CONTEXT.search(text[max(0,m.start()-70):m.end()+70]): found.append(when)
            except ValueError: pass
    month_pattern = "|".join(MONTHS)
    for m in re.finditer(rf"\b({month_pattern})\s+(\d{{1,2}})(?:,?\s+(20\d{{2}}))?\b", text, re.I):
        year = int(m.group(3)) if m.group(3) else today.year
        try:
            when = date(year, MONTHS[m.group(1).casefold()], int(m.group(2)))
            snippet = text[max(0,m.start()-70):m.end()+70]
            if not m.group(3) and (today-when).days > 30 and FUTURE_CONTEXT.search(snippet): when = date(year+1, when.month, when.day)
            if EVENT_CONTEXT.search(snippet): found.append(when)
        except ValueError: pass
    return found

def completion_confirmed(text: str) -> bool:
    """Conservative keyword heuristic; uncertain/negated statements stay open."""
    if re.search(r"\b(not|never|pending|awaiting|incomplete|unresolved)\b|n['’]t\b|\?", text, re.I):
        return False
    return bool(re.search(r"\b(resolved|closed|completed|done|fixed|cancelled|paid|delivered)\b", text, re.I))


def make_topics(records: list[dict], today: date | None = None) -> list[dict]:
    today = today or date.today(); groups = []; native = {}; candidates = []
    for i, row in enumerate(records):
        thread = row.get("thread_id", "").strip()
        if thread: native.setdefault(f"{row['source']}:{thread}", []).append(i)
        else: candidates.append(i)
    groups.extend(native.values())
    candidates.sort(key=lambda i: (records[i].get("date", ""), i))
    row_tokens = {i: tokens(records[i].get("text", "") + " " + records[i].get("subject", "")) for i in candidates}
    for i in candidates:
        if not row_tokens[i] or len(records[i].get("text", "")) < 22:
            groups.append([i]); continue
        row = records[i]; placed = False
        for group in reversed(groups):
            prior = records[group[-1]]
            if prior.get("thread_id") or any(prior.get(k) != row.get(k) for k in ("source", "site", "category", "channel")): continue
            try:
                if abs((date.fromisoformat(row["date"][:10])-date.fromisoformat(prior["date"][:10])).days) > 14: continue
            except (ValueError, KeyError, TypeError): pass
            a, b = row_tokens[i], row_tokens.get(group[-1], set())
            if len(a & b) >= 2 and len(a & b) / max(1, len(a | b)) >= .22:
                group.append(i); placed = True; break
        if not placed: groups.append([i])
    topics = []; closing = re.compile(r"\b(resolved|closed|completed|done|fixed|cancelled|paid|delivered)\b", re.I)
    for n, indices in enumerate(groups, 1):
        indices.sort(key=lambda i: records[i].get("date", "")); first, last = records[indices[0]], records[indices[-1]]
        context = " ".join((records[i].get("subject", "") + " " + records[i].get("text", "")) for i in indices)
        dates = event_dates(context, today); event_date = max(dates) if dates else None
        status = "Archived" if event_date and event_date < today else ("New" if len(indices)==1 else ("Completed" if completion_confirmed(last.get("text", "")) else "In progress"))
        steps=[]
        for step_no, i in enumerate(indices, 1):
            records[i]["topic_id"] = f"topic-{n:04d}"; records[i]["topic_state"] = status
            steps.append({"date":records[i].get("date",""),"source":records[i].get("source",""),"sender":records[i].get("sender",""),"text":records[i].get("text",""),"url":records[i].get("url",""),"step":step_no})
        topics.append({"id":f"topic-{n:04d}","title":first.get("topic_hint") or first.get("subject") or "Untitled topic","site":first.get("site","Unassigned"),"category":first.get("category","inbox"),"source":first.get("source",""),"url":first.get("url",""),"first_date":first.get("date",""),"last_date":last.get("date",""),"state":status,"event_date":event_date.isoformat() if event_date else "","steps":steps})
    return topics

def read_rows(csv_path: Path, sites: list[str]) -> list[dict]:
    out=[]
    with csv_path.open(newline="", encoding="utf-8-sig") as stream:
        for i, row in enumerate(csv.DictReader(stream), 1):
            text=" ".join((row.get(k) or "") for k in ("text", "body", "subject"))
            channel=row.get("channel") or ""
            out.append({"id":row.get("id") or f"sample:{i}","source":row.get("source") or "Sample","site":row.get("site") or site_for(text,channel,sites),"category":row.get("category") or category_for(text,channel),"date":row.get("date") or "","sender":row.get("sender") or "Example sender","subject":row.get("subject") or channel or "Sample item","text":text,"status":row.get("status") or "Review","priority":row.get("priority") or "Normal","channel":channel,"thread_id":row.get("thread_id") or "","topic_hint":row.get("topic_hint") or row.get("subject") or "","url":row.get("url") or ""})
    return out

def main() -> None:
    parser=argparse.ArgumentParser(description="Classify a supplied CSV and write a local dashboard data snapshot.")
    parser.add_argument("--input", type=Path, required=True, help="CSV with sample or user-provided rows")
    parser.add_argument("--output-dir", type=Path, required=True, help="New or existing output folder")
    parser.add_argument("--config", type=Path, help="Optional JSON with a generic sites list")
    parser.add_argument("--actions", type=Path, help="Optional generic actions CSV")
    parser.add_argument("--as-of", type=date.fromisoformat, default=date(2026, 12, 12), help="Reference date, default: 2026-12-12")
    args=parser.parse_args()
    sites=["Venue A","Venue B","Venue C","Group","Unassigned"]
    if args.config:
        cfg=json.loads(args.config.read_text(encoding="utf-8")); sites=cfg.get("sites", sites)
    records=read_rows(args.input, sites); topics=make_topics(records, args.as_of)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    actions=[]
    if args.actions:
        with args.actions.open(newline="",encoding="utf-8-sig") as stream:
            actions=list(csv.DictReader(stream))
    payload={"messages":records,"topics":topics,"actions":actions}
    now=datetime.now().astimezone().isoformat(timespec="seconds")
    (args.output_dir/"data.js").write_text("window.MH_DATA = "+json.dumps(payload,ensure_ascii=False)+";\nwindow.MH_UPDATED = "+json.dumps(now)+";\n",encoding="utf-8")
    counts=Counter(row["source"] for row in records)
    (args.output_dir/"status.json").write_text(json.dumps({"updated":now,"items":len(records),"topics":len(topics),"as_of":args.as_of.isoformat(),"sources":dict(counts)},indent=2),encoding="utf-8")
    print(f"Built local demo snapshot: {len(records)} items, {len(topics)} topics; output: {args.output_dir}")
if __name__=="__main__": main()
