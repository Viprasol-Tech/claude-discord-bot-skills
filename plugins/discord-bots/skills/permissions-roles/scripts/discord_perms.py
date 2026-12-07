#!/usr/bin/env python3
"""Discord permissions: decode and encode bitfields, build install links, explain channel access.

Part of claude-discord-bot-skills by Viprasol Tech Private Limited.

Usage:
  python discord_perms.py decode 274877975552
  python discord_perms.py encode send_messages EmbedLinks "Read Message History"
  python discord_perms.py invite --client-id 123456789012345678 send_messages embed_links
  python discord_perms.py explain state.json --need send_messages embed_links
  python discord_perms.py --self-test

`explain` applies Discord's documented algorithm (topics/permissions.mdx:
base permissions, ADMINISTRATOR, @everyone / role / member overwrites, the
implicit VIEW_CHANNEL and SEND_MESSAGES denials, threads needing
SEND_MESSAGES_IN_THREADS, and timed-out members keeping only VIEW_CHANNEL and
READ_MESSAGE_HISTORY). state.json (permission values are integers or decimal
strings, as the API sends them):

  {"owner": false, "everyone": "1024", "roles": ["2048"],
   "overwrites": {"everyone": {"allow": "0", "deny": "2048"},
                  "roles": [{"allow": "2048", "deny": "0"}],
                  "member": {"allow": "0", "deny": "0"}},
   "timed_out": false, "thread": false, "private_thread": false, "thread_member": false}

Booleans must be JSON true/false. In a thread, sending uses SEND_MESSAGES_IN_THREADS and
`--need send_messages` checks that; private threads are visible only to members and
MANAGE_THREADS.

Flags from the Discord API docs, checked 7 December 2026. Exit codes: 0 ok,
1 a needed permission is missing, 2 bad input.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from urllib.parse import urlencode

FLAGS = {
    "CREATE_INSTANT_INVITE": 0, "KICK_MEMBERS": 1, "BAN_MEMBERS": 2, "ADMINISTRATOR": 3, "MANAGE_CHANNELS": 4,
    "MANAGE_GUILD": 5, "ADD_REACTIONS": 6, "VIEW_AUDIT_LOG": 7, "PRIORITY_SPEAKER": 8, "STREAM": 9,
    "VIEW_CHANNEL": 10, "SEND_MESSAGES": 11, "SEND_TTS_MESSAGES": 12, "MANAGE_MESSAGES": 13, "EMBED_LINKS": 14,
    "ATTACH_FILES": 15, "READ_MESSAGE_HISTORY": 16, "MENTION_EVERYONE": 17, "USE_EXTERNAL_EMOJIS": 18,
    "VIEW_GUILD_INSIGHTS": 19, "CONNECT": 20, "SPEAK": 21, "MUTE_MEMBERS": 22, "DEAFEN_MEMBERS": 23,
    "MOVE_MEMBERS": 24, "USE_VAD": 25, "CHANGE_NICKNAME": 26, "MANAGE_NICKNAMES": 27, "MANAGE_ROLES": 28,
    "MANAGE_WEBHOOKS": 29, "MANAGE_GUILD_EXPRESSIONS": 30, "USE_APPLICATION_COMMANDS": 31, "REQUEST_TO_SPEAK": 32,
    "MANAGE_EVENTS": 33, "MANAGE_THREADS": 34, "CREATE_PUBLIC_THREADS": 35, "CREATE_PRIVATE_THREADS": 36,
    "USE_EXTERNAL_STICKERS": 37, "SEND_MESSAGES_IN_THREADS": 38, "USE_EMBEDDED_ACTIVITIES": 39,
    "MODERATE_MEMBERS": 40, "VIEW_CREATOR_MONETIZATION_ANALYTICS": 41, "USE_SOUNDBOARD": 42,
    "CREATE_GUILD_EXPRESSIONS": 43, "CREATE_EVENTS": 44, "USE_EXTERNAL_SOUNDS": 45, "SEND_VOICE_MESSAGES": 46,
    "SET_VOICE_CHANNEL_STATUS": 48, "SEND_POLLS": 49, "USE_EXTERNAL_APPS": 50, "PIN_MESSAGES": 51,
    "BYPASS_SLOWMODE": 52,
}
# marked * in the docs: need the owner's 2FA on guilds with server-wide 2FA (** on MODERATE_MEMBERS is the timeout note)
NEEDS_2FA = {"KICK_MEMBERS", "BAN_MEMBERS", "ADMINISTRATOR", "MANAGE_CHANNELS", "MANAGE_GUILD", "MANAGE_MESSAGES",
             "MANAGE_ROLES", "MANAGE_WEBHOOKS", "MANAGE_GUILD_EXPRESSIONS", "MANAGE_THREADS",
             "VIEW_CREATOR_MONETIZATION_ANALYTICS"}
ALIASES = {"MANAGE_PERMISSIONS": "MANAGE_ROLES", "USE_VOICE_ACTIVITY": "USE_VAD", "TIMEOUT_MEMBERS": "MODERATE_MEMBERS",
           "READ_MESSAGES": "VIEW_CHANNEL", "MANAGE_EMOJIS_AND_STICKERS": "MANAGE_GUILD_EXPRESSIONS",
           "USE_SLASH_COMMANDS": "USE_APPLICATION_COMMANDS", "MANAGE_EXPRESSIONS": "MANAGE_GUILD_EXPRESSIONS",
           # discord.py attribute names that differ from the API names
           "EXTERNAL_EMOJIS": "USE_EXTERNAL_EMOJIS", "EXTERNAL_STICKERS": "USE_EXTERNAL_STICKERS",
           "USE_VOICE_ACTIVATION": "USE_VAD", "MANAGE_EMOJIS": "MANAGE_GUILD_EXPRESSIONS",
           "CREATE_EXPRESSIONS": "CREATE_GUILD_EXPRESSIONS", "USE_EXTERNAL_APPS": "USE_EXTERNAL_APPS",
           "VIEW_GUILD_INSIGHTS": "VIEW_GUILD_INSIGHTS", "SEND_TTS": "SEND_TTS_MESSAGES"}
CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")
ALL = sum(1 << b for b in FLAGS.values())
BIT = {name: 1 << b for name, b in FLAGS.items()}
SEND_DEPENDENT = ("MENTION_EVERYONE", "SEND_TTS_MESSAGES", "ATTACH_FILES", "EMBED_LINKS")
TIMEOUT_KEEP = BIT["VIEW_CHANNEL"] | BIT["READ_MESSAGE_HISTORY"]


def norm(name: str) -> str:
    """send_messages, SendMessages, 'Send Messages', SEND-MESSAGES -> SEND_MESSAGES (plus client names)."""
    s = re.sub(r"[ .\-]+", "_", name.strip())
    key = CAMEL.sub("_", s).upper() if not s.isupper() else s
    key = re.sub(r"_+", "_", key).strip("_")
    key = ALIASES.get(key, key)
    if key not in FLAGS:
        raise ValueError(f"unknown permission {name!r}")
    return key


def to_int(v) -> int:
    if isinstance(v, bool):
        raise TypeError("permission value must be an integer or a decimal string")
    if isinstance(v, int):
        n = v
    elif isinstance(v, str) and v.strip().isascii() and v.strip().isdigit():
        n = int(v.strip())
    else:
        raise ValueError(f"permission value {v!r} is not an integer or decimal string")
    if n < 0:
        raise ValueError("permission value cannot be negative")
    return n


def decode(value: int) -> tuple[list[str], int]:
    names = [n for n, b in sorted(FLAGS.items(), key=lambda kv: kv[1]) if value >> b & 1]
    return names, value & ~ALL


def encode(names: list[str]) -> int:
    return sum(BIT[norm(n)] for n in set(names))


def invite_url(client_id: str, perms: int, scopes: list[str], integration_type: int | None) -> str:
    if not client_id.isdigit() or not 17 <= len(client_id) <= 20:
        raise ValueError("client id must be the application's numeric id (17-20 digits)")
    q = {"client_id": client_id, "scope": " ".join(scopes)}
    if "bot" in scopes:
        q["permissions"] = str(perms)
    if integration_type is not None:
        q["integration_type"] = str(integration_type)
    return "https://discord.com/oauth2/authorize?" + urlencode(q)


def ow(d) -> tuple[int, int]:
    if not d:
        return 0, 0
    if not isinstance(d, dict):
        raise TypeError("an overwrite must be an object with allow and deny")
    return to_int(d.get("allow", 0)), to_int(d.get("deny", 0))


def flag(state: dict, key: str) -> bool:
    v = state.get(key, False)
    if not isinstance(v, bool):
        raise TypeError(f"{key} must be true or false (JSON boolean), got {v!r}")
    return v


def effective(state: dict) -> tuple[int, list[str]]:
    """Channel permissions for one member, with the reasons that changed them."""
    if not isinstance(state, dict):
        raise TypeError("state must be a JSON object")
    notes = []
    owner, timed_out, thread = flag(state, "owner"), flag(state, "timed_out"), flag(state, "thread")
    private, member_of = flag(state, "private_thread"), flag(state, "thread_member")
    roles = state.get("roles", [])
    if not isinstance(roles, list):
        raise TypeError("roles must be a list of permission values, one per role")
    over = state.get("overwrites", {})
    if not isinstance(over, dict) or not isinstance(over.get("roles", []), list):
        raise TypeError("overwrites must be an object; overwrites.roles must be a list")
    if owner:
        return ALL, ["guild owner: every permission"]
    base = to_int(state.get("everyone", 0))
    for r in roles:
        base |= to_int(r)
    if base & BIT["ADMINISTRATOR"]:
        return ALL, ["ADMINISTRATOR: every permission, overwrites and timeouts do not apply"]
    perms = base
    a, d = ow(over.get("everyone"))
    perms = (perms & ~d) | a
    allow = deny = 0
    for item in over.get("roles") or []:
        ra, rd = ow(item)
        allow, deny = allow | ra, deny | rd
    perms = (perms & ~deny) | allow
    ma, md = ow(over.get("member"))
    perms = (perms & ~md) | ma
    if perms != base:
        notes.append("channel overwrites changed the guild permissions")
    if timed_out:
        perms &= TIMEOUT_KEEP
        notes.append("timed out: only VIEW_CHANNEL and READ_MESSAGE_HISTORY remain")
    if not perms & BIT["VIEW_CHANNEL"]:
        notes.append("no VIEW_CHANNEL: every other channel permission is implicitly denied")
        perms = 0
    if thread and private and perms and not (perms & BIT["MANAGE_THREADS"] or member_of):
        notes.append("private thread: only its members and MANAGE_THREADS can see it")
        perms = 0
    send = "SEND_MESSAGES_IN_THREADS" if thread else "SEND_MESSAGES"
    if thread and perms:
        notes.append("in a thread, sending uses SEND_MESSAGES_IN_THREADS (the parent's SEND_MESSAGES does not count)")
        perms &= ~BIT["SEND_MESSAGES"]
    if not perms & BIT[send]:
        lost = [n for n in SEND_DEPENDENT if perms & BIT[n]]
        if lost:
            notes.append(f"no {send}, so these are implicitly denied: " + ", ".join(lost))
        for n in SEND_DEPENDENT:
            perms &= ~BIT[n]
    return perms, notes


def self_test() -> None:
    assert encode(["send_messages", "EmbedLinks", "Read Message History"]) == (1 << 11) | (1 << 14) | (1 << 16)
    assert norm("USE_VAD") == "USE_VAD" and norm("UseVAD") == "USE_VAD" and norm("Timeout Members") == "MODERATE_MEMBERS"
    names, unknown = decode((1 << 3) | (1 << 47) | (1 << 60))
    assert names == ["ADMINISTRATOR"] and unknown == (1 << 47) | (1 << 60)
    assert decode(2147483648)[0] == ["USE_APPLICATION_COMMANDS"]
    url = invite_url("157730590492196864", 1, ["bot", "applications.commands"], 0)
    assert url == ("https://discord.com/oauth2/authorize?client_id=157730590492196864&scope=bot+applications.commands"
                   "&permissions=1&integration_type=0"), url
    try:
        invite_url("abc", 0, ["bot"], None)
    except ValueError:
        pass
    else:
        raise AssertionError("bad client id accepted")
    view, send, embed = BIT["VIEW_CHANNEL"], BIT["SEND_MESSAGES"], BIT["EMBED_LINKS"]
    # role overwrite allow beats @everyone deny; member deny beats role allow
    st = {"everyone": str(view | send), "roles": [str(embed)],
          "overwrites": {"everyone": {"allow": "0", "deny": str(send)}, "roles": [{"allow": str(send), "deny": "0"}]}}
    p, _ = effective(st)
    assert p & send and p & embed
    st["overwrites"]["member"] = {"allow": "0", "deny": str(send)}
    p, notes = effective(st)
    assert not p & send and not p & embed and any("implicitly denied" in n for n in notes)
    # two roles: deny on one, allow on another -> allowed (role order does not matter)
    p, _ = effective({"everyone": "0", "roles": [str(view)], "overwrites": {"roles": [
        {"allow": "0", "deny": str(view)}, {"allow": str(view), "deny": "0"}]}})
    assert p & view
    assert effective({"everyone": str(send), "roles": []})[0] == 0             # no VIEW_CHANNEL -> nothing
    adm = effective({"everyone": "0", "roles": [str(BIT["ADMINISTRATOR"])], "timed_out": True})
    assert adm[0] == ALL
    to = effective({"everyone": str(view | send | BIT["READ_MESSAGE_HISTORY"]), "timed_out": True})
    assert to[0] == view | BIT["READ_MESSAGE_HISTORY"]
    smit = BIT["SEND_MESSAGES_IN_THREADS"]
    th = effective({"everyone": str(view | send | embed), "thread": True})
    assert not th[0] & send and not th[0] & embed                     # parent SEND_MESSAGES does not count
    th2 = effective({"everyone": str(view | smit | embed), "thread": True,
                     "overwrites": {"roles": [], "everyone": {"allow": "0", "deny": str(send)}}})
    assert th2[0] & smit and th2[0] & embed and not th2[0] & send      # parent deny of SEND_MESSAGES irrelevant
    priv = {"everyone": str(view | smit), "thread": True, "private_thread": True}
    assert effective(priv)[0] == 0 and effective({**priv, "thread_member": True})[0] & smit
    for nm, want in (("SendTTSMessages", "SEND_TTS_MESSAGES"), ("external_emojis", "USE_EXTERNAL_EMOJIS"),
                     ("use_voice_activation", "USE_VAD"), ("manage_emojis", "MANAGE_GUILD_EXPRESSIONS"),
                     ("create_expressions", "CREATE_GUILD_EXPRESSIONS"), ("ManageGuildExpressions",
                                                                           "MANAGE_GUILD_EXPRESSIONS"),
                     ("UseVAD", "USE_VAD"), ("SEND_MESSAGES", "SEND_MESSAGES"), ("ViewAuditLog", "VIEW_AUDIT_LOG")):
        assert norm(nm) == want, (nm, norm(nm))
    for bad in ({"everyone": -1}, {"everyone": True}, {"everyone": "1.5"}, {"overwrites": {"everyone": "x"}},
                {"roles": "2048"}, {"owner": "false"}, {"thread": "false"}, {"overwrites": "x"},
                {"overwrites": {"roles": {"a": 1}}}, {"everyone": "²"}, []):
        try:
            effective(bad)
        except (ValueError, TypeError):
            pass
        else:
            raise AssertionError(f"accepted {bad}")
    print("discord_perms self-test passed")


def main() -> int:
    ap = argparse.ArgumentParser(description="Discord permission bitfields, install links and channel access")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    d = sub.add_parser("decode", help="integer -> permission names")
    d.add_argument("value")
    e = sub.add_parser("encode", help="permission names -> integer")
    e.add_argument("names", nargs="+")
    i = sub.add_parser("invite", help="build an OAuth2 install link")
    i.add_argument("--client-id", required=True)
    i.add_argument("--scopes", nargs="+", default=["bot", "applications.commands"])
    i.add_argument("--integration-type", type=int, choices=(0, 1), default=0, help="0 guild install, 1 user install")
    i.add_argument("names", nargs="*")
    x = sub.add_parser("explain", help="effective channel permissions from a JSON state file")
    x.add_argument("file")
    x.add_argument("--need", nargs="*", default=[])
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return 0
    try:
        if a.cmd == "decode":
            names, unknown = decode(to_int(a.value))
            for n in names:
                print(n + ("   (owner 2FA needed on 2FA-enforced servers)" if n in NEEDS_2FA else ""))
            if unknown:
                print(f"unknown bits: {unknown} (newer than this tool, or a typo)")
            if "ADMINISTRATOR" in names:
                print("WARNING: ADMINISTRATOR grants everything and bypasses channel overwrites; ask for what you use")
        elif a.cmd == "encode":
            print(encode(a.names))
        elif a.cmd == "invite":
            perms = encode(a.names) if a.names else 0
            if a.integration_type == 1 and "bot" in a.scopes:
                print("note: user installs (integration_type 1) only use applications.commands; bot permissions apply "
                      "to guild installs", file=sys.stderr)
            print(invite_url(a.client_id, perms, a.scopes, a.integration_type))
            if perms & BIT["ADMINISTRATOR"]:
                print("WARNING: ADMINISTRATOR requested; most bots need far less", file=sys.stderr)
        elif a.cmd == "explain":
            with open(a.file, encoding="utf-8-sig") as fh:
                state = json.load(fh)
            if not isinstance(state, dict):
                raise ValueError("state file must be a JSON object")
            perms, notes = effective(state)
            for n in notes:
                print("note:", n)
            print("effective:", ", ".join(decode(perms)[0]) or "(none)")
            need = [norm(n) for n in a.need]
            if state.get("thread") is True:
                need = ["SEND_MESSAGES_IN_THREADS" if n == "SEND_MESSAGES" else n for n in need]
            missing = [n for n in need if not perms & BIT[n]]
            if missing:
                print("MISSING:", ", ".join(missing))
                return 1
            if a.need:
                print("all needed permissions present")
        else:
            ap.print_help()
            return 2
    except (OSError, ValueError, TypeError, UnicodeDecodeError, RecursionError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # noqa: BLE001 - bad input must exit 2, never look like MISSING (exit 1)
        print(f"error: could not process the input ({type(exc).__name__}: {exc})", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
