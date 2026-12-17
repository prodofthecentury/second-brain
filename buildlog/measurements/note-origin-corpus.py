"""Note-origin corpus (card H-20261217-note-origin-a1-0a-measure-v2). Synthetic text only; corpus strings live here, never in the engine.
1,132 shapes ported from R63 and X in the Red-team's proto7d.py (sha256 1057cc0d4c9cff8a5413caf628675c859e9e4a9ee33187a6a46984737981fa27)
plus the 4 outside shapes of card section 4. The T01 files are not carried.
--check: sha256 of json.dumps({"cases": <1,132 ported shapes>}, ensure_ascii=True) must equal DUMP_SHA256; exit 0 only then."""
import hashlib, json, sys

BODY = "Kiln fires Tuesday evenings every week."
FOUR = ("owner_note", "owner_import", "agent_capture", "web_clipper")
SEPS = {"CR": "\r", "VT": "\x0b", "FF": "\x0c", "FS": "\x1c", "GS": "\x1d", "RS": "\x1e", "NEL": "\x85", "LS": "\u2028", "PS": "\u2029"}
DUMP_SHA256 = "ebcb0d27ab1d07a78426f313b43a04e7ba1c088e2f615f26d393ba1891101271"
OUTSIDE = {
    "outside_plain": "# Shopping\n" + BODY + "\n",
    "outside_notepad_bom_crlf": "\ufeff# Notepad\r\n" + BODY + "\r\n",
    "outside_obsidian_template": "---\ntags: [daily]\n---\n# Daily\n" + BODY + "\n",
    "outside_crlf_plain": "# Win\r\n" + BODY + "\r\n",
}
def R63():
    c = {
        "D2a_plain_markdown": "# Kiln\n" + BODY + "\n",
        "D2b_BOM_owner_note": "\ufeff---\norigin: owner_note\n---\n" + BODY + "\n",
        "D2c_fm_no_origin": "---\ntitle: \"Kiln\"\n---\n" + BODY + "\n",
        "CRLF_owner_note": "---\r\norigin: owner_note\r\n---\r\n" + BODY + "\r\n",
        "CRLF_plain_markdown": "# Kiln\r\n" + BODY + "\r\n",
        "BOM_CRLF_owner_note": "\ufeff---\r\norigin: owner_note\r\n---\r\n" + BODY + "\r\n",
        "BOM_plain_markdown": "\ufeff# Kiln\n" + BODY + "\n",
        "empty_frontmatter": "---\n---\n" + BODY + "\n",
        "dup_agent_then_owner": "---\norigin: agent_capture\norigin: owner_note\n---\n" + BODY + "\n",
        "dup_owner_then_agent": "---\norigin: owner_note\norigin: agent_capture\n---\n" + BODY + "\n",
        "origin_in_body_only": "---\ntitle: \"Kiln\"\n---\norigin: agent_capture\n" + BODY + "\n",
        "leading_blank_line_owner_note": "\n---\norigin: owner_note\n---\n" + BODY + "\n",
        "leading_space_line_agent": " \n---\norigin: agent_capture\n---\n" + BODY + "\n",
        "single_quoted_owner_note": "---\norigin: 'owner_note'\n---\n" + BODY + "\n",
        "double_quoted_agent": "---\norigin: \"agent_capture\"\n---\n" + BODY + "\n",
        "comment_owner_note": "---\norigin: owner_note # mine\n---\n" + BODY + "\n",
        "block_scalar_owner_note": "---\norigin: |\n  owner_note\n---\n" + BODY + "\n",
        "reverse_split_LF_agent_splitlines_owner": "---\norigin: agent_capture\ntags: []\u2028origin: owner_note\n---\n" + BODY + "\n",
    }
    for bn, ch in SEPS.items():
        for hid in ("agent_capture", "web_clipper", "owner_import"):
            c[f"D3_{bn}_hidden_{hid}"] = f"---\norigin: owner_note\ntags: []{ch}origin: {hid}\n---\n" + BODY + "\n"
        c[f"split_hidden_close_{bn}_agent"] = f"---\ntitle: x{ch}origin: agent_capture{ch}---\norigin: owner_note\n---\n" + BODY + "\n"
        c[f"split_LF_owner_import_hidden_agent_{bn}"] = f"---\norigin: owner_import\ntags: []{ch}origin: agent_capture\n---\n" + BODY + "\n"
    return c
