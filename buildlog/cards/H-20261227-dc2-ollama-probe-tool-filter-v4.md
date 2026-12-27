# Hypothesis card (one page max; write it BEFORE any code)

> **UNCOMMITTED DRAFT OUTSIDE THE REPO.** Brain Vision Keeper (card author only), 27 Dec 2026 NZDT, for gork `ask-mjgbb5`. Decepticon core track, "user-approved" as reported by gork (not written by the owner in this chat). Strictly read-only on the repo; no code written or run.

- Card id: H-20261227-dc2-ollama-probe-tool-filter-v4
- Supersedes: v3 `H-20261227-dc2-ollama-probe-tool-filter-v3.md` (`be8a6b80f640ac60730c4b16ce2c814dd9b961c56fffd7f593739803fd61c5db`, 169 lines), v2 (`b66ce927…`, 153 lines) and v1 (`07f18dcc…`, 109 lines). All left untouched.
- Status: **DRAFT v4, NOT REVIEWED, NO CODE.** Needs Red-team and Skeptic re-check and Overseer clearance.
- Base: `origin/master` `4fcd36122bd21ea0945cb3d940243adec37293dd`. Anchors from `git show 4fcd3612:<path>`.
- Inputs: Red-team delta re-check `redteam-draft-dc2v3-dc7v3-20261227.md` (`a4aab47e51c08c8d480f135b9b41cea226d6b50c3f99713e6ab29569afce647d`, 84 lines); earlier Red-team `2d92d0f9`; Skeptic audit `8a7c5bb4…`. Skeptic hygiene note on T17 and Overseer rulings (a)(b)(c) **as relayed by gork**. No Skeptic v2 re-check file and no written Overseer ruling on DC-2/DC-7 found in `/workspace/second-brain-specs/` or `/workspace/second-brain-notes/next-milestones-20261225/` since 13:12 NZDT.
- Source pattern: Decepticon brief `decepticon-core-architecture-brief-20261227.md` (`01fc499e…`), DC-2 line 93. Pattern only.

## 0. Changes from v3 and gaps first
1. **RT v3 finding 1 (MEDIUM): the 1.5 s total deadline was not delivered.** Red-team measured `read()` at 8.0 s on a 1 byte/s body, `read1()` at 2.0 s, and slow headers at 9.0 s with either. v4 runs each request in its own `daemon=True` thread and joins it for 1.5 s (§4.2). T34 covers slow headers; T12/T29/T34 pin elapsed < 2.5 s; M17 = "join with no timeout"; M06 dropped as unobservable.
2. **RT v3 LOW, IPv4 attributes:** `IPv4Address` has no `ipv4_mapped` or `scope_id` (local check: `AttributeError`). Step 4 uses `getattr(ip, name, None)` (§4.1).
3. **RT v3 LOW, env source:** `resolved_ollama_base_url()` returns `http://fd00::1:11434` for `BRAIN_OLLAMA_HOST=http://[fd00::1]:11434` (local check). Both `--base-url` and the env default go through `checked_base_url`. T23 adds `[fd00::1]`. v3's claim "T23 is also killed by M01" was wrong, because the resolver rejects 8.8.8.8 itself; removed.
4. **RT v3 LOW, non-object tags:** top-level `[]` or `models: [1]` could raise `AttributeError`. Non-object tags -> `reachable: false`; non-object entries skipped; `AttributeError`/`TypeError` added to the catch list (§4.2, T13, T15).
5. **RT v3 LOW, short body:** a short body read in chunks does not raise `IncompleteRead`. Decision: a reply whose body is complete JSON is judged on that JSON even if `Content-Length` was short; a truncated body is malformed JSON -> `null` (show) or `reachable: false` (tags). T31 states this.
6. **RT v3 LOW, PR-A1 untested security behaviour:** under the 3-PR default the mapped-IPv6, proxy and tags-cap tests are in PR-A2. PR-A1 must not merge without PR-A2 in the same serial run, or must be treated as incomplete until PR-A2 merges (§7). Row count corrected to 34.
7. **RT v3 LOW, `0.0.0.1`:** accepted by the guard as `private` (local check). Decision: reject the whole `0.0.0.0/8` range in `checked_base_url`; T21 adds `0.0.0.1`.
8. Rulings (a), (b), (c) unchanged: deferred registration with label "standalone test proof only — not yet wired into test_all.py / CI"; new files only (`doctor.py`, `ollama_endpoint.py`, `loop-allowlist.txt` untouched); three-state `tools`, count only `tools is True`. Skeptic T17 rule kept: fail, never skip, without IPv6 loopback.

