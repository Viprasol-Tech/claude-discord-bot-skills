#!/usr/bin/env python3
"""Check a Discord message payload against the API limits, or split long text into messages.

Part of claude-discord-bot-skills by Viprasol Tech Private Limited.

Usage:
  python discord_message_check.py check payload.json        # the JSON body you send to Create Message
  python discord_message_check.py split long.txt --limit 2000
  python discord_message_check.py --self-test

Limits from the Discord API docs (resources/message.mdx, components/reference.mdx,
resources/poll.mdx), checked 7 December 2026: content 2000, up to 10 embeds and
6000 embed characters in total (title 256, description 4096, 25 fields, field
name 256 / value 1024, footer 2048, author 256), 3 stickers, legacy messages up
to 5 action rows of 5 buttons or 1 select, IS_COMPONENTS_V2 (1 << 15) messages up
to 40 components with no content/embeds/poll/stickers and 4000 text-display
characters, custom_id 1-100 and unique, button label 80, link url 512, select options 25 with
label/value/description 100, poll question 300, 10 answers of 55, duration up to
32 days (768 h). Lengths are counted in Unicode code points. ERROR = the API
rejects it; WARN = it sends but probably not as intended. Exit codes: 0 ok,
1 errors, 2 unreadable input. `split` never cuts inside a line unless the line
itself is too long, and closes and reopens ``` code blocks across messages.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

V2 = 1 << 15
EMBED_LIMITS = {"title": 256, "description": 4096}
BUTTON, ACTION_ROW, SECTION, TEXT_DISPLAY, MEDIA_GALLERY = 2, 1, 9, 10, 12
SELECTS = {3, 5, 6, 7, 8}
PING_RE = re.compile(r"@(everyone|here)|<@&\d+>|<@!?\d+>")


def tlen(v) -> int:
    return len(v.strip()) if isinstance(v, str) else 0


def as_list(v, where, errors) -> list:
    if v is None:
        return []
    if not isinstance(v, list):
        errors.append(f"{where} must be a list")
        return []
    return v


def check_embeds(embeds, errors) -> None:
    if len(embeds) > 10:
        errors.append(f"embeds: {len(embeds)} > 10 per message")
    total = 0
    for i, e in enumerate(embeds):
        if not isinstance(e, dict):
            errors.append(f"embed {i}: must be an object")
            continue
        for key, lim in EMBED_LIMITS.items():
            if tlen(e.get(key)) > lim:
                errors.append(f"embed {i} {key}: {tlen(e.get(key))} > {lim} characters")
            total += tlen(e.get(key))
        fields = as_list(e.get("fields"), f"embed {i} fields", errors)
        if len(fields) > 25:
            errors.append(f"embed {i}: {len(fields)} fields > 25")
        for j, f in enumerate(fields):
            if not isinstance(f, dict):
                errors.append(f"embed {i} field {j}: must be an object")
                continue
            for key, lim in (("name", 256), ("value", 1024)):
                if not tlen(f.get(key)):
                    errors.append(f"embed {i} field {j}: {key} is required and cannot be blank")
                elif tlen(f.get(key)) > lim:
                    errors.append(f"embed {i} field {j} {key}: {tlen(f.get(key))} > {lim} characters")
                total += tlen(f.get(key))
        for part, key, lim in (("footer", "text", 2048), ("author", "name", 256)):
            sub = e.get(part)
            if isinstance(sub, dict):
                if tlen(sub.get(key)) > lim:
                    errors.append(f"embed {i} {part}.{key}: {tlen(sub.get(key))} > {lim} characters")
                total += tlen(sub.get(key))
    if total > 6000:
        errors.append(f"embeds: {total} characters in titles, descriptions, fields, footers and authors > 6000 total")


def walk(components, depth=0):
    """Yield every component dict (children, section accessories) in a message."""
    for c in components if isinstance(components, list) else []:
        if not isinstance(c, dict):
            yield None
            continue
        yield c
        yield from walk(c.get("components"), depth + 1)
        if isinstance(c.get("accessory"), dict):
            yield c["accessory"]


def check_component(c, ids, errors, warns) -> None:
    t = c.get("type")
    cid = c.get("custom_id")
    if cid is not None:
        if not isinstance(cid, str) or not 1 <= len(cid) <= 100:
            errors.append(f"component type {t}: custom_id must be a string of 1-100 characters")
        elif cid in ids:
            errors.append(f"custom_id {cid!r} is used twice in one message")
        else:
            ids.add(cid)
    if t == BUTTON:
        style = c.get("style")
        if style == 5:
            if not c.get("url") or cid is not None:
                errors.append("link button (style 5) needs url and cannot have a custom_id")
            elif isinstance(c.get("url"), str) and len(c["url"]) > 512:
                errors.append(f"link button url: {len(c['url'])} > 512 characters")
        elif style == 6:
            if not c.get("sku_id") or any(k in c for k in ("custom_id", "label", "url", "emoji")):
                errors.append("premium button (style 6) needs sku_id and no custom_id, label, url or emoji")
        elif style in (1, 2, 3, 4):
            if cid is None or "url" in c or "sku_id" in c:
                errors.append(f"button style {style} needs a custom_id and no url or sku_id")
        else:
            errors.append(f"button style {style!r} is not 1-6")
        if isinstance(c.get("label"), str) and len(c["label"]) > 80:
            errors.append(f"button label: {len(c['label'])} > 80 characters")
    elif t in SELECTS:
        opts = c.get("options")
        if t == 3:
            if not isinstance(opts, list) or not 1 <= len(opts) <= 25:
                n = len(opts) if isinstance(opts, list) else "no list of"
                errors.append(f"string select: {n} options (1-25 allowed)")
        elif opts is not None:
            errors.append(f"select type {t} (user, role, mentionable, channel) takes no options")
        mn, mx = c.get("min_values"), c.get("max_values")
        if isinstance(mx, int) and not isinstance(mx, bool) and mx < 1:
            errors.append("select max_values must be at least 1")
        if all(isinstance(v, int) and not isinstance(v, bool) for v in (mn, mx)) and mn > mx:
            errors.append("select min_values is larger than max_values")
        for o in opts if isinstance(opts, list) else []:
            for key in ("label", "value", "description"):
                if isinstance(o, dict) and isinstance(o.get(key), str) and len(o[key]) > 100:
                    errors.append(f"select option {key}: {len(o[key])} > 100 characters")
        for key in ("min_values", "max_values"):
            v = c.get(key)
            if v is not None and (not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= 25):
                errors.append(f"select {key} must be 0-25")
    elif t == SECTION:
        kids = c.get("components")
        n = len(kids) if isinstance(kids, list) else 0
        if not 1 <= n <= 3:
            errors.append(f"section: {n} child components (1-3 allowed)")
        if not isinstance(c.get("accessory"), dict):
            errors.append("section needs an accessory (a thumbnail or a button)")
    elif t == MEDIA_GALLERY:
        items = c.get("items")
        n = len(items) if isinstance(items, list) else 0
        if not 1 <= n <= 10:
            errors.append(f"media gallery: {n} items (1-10 allowed)")


def check_poll(poll, errors) -> None:
    if not isinstance(poll, dict):
        errors.append("poll must be an object")
        return
    q = (poll.get("question") or {}).get("text") if isinstance(poll.get("question"), dict) else None
    if not isinstance(q, str) or not q:
        errors.append("poll.question.text is required and must be a string")
    elif len(q) > 300:
        errors.append(f"poll question: {len(q)} > 300 characters")
    answers = poll.get("answers") or []
    if not isinstance(answers, list) or not 1 <= len(answers) <= 10:
        errors.append("poll: 1-10 answers")
    for a in answers if isinstance(answers, list) else []:
        text = ((a or {}).get("poll_media") or {}).get("text") if isinstance(a, dict) else None
        if isinstance(text, str) and len(text) > 55:
            errors.append(f"poll answer: {len(text)} > 55 characters")
    dur = poll.get("duration", 24)
    if not isinstance(dur, int) or isinstance(dur, bool) or not 1 <= dur <= 768:
        errors.append(f"poll duration {dur!r}: whole hours, at most 768 (32 days)")


def check(payload) -> tuple[list, list]:
    errors, warns = [], []
    if not isinstance(payload, dict):
        return ["the payload must be a JSON object"], []
    flags = payload.get("flags", 0)
    if not isinstance(flags, int) or isinstance(flags, bool):
        errors.append("flags must be an integer")
        flags = 0
    v2 = bool(flags & V2)
    content = payload.get("content")
    if content is not None and not isinstance(content, str):
        errors.append("content must be a string")
        content = None
    embeds = as_list(payload.get("embeds"), "embeds", errors)
    comps = as_list(payload.get("components"), "components", errors)
    stickers = as_list(payload.get("sticker_ids"), "sticker_ids", errors)
    ref = payload.get("message_reference")
    is_forward = isinstance(ref, dict) and ref.get("type") == 1
    if not any((content, embeds, comps, stickers, payload.get("poll"), payload.get("attachments"),
                payload.get("shared_client_theme"), is_forward)):
        errors.append("a message needs content, embeds, components, stickers, a poll or files "
                      "(only a forward, message_reference type 1, may have nothing else)")
    if v2:
        for key in ("content", "embeds", "sticker_ids", "poll", "shared_client_theme"):
            if payload.get(key):
                errors.append(f"IS_COMPONENTS_V2 messages cannot use {key}: use Text Display / Container components")
    if content and len(content) > 2000:
        errors.append(f"content: {len(content)} > 2000 characters (split it, or use an embed description up to 4096)")
    check_embeds(embeds, errors)
    if len(stickers) > 3:
        errors.append(f"sticker_ids: {len(stickers)} > 3")
    nonce = payload.get("nonce")
    if isinstance(nonce, str) and len(nonce) > 25:
        errors.append("nonce: more than 25 characters")
    if payload.get("poll") is not None:
        check_poll(payload["poll"], errors)

    # components
    all_c = list(walk(comps))
    if any(c is None for c in all_c):
        errors.append("every component must be an object")
    all_c = [c for c in all_c if c is not None]
    if v2:
        if len(all_c) > 40:
            errors.append(f"components: {len(all_c)} > 40 in one message")
        bad = [c for c in all_c if c.get("type") == TEXT_DISPLAY and not isinstance(c.get("content"), str)]
        if bad:
            errors.append("every text display needs a string content")
        text = sum(len(c["content"]) for c in all_c if c.get("type") == TEXT_DISPLAY and isinstance(c.get("content"), str))
        if text > 4000:
            errors.append(f"text displays: {text} > 4000 characters in total")
    else:
        if len(comps) > 5:
            errors.append(f"components: {len(comps)} action rows > 5")
        for i, row in enumerate(comps):
            if not isinstance(row, dict):
                continue
            if row.get("type") != ACTION_ROW:
                errors.append(f"component {i}: without IS_COMPONENTS_V2 the top level must be action rows (type 1); "
                              "set flags 32768 for sections, text displays and containers")
                continue
            row_kids = row.get("components")
            kids = [k for k in row_kids if isinstance(k, dict)] if isinstance(row_kids, list) else []
            if not kids:
                errors.append(f"action row {i}: needs a list of 1-5 components")
            buttons = sum(k.get("type") == BUTTON for k in kids)
            selects = sum(k.get("type") in SELECTS for k in kids)
            if buttons > 5 or (selects and (selects > 1 or buttons)):
                errors.append(f"action row {i}: up to 5 buttons, or exactly 1 select menu")
    ids: set = set()
    for c in all_c:
        check_component(c, ids, errors, warns)

    # mentions
    texts = [content or ""] + [c["content"] for c in all_c
                               if c.get("type") == TEXT_DISPLAY and isinstance(c.get("content"), str)]
    if any(PING_RE.search(t) for t in texts) and "allowed_mentions" not in payload:
        warns.append("the text contains @everyone/@here or user/role mentions and no allowed_mentions: they will ping "
                     "(send allowed_mentions {\"parse\": []} unless pinging is intended)")
    return errors, warns


OPEN_RE = re.compile(r"^ {0,3}(`{3,})([^`]*)$")      # CommonMark: no backticks in a backtick fence's info string
MAX_INFO = 20                                        # longer info strings are not repeated when a block is reopened


def split_text(text: str, limit: int = 2000) -> list[str]:
    """Split on line boundaries; close and reopen ``` code blocks that cross a part boundary."""
    if limit < 20:
        raise ValueError("limit must be at least 20")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    parts: list[str] = []
    cur = ""
    ticks = 0                                         # length of the open fence, 0 = not in a code block
    header = ""                                       # what reopens the block in the next part

    def flush() -> None:
        nonlocal cur
        if cur.strip() and cur != header:
            parts.append(cur.rstrip("\n") + ("\n" + "`" * ticks if ticks else ""))
        cur = header if ticks else ""

    for line in text.splitlines(keepends=True):
        body = line.rstrip("\n")
        closing = bool(ticks) and body.strip(" ") == "`" * len(body.strip(" ")) and len(body.strip(" ")) >= ticks
        m = None if ticks else OPEN_RE.match(body)
        if closing:
            if len(cur) + len(line) > limit:          # the block's end does not fit: flush already closes it
                flush()
                ticks, header = 0, ""
                cur = ""
                continue
            cur += line
            ticks, header = 0, ""
            continue
        if m:                                         # opening fence: it must fit with its own closer
            n = len(m.group(1))
            info = m.group(2).strip()
            new_header = "`" * n + (info if len(info) <= MAX_INFO else "") + "\n"
            if len(cur) + len(line) + n + 1 > limit:
                flush()
            ticks, header = n, new_header
            if len(cur) + len(line) + n + 1 > limit:    # absurdly long fence line: emit the bare fence
                line = new_header
            cur += line
            continue
        reserve = ticks + 1 if ticks else 0
        if len(cur) + len(line) + reserve <= limit:
            cur += line
            continue
        flush()
        while len(cur) + len(line) + reserve > limit:   # one line longer than a whole part: cut it
            room = max(1, limit - len(cur) - reserve)
            cur += line[:room]
            line = line[room:]
            parts.append(cur.rstrip("\n") + ("\n" + "`" * ticks if ticks else ""))
            cur = header if ticks else ""
        cur += line
    if cur.strip() and cur != header:
        parts.append(cur.rstrip("\n"))
    return parts