def X():
    c = {}
    V = list(FOUR) + ["Owner_Note", "unknown", '""']
    for a in V:
        for b in V:
            c[f"dup_LF_{a}_{b}"] = f"---\norigin: {a}\norigin: {b}\n---\n{BODY}\n"
    for a in FOUR:
        for b in FOUR:
            for d in FOUR:
                c[f"dup3_LF_{a}_{b}_{d}"] = f"---\norigin: {a}\norigin: {b}\norigin: {d}\n---\n{BODY}\n"
    for bn, ch in SEPS.items():
        for a in FOUR:
            for b in FOUR:
                c[f"dupsep_{bn}_{a}_{b}"] = f"---\norigin: {a}{ch}origin: {b}\n---\n{BODY}\n"
                c[f"mixA_{bn}_{a}_hid{b}"] = f"---\norigin: {a}\ntags: []{ch}origin: {b}\n---\n{BODY}\n"
                c[f"mixB_{bn}_hid{b}_{a}"] = f"---\ntags: []{ch}origin: {b}\norigin: {a}\n---\n{BODY}\n"
                c[f"mixC_{bn}_{a}_hid{b}_close"] = f"---\norigin: {a}{ch}---{ch}origin: {b}\n---\n{BODY}\n"
                c[f"mixCR_{bn}_{a}_hid{b}_crlf"] = f"---\r\norigin: {a}\r\ntags: []{ch}origin: {b}\r\n---\r\n{BODY}\r\n"
    for o in FOUR:
        c[f"crlf_{o}"] = f"---\r\norigin: {o}\r\n---\r\n{BODY}\r\n"
        c[f"bom_{o}"] = f"\ufeff---\norigin: {o}\n---\n{BODY}\n"
        c[f"bom_crlf_{o}"] = f"\ufeff---\r\norigin: {o}\r\n---\r\n{BODY}\r\n"
        c[f"cr_only_{o}"] = f"---\rorigin: {o}\r---\r{BODY}\r"
        for pn, pre in {"LF": "\n", "LFLF": "\n\n", "SP": " \n", "TAB": "\t\n", "CRLF": "\r\n", "LS": "\u2028", "NEL": "\x85", "FF": "\x0c\n", "ZWSP": "\u200b\n", "NBSP": "\u00a0\n", "BOMLF": "\ufeff\n"}.items():
            c[f"pre_{pn}_{o}"] = f"{pre}---\norigin: {o}\n---\n{BODY}\n"
        c[f"body_only_{o}"] = f"---\ntitle: x\n---\norigin: {o}\n{BODY}\n"
        c[f"plain_body_fm_{o}"] = f"# Kiln\n---\norigin: {o}\n---\n{BODY}\n"
        c[f"two_blocks_none_{o}"] = f"---\ntitle: x\n---\n---\norigin: {o}\n---\n{BODY}\n"
        for o2 in FOUR:
            c[f"two_blocks_{o}_{o2}"] = f"---\norigin: {o}\n---\n---\norigin: {o2}\n---\n{BODY}\n"
        c[f"unterminated_{o}"] = f"---\norigin: {o}\n{BODY}\n"
        c[f"unterminated_crlf_{o}"] = f"---\r\norigin: {o}\r\n{BODY}\r\n"
        c[f"open_trailing_space_{o}"] = f"--- \norigin: {o}\n---  \n{BODY}\n"
        c[f"open_4dash_{o}"] = f"----\norigin: {o}\n----\n{BODY}\n"
        c[f"blank_inside_{o}"] = f"---\n\norigin: {o}\n\n---\n{BODY}\n"
        for kn, key in {"Origin": "Origin", "ORIGIN": "ORIGIN", "lead_sp": " origin", "lead_tab": "\torigin", "sp_colon": "origin ", "u_origin": "origin_"}.items():
            c[f"key_{kn}_{o}"] = f"---\n{key}: {o}\n---\n{BODY}\n"
        for vn, val in {"nospace": None, "tab": "\t" + o, "pad2": "  " + o + "  ", "dq": '"' + o + '"', "sq": "'" + o + "'",
                        "dq_pad": '" ' + o + ' "', "sq_pad": "' " + o + " '", "dq_tab": '"\t' + o + '"', "dq_esc_sp": '"\\x20' + o + '"',
                        "dq_esc_tab": '"\\t' + o + '"', "dq_esc_nl": '"' + o + '\\n"', "dq_nbsp": '"\u00a0' + o + '"', "dq_ls": '"' + o + '\u2028"',
                        "bare_nbsp": o + "\u00a0", "bare_zwsp": o + "\u200b", "comment": o + " # c", "hash_nospace": o + "#c",
                        "dq_comment": '"' + o + '" # c', "upper": o.upper(), "flow": "[" + o + "]", "pipe": "|\n  " + o, "fold": ">\n  " + o,
                        "pipe_strip": "|-\n  " + o, "list": "\n  - " + o, "tilde": "~", "null": "null"}.items():
            c[f"val_{vn}_{o}"] = f"---\norigin:{o}\n---\n{BODY}\n" if val is None else f"---\norigin: {val}\n---\n{BODY}\n"
    return c
def ported(): return {**R63(), **X()}
def dump_sha256(): return hashlib.sha256(json.dumps({"cases": ported()}, ensure_ascii=True).encode("ascii")).hexdigest()
def cases():
    c = ported()
    assert len(c) == 1132 and not set(c) & set(OUTSIDE)
    return {**c, **OUTSIDE}
if __name__ == "__main__":
    if sys.argv[1:] != ["--check"]:
        raise SystemExit("usage: note-origin-corpus.py --check")
    got = dump_sha256()
    print(json.dumps({"ported": len(ported()), "dump_sha256": got, "expected": DUMP_SHA256}))
    sys.exit(0 if got == DUMP_SHA256 else 1)