## 1. Hypothesis (one sentence)
If a standalone stdlib probe `scripts/ollama_tool_probe.py` requests only a guard-approved, re-validated loopback or private-LAN base URL, bounds every request by a total deadline, size and model count, survives malformed replies, and prints only safe JSON, then the brain can report which local models advertise tool calling as `true`/`false`/`null`, with no cloud or proxy call, no block on generation, and no edit to any existing file.

## 2. Gates (fixed now)
- G1 Fail closed on URL: exit 2 and 0 network calls when the guard rejects the input, when the returned URL fails `urlsplit(...).port`, or when its host is in `0.0.0.0/8` or is `::`. Applies to `--base-url` and to the env default alike. Unbracketed IPv6 returned by the guard (mapped, scoped, ULA, expanded forms) is rejected.
- G2 Request only the URL returned by the guard.
- G3 Bounded: **run each request in its own `daemon=True` thread (not `ThreadPoolExecutor`) and `join(1.5)`; still alive -> timeout result (show: `null`; tags: `reachable: false`)**. Keep the 1.5 s socket timeout; read the body incrementally with `read1()`. This bounds slow headers as well as slow bodies. Daemon threads left behind by a timeout do not block process exit. both bodies read at most 2 MiB + 1 byte; **at most 64 models probed**, later models listed with `tools: null`; redirects refused; proxies disabled with `ProxyHandler({})`. Does not call `fetch_ollama_tags` (65,536-byte cap, `ollama_endpoint.py:126`).
- G4 Three states per ruling (c) (§4.3).
- G5 Informational: exit 0 whenever the probe ran, including malformed replies; no traceback.
- G6 Offline tests on loopback only; identical results in both SymPy modes.
- G7 Each PR counted diff <= 285 forecast; stop and re-cut if > 295; hard cap 300.

## 3. Anchors verified on `4fcd3612`
| File | Anchors | Use |
|---|---|---|
| `scripts/ollama_endpoint.py` (`fcadb3d1`) | `_split_host` `:27-51`; `host_reach_class` `:54-67`; `private_or_loopback_ollama_url` `:70-79` (brackets only `::1`, `:78`); `resolved_ollama_base_url` `:82-94` (`None` for rejected `BRAIN_OLLAMA_HOST`, `:88-91`); `_NoRedirect` `:119-121`; `ProxyHandler({})` `:123`; 65,536-byte read `:126`; except list `:127` | imported, not edited |
| `scripts/doctor.py` (`5666dd9c`) | `capabilities` from tags `:113` | not edited |
| `buildlog/loop-allowlist.txt` (`77d86f9d`) | pins `ollama_endpoint.py` `:35` | not edited |
| registries | `test_all.py` `SUITES` `:65`; `system_safety_tests.py` `expected_suites` `:2554-2606` | not edited (ruling a) |