def self_test() -> None:
    ok = {"content": "Order filled", "allowed_mentions": {"parse": []},
          "embeds": [{"title": "BTC", "description": "x" * 4000, "fields": [{"name": "Price", "value": "1"}] * 25}],
          "components": [{"type": 1, "components": [
              {"type": 2, "style": 1, "label": "Close", "custom_id": "close:1"},
              {"type": 2, "style": 5, "label": "Chart", "url": "https://example.com"}]}]}
    e, w = check(ok)
    assert not e and not w, (e, w)
    bad = {"content": "@everyone " + "y" * 2000, "embeds": [{"title": "t" * 300, "fields": [{"name": "", "value": "v"}]}],
           "components": [{"type": 1, "components": [{"type": 2, "style": 5, "url": "https://x", "custom_id": "a"},
                                                     {"type": 3, "custom_id": "a", "options": []}]},
                          {"type": 9, "components": []}],
           "poll": {"question": {"text": "q" * 301}, "answers": [{"poll_media": {"text": "a" * 56}}], "duration": 800}}
    e, w = check(bad)
    text = "\n".join(e)
    for needle in ("content: 2010", "title: 300", "name is required", "link button", "used twice",
                   "exactly 1 select", "string select: 0", "top level must be action rows", "poll question",
                   "poll answer", "poll duration"):
        assert needle in text, (needle, text)
    assert w and "allowed_mentions" in w[0]
    big = {"embeds": [{"description": "d" * 4096}, {"description": "d" * 2000}]}
    assert any("> 6000 total" in x for x in check(big)[0])
    v2 = {"flags": V2, "content": "hi", "components": [{"type": 10, "content": "z" * 4001}]}
    e, _ = check(v2)
    assert any("cannot use content" in x for x in e) and any("4001 > 4000" in x for x in e)
    many = {"flags": V2, "components": [{"type": 17, "components": [{"type": 10, "content": "a"}] * 40}]}
    assert any("41 > 40" in x for x in check(many)[0])
    assert check([])[0] and check({})[0] and check({"content": 5})[0]
    odd = [{"components": [{"type": 1, "components": [{"type": 3, "custom_id": "s", "options": 5}]}]},
           {"components": [{"type": 1, "components": [{"type": 2, "style": 1, "custom_id": ["x"]}]}]},
           {"flags": V2, "components": [{"type": 10, "content": 7}, {"type": 9, "components": 3},
                                         {"type": 12, "items": 2}]},
           {"poll": {"question": {"text": 5}, "answers": []}},
           {"components": [{"type": 1, "components": 5}]}]
    for o in odd:
        assert check(o)[0], o                          # reported, never a crash
    assert any("takes no options" in x for x in check(
        {"components": [{"type": 1, "components": [{"type": 6, "custom_id": "r", "options": []}]}]})[0])
    assert any("only a forward" in x for x in check({"message_reference": {"message_id": "1"}})[0])
    assert not check({"message_reference": {"type": 1, "message_id": "1", "channel_id": "2"}})[0]
    assert any("shared_client_theme" in x for x in check({"flags": V2, "shared_client_theme": {"x": 1},
                                                         "components": [{"type": 10, "content": "a"}]})[0])
    longurl = {"components": [{"type": 1, "components": [{"type": 2, "style": 5, "label": "x",
                                                          "url": "https://e.com/" + "a" * 600}]}]}
    assert any("512" in x for x in check(longurl)[0])
    # split keeps code fences balanced and every part under the limit
    src = "intro\n```py\n" + "\n".join(f"print({i})" for i in range(400)) + "\n```\nafter\n"
    parts = split_text(src, 500)
    assert all(len(p) <= 500 for p in parts), max(map(len, parts))
    assert all(p.count("```") % 2 == 0 for p in parts), [p.count("```") for p in parts]
    joined = "".join(parts).replace("```\n```py\n", "")
    assert "print(399)" in joined and "after" in parts[-1]
    long = split_text("z" * 4500, 2000)
    assert [len(p) for p in long] == [2000, 2000, 500]

    def fence_lines(part):
        return [ln for ln in part.split("\n") if OPEN_RE.match(ln) or (ln.strip() and set(ln.strip()) == {"`"})]

    def plain(chunks):
        return "".join(ln for c in chunks for ln in c.split("\n") if not fence_lines(ln))

    cases = ["```\n" + "x" * 1997 + "\n```", "```py\n" + "y" * 2500 + "\n```\nend", "a\r\nb\r\n" * 700,
             "````md\n```\ninner\n```\n" + "q\n" * 900 + "````\nafter", "```inline``` text\n" + "w " * 1500,
             "```" + "z" * 60 + "\ncode\n```"]
    for src in cases:
        for lim in (20, 100, 2000):
            out = split_text(src, lim)
            assert all(len(x) <= lim for x in out), (lim, max(len(x) for x in out))
            src_plain = plain([src.replace("\r\n", "\n")])
            assert plain(out) == src_plain, (src[:30], lim)
    out = split_text("````md\n```\ninner\n```\n" + "q\n" * 900 + "````", 500)
    assert all(x.startswith("````md") and x.endswith("````") for x in out), [x[:8] + x[-6:] for x in out]
    out = split_text("```inline``` text\n" + "w " * 1500, 2000)
    assert all(x.count("```") % 2 == 0 for x in out)
    print("discord_message_check self-test passed")


def main() -> int:
    ap = argparse.ArgumentParser(description="Check a Discord message payload, or split text into messages")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("check")
    c.add_argument("file")
    s = sub.add_parser("split")
    s.add_argument("file")
    s.add_argument("--limit", type=int, default=2000)
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    try:
        with open(a.file, encoding="utf-8-sig") as fh:
            raw = fh.read()
        if a.cmd == "check":
            errors, warns = check(json.loads(raw))
            for m in errors:
                print("ERROR", m)
            for m in warns:
                print("WARN ", m)
            print(f"{len(errors)} error(s), {len(warns)} warning(s)" if errors or warns else "ok: within Discord's limits")
            return 1 if errors else 0
        if a.cmd == "split":
            parts = split_text(raw, a.limit)
            for i, p in enumerate(parts, 1):
                print(f"----- message {i}/{len(parts)} ({len(p)} characters) -----")
                print(p)
            return 0
        ap.print_help()
        return 2
    except (OSError, ValueError, UnicodeDecodeError, RecursionError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001 - malformed input must exit 2, never look like "errors found" (1)
        print(f"error: could not process the input ({type(exc).__name__}: {exc})", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