## 4. Contract
### 4.1 URL check `checked_base_url(raw)` (RT #1)
1. `allowed = private_or_loopback_ollama_url(raw)`; `None` -> reject.
2. `try: p = urlsplit(allowed); p.port` `except ValueError:` reject. Unbracketed IPv6 from the guard, including ULA, is rejected here.
3. Host contains `%` -> reject.
4. If host is an IP literal: reject when it is in `ipaddress.ip_network("0.0.0.0/8")` (covers `0.0.0.0` and `0.0.0.1`) or is `::`; reject `getattr(ip, "ipv4_mapped", None) is not None`; reject a set `getattr(ip, "scope_id", None)`.
5. Return `(allowed, host_reach_class(host))`. `localhost` accepted as returned (noted limit).
- Base: `--base-url` if given, else `resolved_ollama_base_url()[0]`; **both sources go through `checked_base_url`**. `None` -> exit 2, 0 requests.

### 4.2 Requests and model list (RT #2, #3)
- `GET {allowed}/api/tags`; `POST {allowed}/api/show` body `{"name": <name>}`.
- Catch `OSError`, `urllib.error.URLError`, `http.client.HTTPException` (includes `BadStatusLine`, `IncompleteRead`), `json.JSONDecodeError`, `UnicodeError`, `ValueError`, `RecursionError`, `AttributeError`, `TypeError`. For `/api/show` any of these -> `null`; for `/api/tags` -> `reachable: false`, exit 0.
- Thread still alive after `join(1.5)` -> treated as timeout. At most `--max-workers` (1..4) request threads run at once; each has its own 1.5 s join.
- Tags: top-level JSON that is not an object -> `reachable: false`; entries in `models` that are not objects are skipped.
- Short body: complete JSON is judged on its content even if `Content-Length` was short; truncated JSON -> malformed.
- Names: non-empty strings only; duplicates removed; input order kept; names over 200 chars or containing any non-printable character (`not ch.isprintable()`) dropped before any request.
- Probe the first 64 kept names; names after that are listed with `tools: null` and not requested.
- Workers `--max-workers` clamped 1..4; non-integer -> exit 2; results in input order.

### 4.3 Three-state `tools` (ruling c)
| Value | Condition |
|---|---|
| `true` | 2xx, JSON object, `capabilities` list of strings containing `"tools"` |
| `false` | same, list without `"tools"` (including `[]`) |
| `null` | missing, malformed, non-object, non-list, non-string entry, over 2 MiB, timeout or deadline, connection error, `HTTPException`, `RecursionError`, HTTP >= 400, refused redirect, beyond the 64-model cap |
- `tool_capable_count = sum(1 for m in models if m["tools"] is True)`.

### 4.4 Output (RT #4)
- Both default and `--json` output are one `json.dumps(result, ensure_ascii=True)` document. Keys: `reachable`, `base_url_class`, `models`, `tool_capable_count`. No digests or paths.

## 5. Tests (NOT RUN). Runner prints "standalone test proof only — not yet wired into test_all.py / CI" first. Each test has a 5 s limit.
Rejection rows T04-T06, T19-T21, T23, T28 patch `socket.getaddrinfo` and `socket.socket.connect` to record and raise for any non-loopback target; "0 requests" means 0 recorded calls (RT #5).
| Id | Case | Expect | PR |
|---|---|---|---|
| T01 | tags `zeta`, `alpha`, `mid`; show `["completion","tools"]`, `["completion"]`, no `capabilities` | true, false, null in that order | A1 |
| T02 | nothing listening | `reachable: false`, exit 0 | A1 |
| T03 | `models: []` | `reachable: true`, `models: []` | A1 |
| T04 | `http://8.8.8.8:11434` | exit 2, 0 recorded calls | A1 |
| T05 | `http://ollama.example:11434` | exit 2, 0 recorded calls | A1 |
| T06 | https, userinfo, query, path | exit 2, 0 recorded calls | A1 |
| T07 | `/api/show` 302 | not followed; null | A1 |
| T08 | `/api/show` 404, 500 | null | A1 |
| T09 | `/api/show` invalid JSON, `[]`, `"x"` | null | A1 |
| T10 | `capabilities` string; `[1]`; `[]` | null; null; false | A1 |
| T11 | `/api/show` body 2 MiB + 1 | null | A1 |
| T12 | `/api/show` sleeps 3 s | null; elapsed < 2.5 s | A1 |
| T13 | duplicate, missing, non-string names; non-object entries (`models: [1]`) | deduped; bad and non-object skipped; exit 0 | A2 |
| T14 | `--max-workers 0`, `99`, `abc` | 1; 4; exit 2 | A2 |
| T15 | tags malformed JSON; `models` not a list; top-level `[]` | `reachable: false`, exit 0 | A2 |
| T16 | tags entries carry `digest`, paths | output has neither | A2 |
| T18 | trailing `/`, leading spaces, trailing CRLF | accepted, normalised | A2 |
| T19 | `[::ffff:127.0.0.1]`, `[::ffff:192.168.1.5]` | exit 2, 0 recorded calls | A2 |
| T20 | `[::1%25eth0]` | exit 2, 0 recorded calls | A2 |
| T21 | `0.0.0.0`, `0.0.0.1`, `[::]` | exit 2, 0 recorded calls | A2 |
| T22 | subprocess run; `HTTP_PROXY`, `http_proxy`, `ALL_PROXY`, `all_proxy`, `HTTPS_PROXY`, `https_proxy` point at fake proxy; `NO_PROXY`/`no_proxy` removed | proxy saw 0; target saw requests | A2 |
| T24 | tags body 2 MiB + 1 | `reachable: false`, exit 0 | A2 |
| T25 | `capabilities: ["tools", 1]` | null | A2 |
| T27 | count with true, false, null | 1 | A2 |
| T28 | `[fd00::1]`, `[0:0:0:0:0:0:0:1]` | exit 2, 0 recorded calls | A2 |
| T29 | `/api/show` body dripped 1 byte/s | null; elapsed < 2.5 s | A2 |
| T30 | tags lists 70 names | first 64 probed; last 6 `tools: null`; server saw 64 `/api/show` | A2 |
| T31 | `BadStatusLine` on show and on tags; truncated JSON body; complete JSON with short `Content-Length` | `BadStatusLine` and truncated: show null, tags `reachable: false`; complete JSON judged on content; exit 0 | A2 |
| T32 | `/api/show` body `'['*200000`; same for tags | show null; tags `reachable: false`; exit 0 | A2 |
| T33 | names with `\n`, ESC, 201 chars; name `māori` with `PYTHONIOENCODING=cp1252` | unsafe names dropped; output ASCII JSON; exit 0 | A2 |
| T34 | `/api/show` headers dripped 1 byte/s for 3.5 s, then a valid tools reply | null; elapsed < 2.5 s | A2 |
| T17 | `[::1]`; if IPv6 loopback bind fails, **fail** with "IPv6 loopback unavailable", never skip | accepted; fake server reached | B |
| T23 | no `--base-url`; `BRAIN_OLLAMA_HOST=http://8.8.8.8:11434`; `BRAIN_OLLAMA_HOST=http://[fd00::1]:11434`; `BRAIN_OLLAMA_HOST=http://[::ffff:127.0.0.1]:11434` | exit 2, 0 recorded calls (the `[fd00::1]` and mapped cases prove the env source goes through `checked_base_url`) | B |
| T26 | `localhost` | accepted (documented limit) | B |

PR-A1 `--expect-tests 12`; PR-A2 `--expect-tests 19`; PR-B `--expect-tests 3`. Total 34.

## 6. Mutants (static trace only, NOT RUN)
| Id | Mutant | Killed by | PR |
|---|---|---|---|
| M01 | skip guard | T04, T05 | A1 |
| M02 | missing `capabilities` -> true | T01 | A1 |
| M03 | HTTP >= 400 -> false | T08 | A1 |
| M04 | allow redirects | T07 | A1 |
| M05 | remove `/api/show` cap | T11 | A1 |
| M07 | sort results by name | T01 | A1 |
| M08 | exit 1 when down | T02 | A1 |
| M09 | request raw input | T18 | A2 |
| M10 | keep duplicate names | T13 | A2 |
| M11 | drop the `p.port` access (RT #1) | T19, T20, T28 | A2 |
| M12 | allow `0.0.0.0/8` and `::` | T21 | A2 |
| M13 | drop `ProxyHandler({})` | T22 | A2 |
| M14 | count `tools is not False` | T27 | A2 |
| M15 | remove `/api/tags` cap | T24 | A2 |
| M16 | ignore non-string `capabilities` entry | T25 | A2 |
| M17 | join with no timeout | T34 (also T29) | A2 |
| M18 | remove 64-model cap | T30 | A2 |
| M19 | drop `HTTPException` from except list | T31 | A2 |
| M20 | drop `RecursionError` from except list | T32 | A2 |
| M21 | `ensure_ascii=False` or print names raw | T33 | A2 |
| M22 | keep non-printable names | T33 | A2 |

PR-A1 `--expect-mutants 7` (M01-M05, M07, M08; M06 dropped as unobservable once the join bounds the request); PR-A2 `--expect-mutants 14` (M09-M22); PR-B `--expect-mutants 0` (T17, T23, T26 are acceptance rows; T23's `[fd00::1]` case is killed by skipping `checked_base_url` on the env source). Total 21.

## 7. Counted-line forecast (FORECAST, not measured)
Counted = added + removed, excluding `buildlog/cards/*`. v2 module sketch was 132 lines; deadline loop, exception list, name filter, model cap and JSON-only output add about 20-30 lines.

| PR | File | Counted |
|---|---|---|
| (unsplit, rejected) | module + all 33 v3 rows in one PR-A | **305-370: OVER the cap** |
| PR-A1 | module (with daemon-thread deadline) + T01-T12 (12 rows, socket stub for T04-T06) | 160-185 + 70-95 = **230-280** |
| PR-A2 | `scripts/ollama_tool_probe_security_tests.py` (T13-T16, T18, T19-T22, T24, T25, T27-T34 = 19 rows, proxy fixture, slow-header server) | **120-170** |
| PR-B | `scripts/ollama_tool_probe_edge_tests.py` (T17, T23, T26) | **28-45** |
| all | `doctor.py`, `ollama_endpoint.py`, `loop-allowlist.txt`, registries | 0 |

**Honest budget result:** with the Red-team rows, one PR-A no longer fits. Default is **3 PRs**: PR-A1, PR-A2, PR-B, merged in that order, all new files. If any PR measures > 285, move rows to a further new test file; stop and re-cut if any PR > 295. The security rows land in PR-A2 directly after the module, before PR-B. **PR-A1 merges mapped-IPv6, proxy and tags-cap behaviour untested, so PR-A1 must not merge unless PR-A2 follows in the same serial run; until PR-A2 merges, PR-A1 is incomplete.**

## 8. Compliance
- FULLY LOCAL; proxies disabled and tested; rejection tests cannot reach public hosts.
- R3: no vault reads; recorded runs set `BRAIN_VAULT_DIR=/nonexistent-vault`.
- R1: informational only. DE-07 / L-0020: no model judges.
- DE-23 label: "standalone test proof only — not yet wired into test_all.py / CI".
- Ruling (b): new files only. Apache-2.0: re-implemented pattern.

## 9. How it could fool us
- A deadline built only on socket timeouts or chunk reads would pass T12 but fail T29 or T34.
- Models beyond 64 show `null`, which is unknown, not "no tools".
- hermes3:3b tool support unmeasured. Fake servers do not prove real Ollama behaviour.

## 10. Kill condition
Stop and log FAILED if any guard, proxy, deadline or state test fails, any mutant survives, a public host or proxy is contacted, or any PR passes 295 counted lines.

## do_not_retry_unless
Red-team and Skeptic have re-checked v4 and the Overseer has confirmed rulings (a)-(c) and the 3-PR split in writing.
