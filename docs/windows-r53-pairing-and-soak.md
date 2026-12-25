# R53 measurement — T/K pairing, the two Weasel failure modes, and the soak

Three measurements that the R53 key decision needs and that no earlier round produced:

1. the content-free T/K pairing counters that ship in the TIP;
2. Weasel's two failure modes — a shared "latest response" and a blocking call with no deadline —
   checked against Fusion's own source and, for the first one, against the real engine;
3. a long-run soak of the product Host.

The key matrix itself is separate: `docs/windows-key-matrix.md` and `.csv`. The survey that frames
the decision is `docs/windows-key-decision-survey.md`.

Everything here is measurement. **Nothing in this round changes what T or K answers.**

---

## 1. The T/K pairing counters

`src/tsf/key_pairing.{hpp,cpp}` is a pure state machine — no TSF, no Windows types — and
`tests/key_pairing.cpp` unit-tests it. `src/tsf/service.cpp` feeds it from the four key callbacks
and writes one summary line. It is behind the existing `FUSION_TSF_DIAGNOSTICS` opt-in.
On the repaired #60 head, every T is counted with the answer it actually gave on the re-entrant and
other early-return paths, and an earlier unmatched TRUE survives a later FALSE for the same key;
counters from the earlier `3960bc7` head undercount both shapes and must not be read for them.

### What is on each line

| event | fields |
|---|---|
| `TEST_KEY` | `mod=<position>` for a modifier, then `down`, `eligible=0\|1`, `seq=N`, `sent=0`, `result=none`; for every other key `seq=N`, `eligible=0\|1`, `sent=0`, `result=none` |
| `KEY_ARRIVAL` | `mod=<position>` or nothing, `ctx=<pointer>`, `cid=N`, `seq=N` |
| `TEST_KEY_UP` | `mod=<position>` or nothing, `up`, `eligible=0\|1`, `seq=N`, `sent=0`, `result=none` |
| `BACKEND` (key-up dispatch) | `mod=<position>` or nothing, `up`, `sent=0\|1`, `result=`, `route=`, `ops=`, `seq=N` |
| `KEY_PAIRING` | `t=N t_true=N k=N t_true_without_k=N t_repeated=N k_without_t=N async_effects=N` |

`seq` is one per-thread counter; T and K for the same physical key share it, and a new key starts
the next one. A key is identified for counting purposes by its scan code and the message time of
the event (`GetMessageTime()`), never by its virtual key.

### What each counter means

| field | meaning |
|---|---|
| `t` | T calls on this thread |
| `t_true` | … that answered TRUE |
| `k` | K calls |
| `t_true_without_k` | T answered TRUE and no K followed before the next key — the claim the host did not follow through, which is the one shape the Weasel model cannot tolerate |
| `t_repeated` | a second T for the same physical key (same scan code and message time) |
| `k_without_t` | K arrived with no T for that key |
| `async_effects` | document writes that ran in an asynchronously granted edit session; as of `6a571bb`, each applied write is counted, not each pump session, and earlier builds (`+f6e4d59` and before) undercount bursts and must not be read for that field |

The line is written when `k` reaches each multiple of 200 and once more from `Deactivate()`, which
also closes an open pair first (`flush()`), so the last key of a session is not lost. Counters are
cumulative: consecutive lines differ by one window.

Two measurement limits belong with those counters. An application (the TSF host) that calls T outside the message dispatch can make `GetMessageTime()` name a different message, so one physical repeat can be counted as two keys or missed as none. In this project `Host` means FusionHost. A process killed before its 200th K or before `Deactivate()` loses its last partial window; only complete 200-K windows and the `Deactivate()` flush are counted.

### The privacy property, and the one place the old shape changed

The log must never name a key that could carry content. Until this round the non-modifier lines
carried `vk=0x…`, which `diag::event` reduces to `privacy=redacted` — so those lines carried
*nothing at all*, not even the eligibility answer. The line now carries `seq` and `eligible` and
**no key identity**: dropping `vk=` is what lets the line be written verbatim, and the pairing is
done by `seq`. Modifier lines keep the position name (`lshift`, `rctrl`, …), which is not content.

`tests/diag_policy.cpp` is extended to assert all of it: the ordinary-key line and the
`KEY_PAIRING` line are written verbatim, a line carrying `vk=` is still reduced to
`privacy=redacted`, and no line in the file contains `vk=` or `text=`.

---

## 2. Weasel's failure mode 1 — a shared "latest response" (the Word word-loss)

### The shape Fusion must not have

Weasel's `WeaselTSF::DoEditSession` asks the client for the response *when the session runs*
(`m_client.GetResponseData(parser)`), so a session granted asynchronously can apply a later key's
answer to an earlier key's commit. Fusion has no such read: **a commit is bound to the record of
the key that produced it, at dispatch time, and the text travels with that record.**

### The trace

| step | where | what it establishes |
|---|---|---|
| the batch is validated and each operation is admitted into its own Core record | `src/tsf/semantic.cpp:658-670` | one record per operation, owned at dispatch time; the operation is copied into `decision.frontend` with the key it was admitted under |
| the effect's state dependency is captured at that moment | `src/tsf/semantic.cpp:674` | `propose_effect(key, state_dependency_)` binds the commit to the STATE watermark that preceded it, not to "whatever is current later" |
| the text of a STATE is the batch's own projection | `src/tsf/semantic.cpp:677` | `buffer_ = operation.text` — the shell's projection, never re-read from the engine |
| the decision's frontend list is immutable afterwards | `SemanticDecision::frontend` (`src/tsf/semantic.hpp:56`) | the callback list is carried in the decision value, not in a shared buffer |
| the TSF side copies each callback and its text into the ordered queue | `src/tsf/service.cpp:2333-2335` | `enqueue_effect(work.key, work.operation.text)` / `enqueue_state(...)`: the queue entry carries the key *and* the text |
| the queue is drained front to back, stopping at the first refusal | `src/tsf/service.cpp:2290-2316` | `apply_frontend` reads `entry.semantic.pending().front()` each time and settles it through `open_effect`/`settle_front_state` |
| an effect cannot even be opened out of order | `src/core.cpp:29` (`prior_pending`), `:96` (`begin_effect`) | a ticket is refused while any earlier record in the same binding is pending or uncertain |
| the async session uses the same door | `src/tsf/service.cpp:513` (`AsyncPumpSession::DoEditSession` → `apply_frontend`) | an asynchronously granted session applies the queue, not a response |

There is no per-thread "last batch" anywhere on this path: the only thing that outlives a
dispatch is the ordered queue, and every entry in it is immutable.

### The test

`tests/stage3c.cpp`, the section *"Word burst: deferred commits are bound to their key and written
in order"*:

- three words are typed and committed through the real engine (`nihao`, `zhongwen`, `shijie`);
- **every** frontend callback is deferred into the queue exactly as `settle_frontend_work` defers
  it, and nothing is settled;
- four further keys are then typed, so the engine's latest batch is a *different* one — the batch a
  "latest response" implementation would read back;
- the queue is checked first: every queued commit still carries the text its own key produced;
- then the deferred session runs, draining in order, and the document must equal the three commits
  concatenated.

Result: `deferred queue: 30 entries, 3 commits`, and `deferred document == expected`. Nothing was
overwritten, duplicated or reordered.

**What this test does not do, and why.** The instruction asked for a fixture text store that grants
only asynchronous edit sessions. This repository has no TSF text-store fixture at all — the TSF
service is not unit-tested against a fake `ITfContext` anywhere — and building one is a
multi-thousand-line harness, not a test-fixture change. The test therefore exercises the queue at
the layer where the invariant lives (`SemanticController` + `Core` + the real engine), with the
settlement deferred exactly as the async session defers it. The remaining gap is the TSF glue
between `RequestEditSession` and `apply_frontend`, which is 30 lines and reads only
`pending().front()`.

---

## 3. Weasel's failure mode 2 — a blocking call with no deadline

Every call the TIP makes to the Host **on the application's thread**, with its deadline and what
happens when it expires. There is no call without a deadline and no unbounded loop on this path.

| call | site | deadline | on expiry |
|---|---|---|---|
| `IpcBackend::ensure_link` | `src/ipc/ipc_backend.cpp:79` | `200 ms` (`kLinkTimeout`, `src/tsf/semantic.cpp:18`) for the transport connect **and** the same again for the Hello round trip | returns false; `begin_real_key` answers `FailOpen`, the key stays the application's |
| `IpcBackend::send` | `src/ipc/ipc_backend.cpp:181` | write is overlapped and bounded; the response wait is `kRequestTimeout = 2000 ms` (`src/ipc/pipe_client.hpp:17`) | `NotWritten` → `Forward` (caller-owned); `Uncertain` → `Reject`; no response → `Reject` and `drop_link()`, which the controller turns into the cancelled-recovery terminal |
| `IpcBackend::bind` / `reset` / `unbind` | `src/ipc/ipc_backend.cpp:115-119` | same `kRequestTimeout` | the call reports failure; `ensure_semantic_ready` leaves readiness false and the next key retries the bounded connect |
| `link_status` / `healthy` / `session_id` | `src/ipc/ipc_backend.hpp:77-79` | none needed — local atomics, no I/O | — |
| settings calls | not on the key path (separate connection, `src/host/host_server.cpp:389`) | `5000 ms` on the settings connection | the settings window reports an error; the key path is untouched |
| `FcitxBackend::invoke` (in-process, tests and the Host's own backend) | `src/fcitx/backend.cpp:2234` | `request_wait = 2000 ms` (`src/fcitx/backend.cpp:80`) | sets `healthy_ = false`, which is a permanent fence for that backend session |

Two observations worth recording rather than fixing:

- **The bound is real but large.** A key that finds the pipe present but unserved can spend
  `200 + 200 + 2000 ≈ 2.4 s` on the application's thread before failing open. Weasel's problem is
  that there is *no* bound; Fusion's is that the bound is generous. That is a tuning question for
  the redesign, not a correctness one.
- **No retry loop exists on the TIP side.** `ensure_link` is one attempt per call; the only loop in
  the transport is `PipeClient::connect`'s wait for `ERROR_PIPE_BUSY`, which is bounded by the same
  timeout argument. Weasel's `_Connect` has `while (…) ::WaitNamedPipe(name, 500);` with no exit.

Both Weasel claims were checked at `rime/weasel 78ca35b`: `WeaselIPC/PipeChannel.cpp:43-44` is the
unbounded `WaitNamedPipe` loop quoted above, and `WeaselTSF/EditSession.cpp:14` is the response read
at session time described in §2. These are source citations for the comparison, not code copied into
Fusion.

---

## 4. The soak

### 4.1 The isolation that failed, and how it was contained

**This harness wrote into the owner's real Fcitx data on its first two runs, despite the hard
constraint. This section records it rather than hiding it, because the mechanism is a property of
the runtime that every later harness needs to know.**

What was done. The first version of `tests/soak.cpp` set `FCITX_CONFIG_HOME` and `FCITX_DATA_HOME`
to a throwaway directory under the task workspace and left `FUSION_FCITX_SKIP_USER_PATH` unset, so
that the engine would really persist — the point being to measure the autosave path.

What actually happened. This runtime does not honour either variable on Windows. Both variables
exist as strings in `Fcitx5Utils.dll`, but the Windows build resolves its per-user directories
itself, and a run with both set still wrote into `%APPDATA%\Fcitx5`. Two one-minute smoke runs
(2026-11-02, 10:56–11:01) therefore wrote to the owner's profile.

How it was detected. The harness scans the profile directory it *believes* it is using and reports
the file count per window; that count stayed **0** while `%APPDATA%\Fcitx5` showed a file written
during the same minute. Reading `pinyin/mixed_english_user.tsv` then showed **18 entries with
timestamps 10:57:17–10:58:12 whose words are the harness's own random letters** (`aa`, `hig`,
`hin`, `ih`, `inn`, `inns`, `ino`, `io`, `wig`, `wii`, `wie`, `ova`, `na`, `ok`, `joe`, `gio`, `ie`,
`seo`) — none of them anything the owner had typed. The owner's own twelve entries
(`codex`, `firefox`, `etf`, `dns`, `cd`, `im`, `tm`, `vix`, `wez`, `windows`, `wok`, `word`) are
untouched and were not modified.

What was also rewritten in that window, and what cannot be told. `pinyin/user.dict`,
`pinyin/user.history`, `config/fcitx5/conf/pinyin.conf`, `config/fcitx5/conf/punctuation.conf` and
`config/fcitx5/profile` were rewritten at 10:56:52 in the same window. `user.dict` and
`user.history` are binary, and no copy of them from before the run exists, so **whether their
content changed cannot be determined from the files**; the sizes at the next save (13:26:51) are
identical to the ones observed at 10:56:52, which is consistent with a re-save of unchanged
content but is not proof of it. The only content change that can be shown is the 18 entries above.

How it was contained. `FUSION_FCITX_SKIP_USER_PATH=1` is now set unconditionally by the harness —
the backend then sets `SKIP_FCITX_USER_PATH` inside the Host process itself, so the engine has no
user path at all. Before the three-hour run, a one-minute control run was compared against the real
profile file by file on last-write time: **unchanged**. Every later window of the three-hour run was
checked the same way, and `%APPDATA%\Fcitx5` shows no write between 11:00:16 and the production
Host's own save at 13:26:51.

The cost. With no user path the engine persists nothing, so **the autosave / user-data-write series
this round was meant to record cannot be measured here**. The four CSV columns
(`profile_files`, `profile_bytes`, `profile_written`, `max_us_near_write`) were removed in this
round because the Host never used the throwaway directory they scanned and they could only ever be
zero. The three-hour CSV was recorded before that removal and still carries those columns as zeros;
this document does not claim a number for autosave-blocking latency.

**The rule this leaves for every later harness.** A harness that starts the Host must either set
`FUSION_FCITX_SKIP_USER_PATH=1`, or use an isolation it has *proven* by comparing
`%APPDATA%\Fcitx5` before and after a control run. Setting `FCITX_CONFIG_HOME` /
`FCITX_DATA_HOME` is not isolation on this platform. `tests/soak.cpp` now proves the isolation from
the Host's own output: after the Host pipe is listening and before any client connects, it reads
`host.log` in the output directory and requires the
`FUSION_FCITX_SKIP_USER_PATH is set - Fcitx user data is DISABLED` announcement. If the line is
absent, it kills the Host, prints `FAIL` with the reason and exits non-zero. The announcement and
the predicate now live together in the shared header `include/fusion/fcitx_user_data_isolation.hpp`,
and the predicate has its own `soak_isolation` ctest: one passing case built from that same constant
and one failing literal. `tests/diag_policy.cpp` is back to TSF log privacy only; no live negative
Host run was performed. It is a check of the Host's own announcement, not a scan of a throwaway
profile directory — the Host never had one.

A read-only backup of the owner's profile was taken before any further work
(`~/worktmp/fusion-windows/r53-key-matrix/fcitx5-backup-20261102`, 7 files, 20 267 bytes), and the
owner decided the cleanup on 2026-11-02.

What was removed, and the proof. The 18 lines whose **first-seen** timestamp falls in
10:57:17–10:58:12 were deleted from `pinyin/mixed_english_user.tsv` — those words and no others,
matched on the word **and** the timestamp so that nothing the owner typed could be caught by
accident. Nothing else in that file changed: it went from 31 lines (header + 30 entries) to 13
(header + 12), `diff -u` against the backup shows exactly 18 deletions and no addition or
modification, and every surviving line is byte-identical to the backup. The file's SHA-256 was
`1A00857E5596E3BDFBF953041234CDFD16C34558700F50B7CF735512338D058C` before and
`6672927FD0D2552E3AB08D9897A3F48E46A87814C74ABCF3FB32007006F3CD14` after (415 B). The owner's own
twelve entries — `cd`, `codex`, `dns`, `etf`, `firefox`, `im`, `tm`, `vix`, `wez`, `windows`, `wok`,
`word` — are unchanged, and the file still sorts and still starts with `#schema=1`.

No other file was touched. `mixed_english_user.tsv` is the only entry under `%APPDATA%\Fcitx5`
whose last-write time is 18:03:02; the other six carry the production Host's own periodic save at
17:56:51, with exactly the sizes they had at 10:56:52. That save is written from the state the
production Host loaded at **10:26:45**, before the incident, so those files were never exposed to
the harness's writes and need no action.

### 4.2 The run

Three hours, four concurrent client connections, on the release build of this branch, with
`FUSION_FCITX_SKIP_USER_PATH=1`. Each client types a mix of pinyin words committed with Space,
candidate digits, punctuation, English letters and abandoned compositions, at roughly 2.7 keys per
second. Every ten minutes the harness samples the Host's private bytes, handle count and thread
count, the per-key round-trip latency of that window (p50/p99/max), the profile directory, and one
settings read on its own connection.

The CSV is `~/worktmp/fusion-windows/r53-key-matrix/soak3h/soak.csv`; the numbers below are copied
from it.

The `f6e4d59` head had a 1-minute smoke (`soak 1 2 <outdir>`) at product-code and tool commit
`f6e4d59`: exit 0, 2 clients, 340 keys, p50 4000 µs, p99 32894 µs, max 338980 µs, 0 reconnect
failures and a successful settings read. The shared-header `host.log` check passed, the CSV header
has only the ten remaining columns, and the before/after snapshots of `%APPDATA%\Fcitx5` (8 files
each) are identical; the most recent production writes were at 13:13:37 local time, before the run.
The later `6a571bb` head changes only `src/tsf/service.cpp`'s async-write counter; the `key_matrix`
and `soak` targets do not link that file, so neither was re-run for this round.

| minute | private bytes | handles | threads | keys | p50 | p99 | max |
|---|---|---|---|---|---|---|---|
| 10 | 83,013,632 | 227 | 11 | 6,489 | 5 094 µs | 35 669 µs | 330 861 µs |
| 20 | 78,798,848 | 229 | 10 | 12,970 | 5 252 µs | 36 209 µs | 56 658 µs |
| 30 | 78,278,656 | 229 | 9 | 19,475 | 5 018 µs | 29 955 µs | 52 953 µs |
| 40 | 86,736,896 | 229 | 10 | 25,985 | 4 555 µs | 29 446 µs | 54 736 µs |
| 50 | 89,190,400 | 229 | 9 | 32,482 | 5 276 µs | 33 536 µs | 57 770 µs |
| 60 | 91,078,656 | 229 | 9 | 38,947 | 5 957 µs | 40 865 µs | 99 662 µs |
| 70 | 89,075,712 | 229 | 10 | 45,437 | 5 320 µs | 35 260 µs | 72 039 µs |
| 80 | 85,557,248 | 229 | 9 | 51,944 | 5 040 µs | 29 806 µs | 51 669 µs |
| 90 | 87,941,120 | 229 | 9 | 58,440 | 5 143 µs | 36 791 µs | 62 885 µs |
| 100 | 87,179,264 | 229 | 9 | 64,913 | 6 253 µs | 40 990 µs | 69 686 µs |
| 110 | 91,353,088 | 228 | 9 | 71,388 | 5 723 µs | 40 930 µs | 68 990 µs |
| 120 | 87,584,768 | 229 | 9 | 77,872 | 5 705 µs | 38 443 µs | 66 946 µs |
| 130 | 92,983,296 | 229 | 9 | 84,365 | 5 151 µs | 35 822 µs | 60 102 µs |
| 140 | 92,930,048 | 229 | 9 | 90,844 | 5 918 µs | 37 534 µs | 64 759 µs |
| 150 | 90,312,704 | 229 | 9 | 97,324 | 5 720 µs | 38 382 µs | 72 297 µs |
| 160 | 88,379,392 | 229 | 9 | 103,788 | 6 133 µs | 43 778 µs | 65 795 µs |
| 170 | 85,245,952 | 229 | 9 | 110,279 | 5 598 µs | 38 286 µs | 69 043 µs |
| 180 | 87,871,488 | 229 | 9 | 116,759 | 5 255 µs | 37 594 µs | 80 571 µs |

**What the series says.**

- **Memory does not grow.** Private bytes moved between 78.3 MB and 93.0 MB for three hours and
  ended at 87.9 MB, between the two extremes and 4.9 MB above the first window. The movement is
  oscillation, not a trend: it rises for three windows and falls for three. There is no monotonic
  slope to extrapolate, which is what a leak would show over 18 samples.
- **Handles and threads are flat.** Handles sat at 229 for seventeen of eighteen windows (227 in
  the first, 228 in the eleventh — both one-off), and threads went 11 → 10 → 9 and stayed at 9 for
  the last eleven windows. Nothing accumulates per key over 116 759 keys.
- **Latency is flat, and the level is the finding.** p50 stayed in 4.6–6.3 ms (median of the
  medians 5.3 ms) and p99 in 29–44 ms (median 37 ms) with no upward drift — window 18 looks like
  window 3. The absolute numbers are worth recording: **a key costs about 5 ms at the median and
  37 ms at the 99th percentile**, which is the pipe round trip plus the engine's own event-loop
  hand-off, with four connections sharing one Host. No key in any window came near the 2 s request
  timeout, so no dispatch took the fail-open or recovery path by timeout.
- **The settings read worked in every window** (18 of 18), so the separate settings connection
  stayed serviceable throughout.
- **No user-data-write series was recorded, for the reason in §4.1** — the engine had no user path.
  The three-hour CSV predates the removal of the four profile columns and carries them as zeros.
  `%APPDATA%\Fcitx5` was checked afterwards: the only writes between 11:00 and the end of the run
  are the production Host's own saves at 13:26:51 and 13:56:51, both with the same sizes as its
  10:56:52 save, and my Host wrote nothing anywhere.

**What it does not say.** One Host, one machine, one configuration, four synthetic connections. It
is evidence about this build under this load for three hours; it is not a general claim about
uptime. The one measurement it was meant to make and could not — how long an autosave blocks a key —
is unmeasured, and §4.1 says why.

### 4.3 R48

R48 records an Explorer stall whose cause was never determined, and it stayed open partly because
"slowdowns after long uptime" had no measurement behind it. This run is that measurement for the
Host half: **three hours, 116 759 keys, no growth in memory, handles or threads, and no drift in
p50 or p99.** It does not explain the Explorer stall — the stall is in the TIP inside Explorer, not
in the Host, and this run did not have a TIP attached to an application — but it removes the
"the Host degrades with uptime" hypothesis from the list, which is the part of R48 the Host can
answer.

---

<a id="r53-measurement-design"></a>

## 5. R53 measurement design

> **Status:** implemented and run; the results and the owner's choice are in [§6](#r53-results). This section is the design (linked from [R53](windows-stage6-plan.md#r53) and [ROADMAP](ROADMAP.md#current-next)), updated with the owner's 2026-12-20 to 2026-12-22 decisions ([§5 j](#j-owner-decisions-2026-12-20-to-2026-12-22)). It changes no typing behaviour.
> **Pinned code baseline:** all `fusion-windows` source and test citations in this section refer to commit [`8bf4395344bf60f6aaf7ae86d1753dab13a98d06`](https://github.com/choicky/fusion-windows/tree/8bf4395344bf60f6aaf7ae86d1753dab13a98d06) (`v0.4.2`, current `main`).
> **Architecture invariants ([D072](DECISIONS.md#d072--windows-boundary), [U3](windows-stage6-plan.md)):** per-key latency and pairing telemetry (both detail and summary files) live under `FUSION_TSF_DIAGNOSTICS` / `FUSION_HOST_DIAGNOSTICS` (default off), carry zero key identity or text, emit no new per-key log line, keep `tests/key_matrix` byte-identical, change neither IPC protocol nor `FusionHost` / `fcitx5` behaviour, and ship no test-only target in the installer package.

### a. Key identity for the pairing counters

**Current implementation.** [`key_pairing()`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L140-L145) maintains one `thread_local KeyPairing` instance per UI thread (matching TSF's apartment threading). [`key_event_id(wparam, lparam)`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L152-L156) ignores `wparam` and constructs [`KeyEventId{scan, time}`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/key_pairing.hpp#L23-L29) from bits `16..23` of `lparam` and `GetMessageTime()`. All four key callbacks call into [`KeyPairing::touch()`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/key_pairing.cpp#L7-L21):

- [`OnTestKeyDown`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L976-L1036) -> `on_test_key(id, *pfEaten != FALSE)` ([`key_pairing.cpp#L23-L38`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/key_pairing.cpp#L23-L38))
- [`OnKeyDown`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L1156-L1205) -> `on_key_down(id)` ([`key_pairing.cpp#L40-L50`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/key_pairing.cpp#L40-L50))
- [`OnTestKeyUp`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L1038-L1069) -> `on_test_key_up(id)` ([`key_pairing.cpp#L52`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/key_pairing.cpp#L52))
- [`OnKeyUp`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L1071-L1147) (when `routes_release` and `release_admissible` hold) -> `on_key_up(id)` ([`key_pairing.cpp#L54`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/key_pairing.cpp#L54))
- [`Deactivate`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L863-L902) -> `flush()` and `KEY_PAIRING` log emit ([`key_pairing.cpp#L58-L66`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/key_pairing.cpp#L58-L66))

Whenever `id != current_`, `touch()` closes any earlier `unmatched_true_` as `t_true_without_k`, opens a new `sequence_`, and resets `seen_t_`.

**Where `GetMessageTime()` misidentifies messages.**

1. **`T` or `K` invoked across a changed message timestamp:** `GetMessageTime()` returns the timestamp of whichever message the UI thread most recently retrieved via `GetMessage` / `PeekMessage`, not a handle to the keystroke. If an application (such as Notepad++ / Scintilla) peeks/dispatches an intermediate message or invokes `T` or `K` outside the original `WM_KEYDOWN` dispatch, `GetMessageTime()` shifts between `T` (`t1`) and `K` (`t2`). Even for one physical press, `{scan, t2} != {scan, t1}` causes `touch()` to advance `sequence_`, turning one true pair into `t_true_without_k += 1` and `k_without_t += 1`.
2. **Injected keys with `time == 0` and ~15.6 ms tick collisions:** As noted in [`service.cpp#L149-L151`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L149-L151), synthetic/injected keys can have `GetMessageTime() == 0`; moreover Windows message time shares the coarse ~15.6 ms system tick. Two distinct consecutive presses of the same key within one tick (or both with `time == 0`), or a rapid press + `OnTestKeyUp` release within the same tick, produce identical `{scan, time}` and collapse onto the same `sequence_` (undercounting new keys as `t_repeated` or conflating press and release).
3. **Auto-repeat key-downs:** Held-key auto-repeats carry the same `scan` and can share the same coarse tick when queued/drained rapidly, while `lparam` bit 30 (`previous_key_state = 1`) distinguishes them from the initial press (`bit 30 = 0`).

**Candidate corrected identities (compared).**

| Candidate | Key identity & matching rule | Privacy / U3 compliance | What it gets wrong |
| :--- | :--- | :--- | :--- |
| **WeType-style `wParam` (`windows-key-decision-survey.md`)** | Pair `T` and `K` on `wparam` (Virtual-Key code). | **Fails `KeyPairing` invariant** ([`key_pairing.hpp#L10-L13`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/key_pairing.hpp#L10-L13)): `KeyPairing` must never inspect `wparam` / VK identity; injected `VK_PACKET` characters also collide on `0xE7` (`scan=0`). | Still cannot separate two back-to-back presses of the same key without ordering/state, and conflates main vs numpad `Enter` that `scan + extended` separate. |
| **I1: `lParam` hardware tuple + arrival order (no `GetMessageTime()`)** | `KeyEventId{scan (bits 16..23), extended (bit 24), prev_down (bit 30), transition_up (bit 31)}` + thread-local `closed_by_k` flag: a press matches an open `T` iff the tuple matches and `!closed_by_k`; once `K` pairs it sets `closed_by_k = true` so a second press of the exact same key starts a new `sequence_`. Releases (`transition_up = 1`) never share `sequence_` with presses. | Strictly preserves no-content rule (only hardware scan/flags, never `wparam`). | (1) If an app drops `K` after `T(TRUE)` and the very next event is a fresh initial press (`prev_down = 0`) of the *exact same* physical key, I1 sees the same tuple with `!closed_by_k` and counts `t_repeated` instead of closing the first press as `t_true_without_k`; (2) `VK_PACKET` (`scan = 0`) cannot distinguish two different injected Unicode presses; (3) interleaved lookahead `T(key A) -> T(key B) -> K(key A)` closes `A` early as `t_true_without_k`. |
| **I2: I1 + diagnostic `t_k_time_shifted` counter (decided 2026-12-20 for R53)** | Use **I1** for `KEY_PAIRING` equality/state transitions, and pass `GetMessageTime()` solely to compare `msg_time_k != msg_time_t` when `K` pairs with an open `T`, incrementing `t_k_time_shifted` in `KEY_OUTCOMES`. No secondary `GetMessageTime()` distinction is used. | Strictly no content; `GetMessageTime()` never splits `sequence_` and is never logged. | Inherits I1's dropped-`K`-then-same-key edge case, `VK_PACKET` `scan = 0`, and interleaved-lookahead limitation. Distinguishes `t_repeated` from same-key-dropped-`K` only when the app does *not* drop `K` before the same key repeats. |

*(Adopted choice: **I2** with no secondary `GetMessageTime()` distinction, per [§5 j](#j-owner-decisions-2026-12-20-to-2026-12-22).)*

**Verification in unit tests and owner run.**

- **Unit tests ([`tests/key_pairing.cpp`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/tests/key_pairing.cpp)):**
  1. `T(scan=0x1e, ext=0, prev=0, up=0, msg_time=1000, eligible=true)` -> `K(same lParam flags, msg_time=1016)`: assert `t=1, t_true=1, k=1, t_true_without_k=0, k_without_t=0, t_k_time_shifted=1`, same `seq`.
  2. Double `T` on same key (`T(TRUE)` -> `T(FALSE)`) -> `K`: assert `t=2, t_repeated=1, t_true_without_k=0, k_without_t=0`.
  3. Two consecutive presses of the same key with `msg_time=0` (`T->K` then `T->K`): assert `seq` increments from `1` to `2`, `t_repeated=0`, `k_without_t=0`.
  4. Initial press (`prev=0`) followed by auto-repeat (`prev=1`): assert distinct `seq`s.
  5. `T(TRUE, up=0)` followed by `OnTestKeyUp(up=1)` in the same tick (`msg_time` equal) without `K`: assert release gets a new `seq` and increments `t_true_without_k=1`.
  6. `KEY_PAIRING` contract assertion ([`tests/key_pairing.cpp#L128-L137`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/tests/key_pairing.cpp#L128-L137)) continues passing unchanged.
- **How it confirms or refutes the 2026-12-14 Notepad++ hypothesis (`t=57 t_true=38 k=38 t_true_without_k=38 k_without_t=38`):**
  - **Confirms R71 hypothesis** if a Notepad++ run under I2 shows `t_true_without_k == 0` (or near `0`) and `k_without_t == 0` (or near `0`) while `t_k_time_shifted ≈ t_true` (matching the 38/38 split): proving Notepad++ delivered `K` for every `T(TRUE)` and only `GetMessageTime()` moved in between.
  - **Refutes R71 hypothesis** if `t_true_without_k` and `k_without_t` remain high (~equal to `k`) with I2: proving `K` truly arrives under a different scan/flag tuple or is genuinely dropped/synthesized asymmetrically in Notepad++, invalidating Weasel-style `T`-caching on Notepad++.

### b. Per-key latency

**What is timed (when `diag::enabled()` is true).**

| Series | Code scope timed | Bound / path covered |
| :--- | :--- | :--- |
| `t` | [`OnTestKeyDown`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L976-L1036) | Eligibility + entry lookup (cold context may invoke [`ContextRegistry::resolve`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/context_registry.cpp#L143-L179) -> `ensure_link(200ms)`; warm context is local-only). |
| `k_total` | [`OnKeyDown`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L1156-L1205) | Full synchronous `OnKeyDown` work excluding the 200-K summary flush write itself (`async_effects` stays counted in `KEY_PAIRING` for deferred [`AsyncPumpSession`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L345-L362) work). |
| `k_link` | [`ensure_semantic_ready()`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/semantic.cpp#L265-L301) (plus cold [`ContextRegistry::resolve`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/context_registry.cpp#L150) when called from `OnKeyDown`) | [`IpcBackend::ensure_link(kLinkTimeout)`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/ipc/ipc_backend.cpp#L74-L91) (`connect(200ms)` + `handshake(200ms)` = up to 400 ms) + [`IpcBackend::bind()`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/ipc/ipc_backend.cpp#L113-L124) (`kRequestTimeout`). Steady-state hit when connected+bound is sub-microsecond. |
| `k_rpc` | [`dispatch_real`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/semantic.cpp#L621-L760) `real_backend_->send()` ([`ipc_backend.cpp#L186-L216`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/ipc/ipc_backend.cpp#L186-L216)) and candidate cursor RPC ([`semantic.cpp#L365-L366`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/semantic.cpp#L365-L366)) | Named Pipe write + Host execution + read, bounded by `kRequestTimeout = 2000 ms` ([`pipe_client.hpp#L19`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/ipc/pipe_client.hpp#L19)). **`k_rpc` samples requests written or possibly written to the pipe** (`n_k_rpc <= n_k_total`): [`WriteOutcome::Written`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/ipc/pipe_client.hpp#L26-L31), `WriteOutcome::Uncertain` (bytes possibly accepted), and a post-write response timeout ([`ipc_backend.cpp#L204-L216`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/ipc/ipc_backend.cpp#L204-L216)) all remain `k_rpc` samples, because such a request may have reached the Host and its time is real. A provably unwritten request (link down at send, or `WriteOutcome::NotWritten`, [`ipc_backend.cpp#L194-L203`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/ipc/ipc_backend.cpp#L194-L203)) is excluded from `k_rpc` and counted in `k_link_fail` ([§5 e](#e-r54-refused-bind-key-loss)). |
| `k_local` | Derived per key: `max(0, k_total - k_link - k_rpc)` | TIP entry resolution, `ITfEditSession` setup, candidate window sync, UTF-16 normalization, and diagnostic log formatting overhead when on. |
| `host_invoke` *(Host opt-in, see [item d](#d-autosave-blocking) & [item j](#j-owner-decisions-2026-12-20-to-2026-12-22))* | [`HostServer::Connection::handle_send`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/host/host_server.cpp#L1149-L1155) around `backend_mutex` + `backend.send(host_stimulus)` | Isolates `FusionHost` lock contention + [`FcitxBackend::invoke`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/fcitx/backend.cpp#L2625-L2659) from Named Pipe transport (`k_rpc - host_invoke`). |

**Clocks, aggregation, and 512-byte line budget.**

- **Clock:** TIP uses Win32 `QueryPerformanceCounter` / `QueryPerformanceFrequency` (monotonic, sub-microsecond, zero heap allocation, no CRT locks in third-party processes). Host uses `std::chrono::steady_clock` (already used in [`fcitx/backend.cpp#L2639`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/fcitx/backend.cpp#L2639)).
- **Windowed emission:** Histograms stay `thread_local` per UI thread and flush alongside `KEY_PAIRING` every 200 `K` ([`summary_due()`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/key_pairing.cpp#L68-L70)) and on [`Deactivate()`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L897-L898), resetting each window after emission. Each emission carries a monotonic per-thread `window_seq=<n>` (`1, 2, ...`) plus `window_start_ts` and `window_end_ts` using `GetTickCount64()` (matching `ts=` in [`diag.cpp#L133`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/diag.cpp#L133)), allowing offline summation across all windows of an application AND millisecond correlation with `FusionHost`.
- **Per-series lines:** [`diag::diagf`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/diag.cpp#L147-L154) uses `char buffer[512]`, so each non-empty series emits its own `KEY_LATENCY` line:
  `KEY_LATENCY series=<name> window_seq=<seq> window_start_ts=<ms> window_end_ts=<ms> n=<cnt> max_us=<max> sum_us=<sum> b=<c0,c1,...,c35>`

**Histogram bucket layout (36 fixed integer buckets in microseconds).**

- `b0..b9` (`0–1,000 us`): ten `100 us` steps (`[0,100), ..., [900,1000)`) — resolves sub-ms `T`, `k_link` steady-state, and `k_local`.
- `b10..b18` (`1–10 ms`): nine `1 ms` steps (`[1000,2000), ..., [9000,10000)`) — resolves steady-state P50 (~5 ms in soak §4).
- `b19..b27` (`10–100 ms`): nine `10 ms` steps (`[10000,20000), ..., [90000,100000)`) — resolves P95/P99 (~37 ms in soak §4).
- `b28..b35` (`100–2,000+ ms`): `[100ms,150ms)`, `[150ms,200ms)`, `[200ms,300ms)`, `[300ms,500ms)`, `[500ms,1000ms)`, `[1000ms,1500ms)`, `[1500ms,2000ms)`, `[2000ms,+inf)`. Boundaries align directly with `kLinkTimeout = 200 ms` and `kRequestTimeout = 2000 ms`, while `max_us` records exact 1 µs maxima. Line length with `<= 200` samples per window is well under 260 bytes (~50% of `diagf`'s 512-byte limit).

**Sample size per application for meaningful `P99` and `P99.9`.**

- `P99.9` estimates a `1 in 1,000` tail event. At `N = 1,000`, `P99.9` collapses to the single `max` sample and has a `36.8%` chance of observing zero tail events of rate `0.001`; reaching **`N >= 3,000` `K`** yields at least 3 expected tail observations (`~5%` zero-hit probability).
- Per the owner's two-part collection plan ([§5 f](#f-owner-procedure-step-by-step), [§5 j](#j-owner-decisions-2026-12-20-to-2026-12-22)): targeted ~`1,000 K` sessions per installed app establish pairing, loss, and **`P99` as the reliable tail**, while 2–3 days of normal use accumulate larger `K` volumes. **`P99.9` is reported only for applications reaching `>= 3,000 K`, and is otherwise marked `indicative`.**

**Overhead when diagnostics are OFF vs ON.**

- **When OFF (default) — option A (decided 2026-12-21, [§5 j](#j-owner-decisions-2026-12-20-to-2026-12-22)):** At `8bf4395`, [`diag::event`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/diag.cpp#L119-L124) acquires `win32::SrwMutex` before discovering `state.enabled == false`, callers evaluate `diag::diagf(...)` arguments across many independent sites (`KEY_ARRIVAL`, `CLASSIFY`, `BACKEND`, etc.), `T` and `K` are separate TSF callbacks (architecture §7.2), and `KeyPairing` plus `GetMessageTime()` run unconditionally on [`service.cpp#L997`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L997), [`#L1059`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L1059), [`#L1116`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L1116), [`#L1166`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L1166), [`#L359`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L359), and [`#L897`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L897) (where the pairing `seq` is consumed only by diagnostic lines such as [`#L1195`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L1195)). Under **option A**, the implementation adds a cached, lock-free `diag::enabled()` query (e.g. `InitOnceExecuteOnce` caching into an atomic/read-only `bool`), and **each diagnostic site and each measurement entry point checks `diag::enabled()` once**: when diagnostics are off, **no R53 work runs** — no `KeyPairing` update, no `GetMessageTime()` call, no QPC call, no histogram or outcome work, no summary formatting, no file I/O, and no locking. Option B (a single branch check spanning a whole physical key by restructuring all existing detail diagnostics) is **not** adopted: it is outside this measurement's scope and would optimise an unmeasured cost.
- **Measuring diagnostics-off cost and ON overhead:** Add an offline microbenchmark (non-packaged test target) running 10,000 mock `OnTestKeyDown` / `OnKeyDown` iterations across three modes: (1) **diagnostics OFF** — reporting the per-key cost in **ns** as the evidence; (2) QPC + histogram ON with file logging suppressed; and (3) full `FUSION_TSF_DIAGNOSTICS=1` (measuring both histogram overhead per key and existing per-key `TEST_KEY`/`KEY_ARRIVAL`/`CLASSIFY`/`BACKEND` file write cost in `k_local`).

**Summary survival across bounded logs (2 MiB recreate analysis).**

- **Observed bound behaviour at `8bf4395`:**
  - *TIP log* ([`src/tsf/diag.hpp#L22`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/diag.hpp#L22), [`src/tsf/diag.cpp#L44-L92`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/diag.cpp#L44-L92)): `kMaxFileBytes = 2 MiB` (`2,097,152 B`). In `ensure_open_locked()`, once `state.written >= kMaxFileBytes`, `close_locked()` resets `written = 0` and reopens the exact same path (`%LOCALAPPDATA%\fusion-tsf\fusion-tsf-<pid>.log`, or `FUSION_TSF_LOG`) with `CREATE_ALWAYS`, recreating the single file empty with no backup copy.
  - *Host log* ([`src/host/host_diag.hpp#L44-L47`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/host/host_diag.hpp#L44-L47), [`src/host/host_diag.cpp#L82-L198`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/host/host_diag.cpp#L82-L198)): same `kMaxFileBytes = 2 MiB`. On startup, `initialize_locked()` calls `apply_retention()` once to prune old `fusion-host-*.log` files so at most `kRetentionFiles = 5` files remain; during runtime, `event()` (`host_diag.cpp#L174-L176`) checks `state.written >= kMaxFileBytes` before writing and calls `open_locked()`, recreating that same `fusion-host-<pid>.log` file empty via `CREATE_ALWAYS`.
- **Measured/estimated bytes per key from source:** Every line written via [`diag::event`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/diag.cpp#L133) carries a `~32–36 B` prefix (`ts= pid= tid= <NAME> \r\n`). From [`src/tsf/service.cpp`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L1030-L1285):
  - *Idle / forwarded key (`T` + `K` + `TEST_KEY_UP`):* `TEST_KEY` (~75 B), `KEY_ARRIVAL` (~77 B), `CLASSIFY` (~75 B), redacted `BACKEND` (~57 B), `FCITX_BATCH` (~74 B), redacted `PASS` (~53 B), and `TEST_KEY_UP` (`service.cpp#L1066`, ~78 B) ≈ **`480–500 B/key`** (`~410 B/key` without RPC).
  - *Composing Pinyin key:* replaces `PASS` with `1–2` redacted `FRONTEND_OP` lines (~62 B each), `SYNC_REQUEST` (~79 B), `FRONTEND_SETTLE` (~76 B), plus `CANDIDATE_VIEW` (`candidate_view.cpp#L379`, ~105 B) and `ANCHOR_PROBE` (`service.cpp#L492-L504`, ~100 B) ≈ **`800–1,050 B/key`**.
  - *Summary lines every 200 `K`:* `KEY_PAIRING` (~130 B) + `KEY_OUTCOMES` (~135 B) + up to 5 `KEY_LATENCY` lines (~210 B each) ≈ **`1,315 B` per 200 `K`** (`~6.6 B/key` amortized).
  - **When `2 MiB` is reached:** at `~600–850 B/key` mixed typing, the TIP detail file hits `2 MiB` in **`~2,500–3,500` keys** (`~2,000–2,600` mostly composing; up to `~4,200` mostly idle). A 1,000-K targeted test stays within `2 MiB`, whereas a long-lived process (Word, Notepad++, Chrome) over 2–3 days of normal use fills `2 MiB` repeatedly and recreates empty—silently discarding all earlier `KEY_PAIRING`, `KEY_OUTCOMES`, and `KEY_LATENCY` windows. Similarly, across 2–3 days of shared multi-app `ENGINE_STATE` transitions ([`host_server.cpp#L1231`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/host/host_server.cpp#L1231)) or restarts (`>5` Host starts), `FusionHost` risks wrapping or pruning `HOST_LATENCY` / `HOST_INVOKE_SLOW`.
- **Comparison and chosen survival design:**
  1. **(i) Separate per-process summary file never touched by detail-log recreate or existing filename globs (CHOSEN):** Existing readers and retention match `fusion-host-*.log` ([`src/host/host_diag.cpp#L23`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/host/host_diag.cpp#L23), [`tests/stage4a_ipc.cpp#L3239`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/tests/stage4a_ipc.cpp#L3239)) and `fusion-tsf-*.log` ([`tools/tsf/search-box-burst.ps1#L215`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/tools/tsf/search-box-burst.ps1#L215), [`#L258`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/tools/tsf/search-box-burst.ps1#L258)). To match none of those globs while still ending in `.log` for the non-recursive `*.log` collector in `fusion-host` and `fusion-tsf`:
     - *TIP summary file:* `%LOCALAPPDATA%\fusion-tsf\fusion-summary-tsf-<pid>.log` (or suffixed `fusion-summary-tsf-<pid>-2.log`, `-3.log`, ... on collision; glob `fusion-summary-tsf-*.log`). When `FUSION_TSF_LOG` is set (e.g. `<dir>\<basename>`), derive the base summary path in the same directory as **`<dir>\fusion-summary-<basename>`** (appending `.log` if `<basename>` does not end with `.log`), with the same `-2.log`, `-3.log`, ... collision suffix before `.log` so it ends in `.log` and never starts with `fusion-tsf-` or `fusion-host-`. A summary file must never be written into or overwrite an existing file (e.g. after PID reuse across a multi-day run): the process opens the first free name exclusively and holds one process only. Each TIP summary file starts with **exactly one `PROCESS` line** written when the file is created: `PROCESS exe=<name>` (`ts=<ms> pid=<pid> tid=<tid> PROCESS exe=<name>` via `diag::event`-style formatting), where `<name>` is the process's own executable base file name (`GetModuleFileNameW(nullptr)` or equivalent) with directory stripped, characters outside `[A-Za-z0-9._+-]` replaced by `_`, truncated to **`64` characters** (`fallback=unknown` if empty; zero path separators, spaces, or `=` — e.g. `exe=notepad++.exe`). Like TIP detail logs, TIP summary files have no retention pruning today (one summary file per process; each file holds one process only).
     - *Host summary file:* `%LOCALAPPDATA%\fusion-host\fusion-summary-host-<pid>.log` (or suffixed `fusion-summary-host-<pid>-2.log`, `-3.log`, ... on collision, never overwriting an existing file), carrying only `HOST_LATENCY` and `HOST_INVOKE_SLOW` (`>= 50 ms`). Its retention pattern (`fusion-summary-host-*.log`) matches all base and suffixed Host summary files and keeps the **20 most recent** files, independent of the detail logs' `kRetentionFiles = 5`.
     - *Bounds & lifetime (stop-at-cap, [§5 j](#j-owner-decisions-2026-12-20-to-2026-12-22)):* At `~1,315 B` per 200 `K` (`~6.6 KB` per `1,000 K`), each summary file (`fusion-summary-tsf-<pid>.log` and `fusion-summary-host-<pid>.log`, or `-<k>.log` suffixed sibling) has its own **`2 MiB`** cap, separate from the detail log's `2 MiB` bound (holding **`> 300,000 K`** per TIP process and thousands of `200`-request histograms and slow-invoke events in Host untouched by `ENGINE_STATE` churn). Once a summary file reaches its `2 MiB` cap, **it stops appending and is never truncated or recreated**, so earlier windows and the opening TIP `PROCESS` line survive. Both reuse `has_content()` redaction and carry monotonic per-thread `window_seq=<n>`. Summary files exist only while diagnostics are opted in and are deleted by the owner after the measurement.
  2. **(ii) Cumulative histograms and `KEY_OUTCOMES` in the single 2 MiB file (REJECTED):** Eliminates extra files and lets cumulative totals reappear after the next 200-`K` or `Deactivate()` flush. **Loses** independent `[window_start_ts, window_end_ts]` tail resolution and per-window `max_us` once cumulative `max_us` saturates (differencing adjacent cumulative histograms fails for every window discarded before recreate, breaking autosave window alignment); also fails to preserve Host `HOST_INVOKE_SLOW` timestamps across Host detail recreate and loses the final un-flushed tail if a process exits after recreating `2 MiB`.
  - **Decision:** Option **(i)** is adopted so per-window latency resolution, Host `HOST_INVOKE_SLOW` clustering, and cumulative `KEY_PAIRING` survive multi-day runs with zero interference with existing filename globs ([§5 j](#j-owner-decisions-2026-12-20-to-2026-12-22)).

### c. Privacy

- **Zero key identity or text across detail and summary files:** Neither TIP summary files (`fusion-summary-tsf-<pid>.log`, suffixed `fusion-summary-tsf-<pid>-<k>.log`, or `FUSION_TSF_LOG`-derived `fusion-summary-*.log`) carrying `PROCESS`, `KEY_PAIRING`, `KEY_OUTCOMES`, and `KEY_LATENCY` nor Host summary files (`fusion-summary-host-<pid>.log` and suffixed `fusion-summary-host-<pid>-<k>.log`) carrying `HOST_LATENCY` and `HOST_INVOKE_SLOW` receive `wparam`, virtual key, scan code, `lparam`, UTF-8 character, keysym, preedit, commit, candidate text, or user file path. `KEY_LATENCY` emits only `series=<enum>`, `window_seq=<n>`, `GetTickCount64()` window timestamps, sample counts, microsecond integers, and 36 non-negative bucket counts. `KEY_OUTCOMES` emits only integer counts (`t_true_k_fail_open`, `bind_refused`, `k_link_fail`, `k_rpc`, `k_local_only`, `t_k_time_shifted`). Host `HOST_INVOKE_SLOW` emits only `kind=send elapsed_ms=<n>` with `ts=`. Both summary writers pass every line through `has_content()` ([`src/tsf/diag.cpp#L96-L113`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/diag.cpp#L96-L113), [`src/host/host_diag.cpp#L180-L185`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/host/host_diag.cpp#L180-L185)).
- **`PROCESS` line privacy boundary & U3 (a) compliance:** `PROCESS exe=<name>` emits **only** the bounded (`<= 64` chars), sanitised (`[A-Za-z0-9._+-]`, non-safe chars replaced by `_`) executable base file name from `GetModuleFileNameW(nullptr)` with the directory stripped — never a directory path, path separator (`\` or `/`), window title, command line, document name, or user name. It is written **only** when `FUSION_TSF_DIAGNOSTICS` is opted in, **once** at summary-file creation (one process per file), and **only** to the TIP summary file (`fusion-summary-tsf-<pid>.log`, suffixed `fusion-summary-tsf-<pid>-<k>.log`, or `FUSION_TSF_LOG`-derived summary file) — never to the TIP detail log, Host logs, `recovery.log`, or any always-on file. This stays within [U3 (a)](windows-stage6-plan.md) (opt-in, no key/text content: an executable base file name is process metadata, not key or text content) and leaves [D092](DECISIONS.md#d092--windows-host-automatic-orderly-restart-with-a-cap-partial-supersession-of-d084-u7)'s `recovery.log` rule and [§8.7](windows-stage6-plan.md#r69-recovery-design)'s `BACKEND_FENCED` rule unchanged. `"exe="` is not a forbidden marker in `has_content()` and cannot carry text because it comes solely from the sanitised image basename (while existing forbidden markers still trigger `privacy=redacted`).
- **Existing `KEY_PAIRING` contract preserved verbatim:** [`KeyPairing::summary()`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/key_pairing.cpp#L72-L84) keeps its exact field list and order so [`tests/key_pairing.cpp#L128-L137`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/tests/key_pairing.cpp#L128-L137) (`"t=200 t_true=67 k=200 "` prefix and ban on `"vk"`, `"scan"`, `"0x"`) holds unmodified; the same ban is asserted against `KEY_OUTCOMES` and `KEY_LATENCY`.
- **No per-key lines added:** No new per-key diagnostic event is introduced in TSF (all key timing and outcome data are aggregated per 200-K window and on `Deactivate()`).
- **Extending [`tests/diag_policy.cpp`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/tests/diag_policy.cpp#L167-L204) (covering both detail and summary files):**
  1. In `diag_default_off` (`default` mode), verify no `PROCESS` line is written and neither the `FUSION_TSF_LOG` detail file nor its `fusion-summary-*.log` companion file is created.
  2. In `diag_optin_redacted` (`optin` mode), verify **exact one** `PROCESS exe=<name>` line is emitted to the `FUSION_TSF_LOG`-derived `fusion-summary-*.log` file on creation, and valid `KEY_PAIRING`, `KEY_OUTCOMES`, and `KEY_LATENCY` lines land verbatim in that summary file without triggering `privacy=redacted` and without mixing into the detail file's `2 MiB` recreate budget.
  3. Verify the emitted `exe=` value never contains `\`, `/`, spaces, `=`, or any other field, that an over-long or unsafe filename is sanitised and truncated to `64` chars, and that `"exe="` is not itself redacted by `has_content()` and cannot carry text.
  4. Inject each forbidden marker (`vk=`, `symbolic=`, `text=`, `preedit=`, `commit=`, `candidate=`) into both the detail writer and the summary writer and assert both emit `privacy=redacted`.
  5. Verify Host summary logging (`FUSION_HOST_DIAGNOSTICS`, `fusion-summary-host-*.log`) under the same default-off, opt-in, and marker-redaction checks.

### d. Autosave blocking

**Constraint ([§4.1](#41-the-isolation-that-failed-and-how-it-was-contained)):** Fcitx5 on Windows ignores `FCITX_CONFIG_HOME` / `FCITX_DATA_HOME`, so [`FUSION_FCITX_SKIP_USER_PATH=1`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/fcitx/backend.cpp#L2656-L2659) must stay set in automated tests and no test harness may write to `%APPDATA%\Fcitx5`.

**What is observable today vs what is added.**

- Today [`src/host/main.cpp#L450-L455`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/host/main.cpp#L450-L455) logs `backend_shutdown_begin fcitx_save=on_exit` / `backend_shutdown_end elapsed_ms=...` **only on Host shutdown**. Neither [`FcitxBackend::invoke`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/fcitx/backend.cpp#L2625-L2659) nor [`HostServer::Connection`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/host/host_server.cpp#L1149-L1155) logs periodic `AutoSavePeriod` saves or non-timeout `invoke()` durations.

**Decided method (2026-12-20, [§5 j](#j-owner-decisions-2026-12-20-to-2026-12-22)).**

1. **Normal multi-day observation window (no dedicated timed session):** Across 2–3 days of normal everyday use with both `FUSION_TSF_DIAGNOSTICS=1` and `FUSION_HOST_DIAGNOSTICS=1` enabled, `FusionHost.exe` naturally stays running across multiple default ~30-minute Fcitx5 `AutoSavePeriod` intervals.
2. **Diagnostics-only Host timing (no filesystem polling):** In [`HostServer::Connection::handle_send`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/host/host_server.cpp#L1149-L1155) (keeping `src/fcitx/backend.cpp` and `fcitx5` untouched), when [`fusion::host::diag::enabled()`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/host/host_diag.cpp#L173-L177) is true:
   - Aggregate `handle_send` microseconds into `HOST_LATENCY` (emitted every 200 requests and at shutdown) and emit `HOST_INVOKE_SLOW kind=send elapsed_ms=<n>` whenever `elapsed_ms >= 50` into the Host summary file (`fusion-summary-host-<pid>.log` or suffixed `-2.log`, `-3.log`, ... on collision).
   - Do **not** add file-attribute or directory polling inside `FusionHost`.
3. **Timestamp join and single pre-exit owner confirmation:** Because [`fusion-summary-tsf-<pid>.log`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/diag.cpp#L133) (and its suffixed `fusion-summary-tsf-*.log` siblings) and [`fusion-summary-host-<pid>.log`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/host/host_diag.cpp#L191-L193) (and its suffixed `fusion-summary-host-*.log` siblings) share the system-wide monotonic `ts=GetTickCount64()` clock, autosave stalls are identified offline from periodic (`~30 min` / `~1,800,000 ms` of Host uptime) clusters of `HOST_INVOKE_SLOW` timestamps joined against TIP `KEY_LATENCY [window_start_ts, window_end_ts]` `k_rpc` tail spikes, and confirmed by **one read-only owner check of `%APPDATA%\Fcitx5\pinyin\user.{dict,history}` `LastWriteTime` before `FusionHost.exe` exits** (checking *before* Host exit is essential because `fcitx_save=on_exit` at `src/host/main.cpp#L450-L455` also saves and overwrites `LastWriteTime`).

### e. R54 refused-bind key loss

**Why R54 hides in current `KEY_PAIRING`.** In [R54](windows-stage6-plan.md), [`FcitxBackend::context_bound = 64`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/fcitx/backend.cpp#L69) is Host-global while `ContextRegistry` (`kContextHardLimit = 64`) is per UI thread. When total contexts across apps reach 64:

1. [`OnTestKeyDown`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L1007-L1009) calls `routes_key()`, which intentionally ignores `backend_ready_` ([`semantic.cpp#L304-L310`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/semantic.cpp#L304-L310)), so `T` answers `TRUE` (`t_true += 1`).
2. [`OnKeyDown`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L1221-L1226) -> `begin_real_key()` -> `ensure_semantic_ready()` ([`semantic.cpp#L287-L301`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/semantic.cpp#L287-L301)) calls `bind()`, which the Host refuses ([`fcitx/backend.cpp#L829-L841`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/fcitx/backend.cpp#L829-L841)). `TextService` logs `BIND_REFUSED` ([`service.cpp#L804-L807`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L804-L807)), `begin_real_key()` returns `Route::FailOpen`, and `dispatch_key_action()` ([`service.cpp#L1278-L1284`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L1278-L1284)) logs redacted `OWN_FAIL_OPEN` and returns `*pfEaten = FALSE`.
3. Because both `T(TRUE)` and `K` ran, `KeyPairing` marks the key cleanly paired (`t_true_without_k = 0`, `k_without_t = 0`), completely hiding the dropped key in `T`-deciding apps.

**How R54 appears in the new counters.** Emit a companion aggregate line alongside `KEY_PAIRING` and `KEY_LATENCY` into the TIP summary file (`fusion-summary-tsf-<pid>.log` or its collision-suffixed sibling, every 200 `K` and at `Deactivate()`, sharing `window_seq=<n>`), resetting each `KEY_OUTCOMES` counter after emission just like `KEY_LATENCY` (while `KEY_PAIRING` remains cumulative per thread as specified in [§1](#1-the-tk-pairing-counters)):

`KEY_OUTCOMES window_seq=<seq> t_true_k_fail_open=<n> bind_refused=<n> k_link_fail=<n> k_rpc=<n> k_local_only=<n> t_k_time_shifted=<n>`

- `t_true_k_fail_open`: incremented whenever `OnKeyDown` had a paired `T(TRUE)` (captured from `KeyPairing::latest_answer()` / `unmatched_true_` state before `on_key_down` clears it) AND returned `*pfEaten = FALSE` on `Route::FailOpen`, policy refusal, `REENTRANT_KEY`, or `UNKNOWN_CONTEXT`. Any non-zero value in a `T`-deciding app is **confirmed key loss**.
- `bind_refused`: incremented on each `BIND_REFUSED` notification for that thread (separating R54 capacity refusal from `k_link_fail`).
- `k_link_fail`: every link failure, including a reconnect drop (`ensure_semantic_ready()` / `ensure_link()`) and a provably unwritten send (link down at send or [`WriteOutcome::NotWritten`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/ipc/pipe_client.hpp#L26-L31), [`ipc_backend.cpp#L194-L203`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/ipc/ipc_backend.cpp#L194-L203)). Excluded from `k_rpc`.
- `k_rpc`: requests written or possibly written to the pipe — `WriteOutcome::Written`, `WriteOutcome::Uncertain` (bytes possibly accepted), and post-write response timeouts ([`ipc_backend.cpp#L204-L216`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/ipc/ipc_backend.cpp#L204-L216)) — matching the `k_rpc` latency histogram sample count 1:1.
- `k_local_only`: counts only keys that needed no RPC at all.
- **What the run reports:** per-application `t_true_k_fail_open` alongside `bind_refused`, `k_link_fail`, `k_rpc`, and `k_local_only`, directly quantifying whether R54 occurs during multi-app daily sessions and how many keys are lost to it.

### f. Owner procedure, step by step

Collection runs in **two parts** ([§5 j](#j-owner-decisions-2026-12-20-to-2026-12-22)):

1. **Install exact-head test build:** Install the exact unreleased test installer built from the later `fusion-windows` measurement PR commit (no dirty/local DLLs). Verify the installed `<version dir>`.
2. **Close target apps & enable diagnostics** (per [daily use](windows-daily-use.md)):
   - Close running test apps first so they inherit fresh variables cleanly.
   - Enable Host diagnostics: `powershell -ExecutionPolicy Bypass -File "<version dir>\host-diagnostics.ps1" -Enable`
   - Enable TIP diagnostics: `[Environment]::SetEnvironmentVariable('FUSION_TSF_DIAGNOSTICS','1','User')`
   - Sign out and back in so every desktop/AppContainer process inherits the opt-in cleanly.
3. **Part A — Targeted session (~`1,000 K` per installed application):**
   Run **Notepad**, **Microsoft Word**, **Notepad++**, and **Google Chrome** (**Chrome only if installed**, exercising both the Chrome address bar and one rich-text web editor), typing about **`1,000 K`** per application covering all shapes from [`windows-key-matrix.md`](windows-key-matrix.md) (`LOST` and `MISSED`):
   1. *Chinese Pinyin composing & commits (~60–70%):* normal syllables, `Space` / digit selection, `Backspace`, `Escape`, punctuation (`:` and Shift punctuation), plus `Left`/`Right`/`Up`/`Down`/`PageUp`/`PageDown` *while composing* (matrix `LOST` navigation/composing shape).
   2. *Shift toggle to English & English typing (~15–20%):* tap `Shift` (`OnTestKeyDown` + `OnKeyUp` toggle) -> type English letters, digits, punctuation (exercises R53 `T(FALSE)->K` after Shift toggle) -> tap `Shift` back to Chinese.
   3. *Function & navigation keys while idle AND while composing (~10%):* `F2`/`F5`/`F11`/`F12`, `Home`/`End`/`Insert`/`Delete`/arrows both with empty preedit and mid-preedit (matrix `LOST` function/composing and idle `F2`/`F5` shapes).
   4. *Shortcut chords (~5–10%):* `Ctrl+A`, `Ctrl+C`, `Ctrl+V`, `Ctrl+Z`, `Ctrl+S` (and a `Ctrl+Alt+...` chord if used) while idle and while composing (matrix `MISSED` shape).
   - Keep multiple apps/documents open concurrently for part of the session to observe whether real multi-app usage reaches `BIND_REFUSED` (R54).
   - Cleanly close these targeted app instances so [`Deactivate()`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/service.cpp#L897-L898) flushes their final partial windows. No PID tracking is needed because each TIP summary file (`fusion-summary-tsf-<pid>.log` or collision-suffixed `-2.log`, `-3.log`, ...) starts with `PROCESS exe=<name>`.
4. **Part B — 2–3 days of normal everyday use:**
   Keep `FUSION_TSF_DIAGNOSTICS=1` and `FUSION_HOST_DIAGNOSTICS=1` enabled across **2–3 days of normal work** in the applications the owner actually uses (no dedicated long single-sitting session required). This accumulates `>= 3,000 K` samples naturally in daily-use apps and crosses multiple ~30-minute `AutoSavePeriod` cycles under live Host uptime.
5. **One read-only pre-exit check of learning file timestamps:**
   Before exiting `FusionHost.exe` or signing out at the end of Part B (so `fcitx_save=on_exit` does not overwrite the periodic autosave timestamp), inspect `LastWriteTime` once read-only:
   `Get-Item "$env:APPDATA\Fcitx5\pinyin\user.dict","$env:APPDATA\Fcitx5\pinyin\user.history" | Select-Object Name, LastWriteTime`
6. **Cleanly close apps & collect logs with the daily-use collector** ([`windows-daily-use.md` §6](windows-daily-use.md#6-reporting-a-problem)):
   Close open apps (`Deactivate()` flush), then run the PowerShell collector block to build `$env:USERPROFILE\fusion-logs-<stamp>.zip`. It reads `*.log` non-recursively in `fusion-host` and `fusion-tsf` (gathering both detail `*.log` and all `fusion-summary-*.log` files including `-2.log`/`-3.log` siblings, plus `recovery.log.1` and the search-box AppContainer folder), while **skipping all `.dmp` dumps** and `%APPDATA%\Fcitx5` files. Note that the opted-in TIP summary files (`fusion-summary-tsf-*.log`, including `<pid>.log` and `-<k>.log`) name the applications (`PROCESS exe=...`), and **the owner decides whom to share the archive with**.
7. **Turn diagnostics back off and remove temporary logs:**
   - `powershell -ExecutionPolicy Bypass -File "<version dir>\host-diagnostics.ps1" -Disable`
   - `[Environment]::SetEnvironmentVariable('FUSION_TSF_DIAGNOSTICS',$null,'User')`
   - Sign out/in (or restart long-lived processes) so normal daily use returns to zero-log default; once `fusion-logs-<stamp>.zip` is verified, delete the measurement `fusion-summary-*.log` and detail `*.log` files under `%LOCALAPPDATA%\fusion-tsf\` and `%LOCALAPPDATA%\fusion-host\` so they do not linger after the measurement.
8. **What the owner sends back:**
   - The single `fusion-logs-<stamp>.zip` archive (if shared),
   - Whether Chrome was installed/tested in Part A,
   - The pre-exit `LastWriteTime` output from step 5 (plus any noticed UI pauses).

### g. Analysis and outputs

**1. Lost-window detection & completeness audit (before tabulating):**

- Parse **per summary file** (`fusion-summary-tsf-*.log` and `fusion-summary-host-*.log`, including suffixed `-2.log`, `-3.log`, ... collision siblings), **not by `pid` alone**, so reused PIDs never mix streams across distinct process lifetimes. Verify one opening `PROCESS exe=<name>` line per TIP summary file (applying that file's executable identity to every `(tid)` stream inside that file), `window_seq` continuity (`1, 2, ...`, step `+1`) per `tid` within each TIP summary file, and `window_seq` continuity per Host summary file; report all suffixed (`-2.log`, `-3.log`, ...) files observed and any missing `window_seq` interval (`start..end`, wall-time gap between bracketing timestamps, and missing `k` delta if bounding `KEY_PAIRING` lines exist).
- Within each summary file, cross-check summed `KEY_LATENCY series=k_total` `n` against delta-differenced `KEY_PAIRING` `k` on every `tid`, and report any active UI thread missing its final `DEACTIVATE` flush, any unattributed TIP summary file lacking a `PROCESS` line (`file`, `pid`, window count, `k` — never guessed into an application), any summary file (TIP or Host) that reached its `2 MiB` stop-at-cap bound (noting `last window_seq` and the missing final `DEACTIVATE`), or any Host lifetime pruned past the 20-file `fusion-summary-host-*.log` retention limit.

**2. Per-application tabulation** (grouped per executable via each TIP summary file's `PROCESS exe=<name>` line, **keyed by file rather than `pid` alone**: summing multiple processes/files of one executable — e.g. Chrome or PID-reused instances — per `exe` **and** reporting per file/`pid` including suffixed files, while listing any unattributed file separately): `KEY_PAIRING` counters are **cumulative per `(file, tid)` thread** ([§1](#1-the-tk-pairing-counters)), so compute per-thread deltas between consecutive `KEY_PAIRING` records on each thread within that file (ending at that thread's final `Deactivate` emission) and sum those per-thread totals across the application—never sum raw cumulative `KEY_PAIRING` lines from the same thread or across files that share a reused PID. `KEY_OUTCOMES` and `KEY_LATENCY` histograms reset after every emission (200-`K` and `Deactivate`), so sum their reset window records directly across each application's files/threads:

- *Pairing & outcomes table:* App | File / PID (`-2.log`/`-3.log` suffixed files and missing windows reported) | `t` | `t_true` | `k` | `t_true_without_k` (% of `t_true`) | `t_repeated` (% of `t`) | `k_without_t` (% of `k`) | `t_k_time_shifted` | `t_true_k_fail_open` | `bind_refused` | `k_link_fail` *(reconnect drops + provably unwritten sends)* | `k_rpc` *(written or possibly written, matching latency `n`)* | `k_local_only` *(no RPC needed)* | `async_effects`.
- *Latency table (ms / µs):* App | Series (`t`, `k_total`, `k_link`, `k_rpc`, `k_local`, plus Host `host_invoke`) | `n` | `P50` | `P95` | `P99` | `P99.9` *(reported only when `n >= 3,000`; otherwise explicitly marked `indicative`)* | `max` (linear interpolation inside each bucket except `b35`, exact `max_us` from counter). Separate Part A targeted metrics from multi-day combined totals when an app spans both parts.
- *Tail & autosave clustering table:* Group `HOST_INVOKE_SLOW` (`>= 50 ms`) bursts separated by ~30 min (`~1,800,000 ms`) of Host `ts=` uptime, join each cluster with overlapping `KEY_LATENCY [window_start_ts, window_end_ts]` `k_rpc` windows (`max_us >= 50,000`), and cross-check against the owner's pre-exit `LastWriteTime` confirmation.

**3. Informing `kLinkTimeout` (`200 ms`) and `kRequestTimeout` (`2000 ms`).** `kLinkTimeout` ([`semantic.cpp#L18`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tsf/semantic.cpp#L18)) governs each phase of `ensure_link` (`connect + handshake`, up to `2 * kLinkTimeout` = 400 ms per [`ipc_backend.cpp#L74-L91`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/ipc/ipc_backend.cpp#L74-L91)). `kRequestTimeout` ([`pipe_client.hpp#L19`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/ipc/pipe_client.hpp#L19)) must stay synchronized with `FcitxBackend::request_wait` ([`fcitx/backend.cpp#L86`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/fcitx/backend.cpp#L86)) because exceeding it triggers `fence()` + R69 automatic Host restart. After measurement data returns, the reviewer computes and presents concrete bounds under each of **T1–T4** and the owner chooses ([§5 j](#j-owner-decisions-2026-12-20-to-2026-12-22)):

- **Rule T1 (Confirm headroom, keep current):** Retain `200 ms` / `2000 ms` (explicitly valid if cold `k_link max` `< 200 ms` and `k_rpc max` including autosave fits safely below `1000 ms`).
- **Rule T2 (Empirical multiple over tail):** Set `kRequestTimeout` to `ceil(factor * max_observed_k_rpc)` (e.g. `2x` observed `max` including autosave, or `3x–5x P99.9` where `N >= 3,000`, keeping `request_wait <= kRequestTimeout`), and `kLinkTimeout` to `half` the acceptable cold-reconnect UI stall given `k_link P99`/`max`.
- **Rule T3 (UI-stall ceiling):** Cap `kRequestTimeout` at a strict human-latency budget (e.g. `500 ms` or `1000 ms`) if steady-state `P99`/`P99.9` fits below it, explicitly accepting R69 Host restart if rare autosaves exceed the cap.
- **Rule T4 (Decoupled link tightening):** Adjust `kLinkTimeout` alone from measured `k_link` while keeping `kRequestTimeout = 2000 ms`.

**4. Feeding the `(B)` / `(C)` / status-quo+narrowing comparison ([`windows-key-decision-survey.md`](windows-key-decision-survey.md), [R53](windows-stage6-plan.md#r53)).**

- **Viability and latency cost of `(B)` (Weasel model — consult engine in `T`, cache decision for `K`):**
  - *Pairing test:* `(B)` requires `t_true_without_k == 0` and `k_without_t == 0` across all 4 applications once `KeyEventId` is fixed. Genuine `t_true_without_k > 0` creates orphaned engine state mutations on phantom `T` calls; genuine `k_without_t > 0` leaves un-tested `K` paths.
  - *Latency `(B)` adds to `T`:* Today `T` (`series=t`) executes zero IPC on warm contexts. Under `(B)`, every tested key moves `k_link + k_rpc` into `OnTestKeyDown` (`T`), shifting **`T` from sub-millisecond local checks to `t + k_link + k_rpc`** (adding measured `k_rpc P50/P95/P99[/P99.9]/max` directly to `T` and increasing risk on apps with `t_repeated > 0` if `T` caching or key identity is imperfect).
- **Viability of `(C)` vs status quo + narrowing:** Evaluated against measured `(B)` `T` latency, real-world frequency of R54 `t_true_k_fail_open`, `k_local` overhead, and the remaining [`windows-key-matrix.md`](windows-key-matrix.md) `LOST`/`MISSED` impact.

### h. Layering per D072

- **Pure, TSF-free layer (tested without COM/`<windows.h>` TSF):**
  - Update `KeyEventId`, `KeyPairing` (**I2**), `KeyOutcomes`, `window_seq`, fixed-bucket `LatencyHistogram`, and the pure executable-basename sanitiser/truncation helper (`<= 64` chars, `[A-Za-z0-9._+-]`, fallback `unknown`, with `"exe="` field constant and `64`-char length bound defined once) inside `src/tsf/key_pairing.{hpp,cpp}` (or sibling pure `src/tsf/key_latency.{hpp,cpp}` / `src/tsf/diag_summary.{hpp,cpp}` modules). Both `FusionTsf` and unit test binaries ([`CMakeLists.txt#L480-L486`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/CMakeLists.txt#L480-L486)) link only pure C++20 code with zero CRT mutexes (`win32/srw_mutex.hpp` discipline preserved).
- **Windows / TSF & Host glue:**
  - `src/tsf/diag.{hpp,cpp}`: add lock-free `diag::enabled()`, separate `2 MiB` stop-at-cap summary stream (`%LOCALAPPDATA%\fusion-tsf\fusion-summary-tsf-<pid>.log`, or `<dir>\fusion-summary-<basename>[.log]` when `FUSION_TSF_LOG` is set — using the first free numeric suffix `-2.log`, `-3.log`, ... before `.log` if the path already exists so an existing file is never written into or overwritten; stops appending at `2 MiB`, never truncated or recreated; untouched by detail-log recreate; no retention pruning, following TIP detail logs), and obtain/sanitise the process executable base file name once per process via `GetModuleFileNameW(nullptr, ...)` when initializing summary logging to emit **exactly one** `PROCESS exe=<name>` line when that summary file is created (never to the detail log, Host logs, `recovery.log`, or always-on files).
  - `src/tsf/service.cpp`: under option A ([§5 j](#j-owner-decisions-2026-12-20-to-2026-12-22)), gate **each** diagnostic site and **each** measurement entry point behind lock-free `diag::enabled()` — including `KeyPairing` updates and `key_event_id` (`GetMessageTime()`) at `:997`, `:1059`, `:1116`, `:1166`, `AsyncPumpSession` `:359`, `Deactivate` `:897`, existing per-key `diagf` calls, QPC timing brackets (`k_rpc` sampled for requests written or possibly written — `WriteOutcome::Written`, `WriteOutcome::Uncertain`, and post-write timeouts — while provably unwritten sends at link-down / `WriteOutcome::NotWritten` increment `k_link_fail` and keys needing no RPC at all increment `k_local_only`), histogram updates, and `KEY_PAIRING` / `KEY_OUTCOMES` / `KEY_LATENCY` emission.
  - `src/host/host_diag.{hpp,cpp}` & `src/host/host_server.cpp`: add separate `2 MiB` stop-at-cap Host summary stream (`%LOCALAPPDATA%\fusion-host\fusion-summary-host-<pid>.log`, or `-2.log`, `-3.log`, ... on collision so an existing file is never overwritten; stops appending at `2 MiB`, never truncated or recreated) with its own `fusion-summary-host-*.log` retention counting both base and suffixed files and keeping the **20 most recent** files (independent of detail logs' `kRetentionFiles = 5`), and under `FUSION_HOST_DIAGNOSTICS=1` record `HOST_LATENCY` + `HOST_INVOKE_SLOW` (`>= 50 ms`) inside [`HostServer::Connection::handle_send`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/host/host_server.cpp#L1149-L1155) using [`host_diag.hpp`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/host/host_diag.hpp) (respecting layering: `src/fcitx/backend.cpp` / `FusionFcitxHost` remains independent of `src/host/host_diag`, with zero filesystem polling and zero `PROCESS` lines).
- **Filename-glob collision check:** before writing the new streams, verify every glob and exact-name reader of `fusion-host*`, `fusion-tsf*`, and `*.log` in `fusion-windows` `src/`, `tests/`, and `tools/` (including [`tools/package/host-recovery.ps1#L50`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/tools/package/host-recovery.ps1#L50) exact `fusion-host-<pid>.log` read, [`tools/package/host-diagnostics.ps1#L83`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/tools/package/host-diagnostics.ps1#L83), [`src/tray/main.cpp#L195`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/tray/main.cpp#L195) `open_log_folder()`, [`tools/tsf/search-box-burst.ps1#L215`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/tools/tsf/search-box-burst.ps1#L215), and [`tests/stage4a_ipc.cpp#L3239`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/tests/stage4a_ipc.cpp#L3239)) and confirm none is affected.
- **Unchanged boundaries:** zero IPC protocol changes (`include/fusion/ipc_protocol.hpp`), zero Host runtime behaviour changes, zero `fcitx5` shared-engine changes, zero change to always-on `recovery.log` ([D092](DECISIONS.md#d092--windows-host-automatic-orderly-restart-with-a-cap-partial-supersession-of-d084-u7)) or Host `BACKEND_FENCED` ([§8.7](windows-stage6-plan.md#r69-recovery-design)), byte-identical [`tests/key_matrix.cpp`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/tests/key_matrix.cpp), unchanged `tests/stage4a_ipc.cpp` retention assertions on `fusion-host-*.log`, and zero test-only targets shipped in the package ([`tools/package/package-guard.ps1`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/tools/package/package-guard.ps1)).

### i. Implementation task list and acceptance (later `fusion-windows` PR)

1. Search `fusion-windows` `src/`, `tests/`, and `tools/` for every filename glob or exact-name reader of `fusion-host*`, `fusion-tsf*`, and `*.log` (`host-recovery.ps1`, `host-diagnostics.ps1`, tray `open_log_folder()`, `search-box-burst.ps1`, `tests/stage4a_ipc.cpp`, etc.) and confirm `fusion-summary-tsf-<pid>.log`, `fusion-summary-host-<pid>.log`, their collision-suffixed `-2.log`/`-3.log` siblings, and the `FUSION_TSF_LOG`-derived `fusion-summary-<basename>[.log]` paths match none of them.
2. Expose lock-free `diag::enabled()`, separate `2 MiB` stop-at-cap TIP summary stream (`fusion-summary-tsf-<pid>.log` and collision-suffixed `-2.log`, `-3.log`, ..., consistent `FUSION_TSF_LOG` `fusion-summary-<basename>[.log]` derivation with the same collision suffixing so an existing file is never overwritten, stops appending at `2 MiB` and is never truncated or recreated, no retention pruning), and single-shot `PROCESS exe=<name>` emission on summary-file creation (obtaining and sanitising the image basename once per process with field name `"exe="` and `64`-char bound defined once) in `src/tsf/diag.{hpp,cpp}`.
3. Update `KeyEventId` and `KeyPairing` to **I2** (`lParam` fields + `closed_by_k` + `t_k_time_shifted`, no secondary `GetMessageTime()` distinction), and implement pure `KeyOutcomes`, `window_seq`, and 36-bucket `LatencyHistogram` (with exact `max_us`/`sum_us`/`n`).
4. Gate every diagnostic site and every measurement entry point in `src/tsf/service.cpp` on lock-free `diag::enabled()` (so diagnostics-off runs zero `KeyPairing`, zero `GetMessageTime()` / `key_event_id`, zero QPC, zero histogram/outcome work, zero summary formatting, zero file I/O, and zero locking), and wire QPC timing brackets (`k_rpc` sampled for requests written or possibly written — `WriteOutcome::Written`, `WriteOutcome::Uncertain`, and post-write timeouts — while provably unwritten sends at link-down / `WriteOutcome::NotWritten` increment `k_link_fail` and no-RPC keys increment `k_local_only`) plus summary-stream writes of `KEY_PAIRING`, `KEY_OUTCOMES`, and per-series `KEY_LATENCY` under `if (diag::enabled())`.
5. Add separate `2 MiB` stop-at-cap Host summary survival (`fusion-summary-host-<pid>.log` and collision-suffixed `-2.log`, `-3.log`, ... never overwriting an existing file; stops appending at `2 MiB`, never truncated or recreated) with independent 20-file `fusion-summary-host-*.log` retention (counting suffixed siblings) in `src/host/host_diag.{hpp,cpp}` (leaving `kFilePattern = L"fusion-host-*.log"` and `kRetentionFiles = 5` untouched) and diagnostics-only `HOST_LATENCY` + `HOST_INVOKE_SLOW` (`>= 50 ms`) inside [`HostServer::Connection::handle_send`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/host/host_server.cpp#L1149-L1155) under `FUSION_HOST_DIAGNOSTICS=1` (no `fcitx/backend.cpp` change, no `LastWriteTime` polling).
6. Extend `tests/diag_policy.cpp` (default-off writes no `PROCESS`; opt-in writes exact one `PROCESS exe=<name>`; `exe=` never contains `\`, `/`, spaces, or `=`; over-long/unsafe names sanitised and truncated; forbidden markers still redact; `"exe="` itself accepted and cannot carry text; detail-overflow isolation; collision suffixing `-2.log`/`-3.log` never overwrites an existing summary file; stop-at-cap preserves opening `PROCESS` and earlier lines without truncation or recreate; Host summary collision suffixing, 20-file retention including suffixed files, stop-at-cap, and policy) and the summary-writer / `service.cpp` unit tests (`tests/key_pairing.cpp` / summary-writer test: exact-one `PROCESS` creation emission, basename/sanitisation/truncation edge cases, `I2` identity, `window_seq`, histogram bucket edges, no `vk`/`scan`/`0x`, `WriteOutcome::Written` / `Uncertain` / post-write timeout sampling `k_rpc`, link-down / `WriteOutcome::NotWritten` incrementing `k_link_fail` without `k_rpc`, no-RPC keys incrementing `k_local_only`, plus diagnostics-off skipping `KeyPairing`/`GetMessageTime()`), keeping `tests/stage4a_ipc.cpp`'s `kRetentionFiles = 5` assertions intact, plus an unpackaged microbenchmark reporting diagnostics-off cost per key in **ns** alongside diagnostics-on overhead.
7. **Acceptance criteria:**
   - All CTest suites pass (`key_pairing_counters`, `diag_default_off`, `diag_optin_redacted`, `stage4a_ipc`, `key_matrix_known_cases`, etc.) and the full `tools/test/` runner passes with zero non-passing items.
   - Full `key_matrix` output is **byte-identical** against `8bf4395` (`v0.4.2`).
   - `package-guard` and manifest checks confirm zero test-only binaries/code in the staged package.
   - Produce and install an **exact-head test EXE** built directly from the merged implementation commit for the owner live-app run.
8. **Controller documentation follow-up (later record PR, when the tooling ships):** update `docs/windows-daily-use.md` to state explicitly that opted-in diagnostic summary files (`fusion-summary-tsf-*.log`, i.e. `<pid>.log` and `-<k>.log` siblings) record the application executable names (`PROCESS exe=...`).

### j. Owner decisions (2026-12-20 to 2026-12-22)

**Decided (2026-12-20):**

1. **Key identity rule:** **Candidate I2** (`lParam` scan + extended + prev_down + transition_up + arrival order, plus the `t_k_time_shifted` counter). **No secondary `GetMessageTime()` distinction.**
2. **Host-side timing:** Add diagnostics-only timing in `HostServer::Connection::handle_send` (`HOST_LATENCY` histogram and `HOST_INVOKE_SLOW` at `>= 50 ms`) under `FUSION_HOST_DIAGNOSTICS`. **Do not add filesystem polling in `FusionHost`.** Autosave is identified from periodic (`~30 min` of Host uptime) clustering of `HOST_INVOKE_SLOW` events, confirmed by **one read-only owner check of the learning files' `LastWriteTime` before `FusionHost` exits** (an exit also saves).
3. **Collection scope, sample sizes, and `P99.9` threshold:** **Two parts:**
   - **(a) Targeted session:** about **`1,000 K` per application** in Notepad, Word, Notepad++, and Chrome (**Chrome only if installed**, covering the address bar and one rich-text web editor), exercising all key shapes in [§5 f](#f-owner-procedure-step-by-step); answers pairing and loss per app with **`P99` as the reliable tail**.
   - **(b) Normal use:** **2–3 days of normal use** with both diagnostics on in the applications the owner actually uses, accumulating larger sample counts and naturally crossing many autosaves (no dedicated timed autosave session). **`P99.9` is reported only for applications reaching `>= 3,000 K`; otherwise it is marked `indicative`.**
4. **Timeout sizing rule:** **Deferred until data returns.** After collection, the reviewer presents the concrete `kLinkTimeout` / `kRequestTimeout` values each of **T1–T4** gives and the owner chooses; keeping today's **`200 ms` / `2000 ms` (`T1`)** remains a valid outcome.
5. **Summary-file cap, naming, and retention:** Each summary file has its own **`2 MiB` cap**, separate from the detail log's `2 MiB`, and uses non-colliding `.log` names (`fusion-summary-tsf-<pid>.log`, `fusion-summary-host-<pid>.log`, and `fusion-summary-<basename>[.log]` under `FUSION_TSF_LOG`, with numeric `-2.log`, `-3.log`, ... suffixes on collision per Decision 9). When either summary file reaches `2 MiB`, it stops appending (Decision 8). Host summary files use their own pattern (`fusion-summary-host-*.log`, counting suffixed files) and their own retention keeping the **20 most recent** files, independent of the detail logs' `kRetentionFiles = 5`. TIP summary files follow the TIP detail logs (no retention pruning today; one file per process). Summary files exist only while diagnostics are opted in; the owner deletes them after the measurement.

**Decided (2026-12-21):**

6. **Application identity in TIP summary files (option B):**
   - TIP writes **exactly one** `PROCESS` line (`PROCESS exe=<name>`) when `fusion-summary-tsf-<pid>.log` (or collision-suffixed `-<k>.log` / `FUSION_TSF_LOG`-derived summary file) is created, carrying only the executable's base file name (e.g. `exe=notepad++.exe`) obtained from the process's own image (`GetModuleFileNameW(nullptr)` or equivalent) with the directory stripped — no path, no window title, no command line, no document name, and no user name.
   - Written only when `FUSION_TSF_DIAGNOSTICS` is opted in, only to the TIP summary file, and never to the detail log, Host logs, `recovery.log`, or any always-on file.
   - Bounded (`64` chars) and sanitised (characters outside safe filename set `[A-Za-z0-9._+-]` replaced with `_`; never contains a path separator `\` or `/` or extra field).
   - Stays within [U3 (a)](windows-stage6-plan.md) (opt-in, no key/text content: an executable name is not key or text content) and does not change [D092](DECISIONS.md#d092--windows-host-automatic-orderly-restart-with-a-cap-partial-supersession-of-d084-u7)'s `recovery.log` rule or [§8.7](windows-stage6-plan.md#r69-recovery-design)'s `BACKEND_FENCED` rule. When the tooling ships, the record PR must update `docs/windows-daily-use.md` to state that opted-in diagnostic summary files name the applications.
7. **Diagnostics-off cost (option A):** Each diagnostic site and each measurement entry point checks the cached, lock-free `diag::enabled()` once. When diagnostics are off, no R53 work runs: no `KeyPairing` update, no `GetMessageTime()` call, no QPC call, no histogram or outcome work, no summary formatting, no file I/O, and no locking. The microbenchmark's diagnostics-off mode reports the cost per key in **ns** as the evidence. Option B (a single check across a whole physical key by restructuring all existing detail diagnostics) is not adopted.
8. **Summary stop-at-cap:** When either summary file (`fusion-summary-tsf-<pid>.log` / `FUSION_TSF_LOG`-derived summary file or `fusion-summary-host-<pid>.log`, including collision-suffixed siblings) reaches its `2 MiB` cap, it stops appending and is never truncated or recreated, preserving earlier windows and the opening `PROCESS` line; the `§5 g` audit reports any file that reached its cap (`last window_seq`, missing final `DEACTIVATE`).

**Decided (2026-12-22):**

9. **Summary file name collision:** A summary file must never be written into an existing file and never overwrite one. If `fusion-summary-tsf-<pid>.log` (or the `FUSION_TSF_LOG`-derived name, or `fusion-summary-host-<pid>.log`) already exists when a process opens its summary stream (for example after PID reuse during a multi-day run), the process uses the first free name with a numeric suffix before `.log`: `fusion-summary-tsf-<pid>-2.log`, `-3.log`, and so on (same for the derived and Host names). Each file still starts with exactly one `PROCESS` line (TIP) and holds one process only. The suffixed names still match `fusion-summary-tsf-*.log` / `fusion-summary-host-*.log` and none of the existing globs; the Host's 20-file retention counts them. `§5 g` groups by file, not by `pid` alone, and reports suffixed files. *(Reason: keeping an existing file left a later process with no summary at all, a silent loss the summary streams exist to prevent.)*
10. **`k_rpc` samples requests written or possibly written to the pipe:** `k_rpc` samples requests written or possibly written to the pipe: [`WriteOutcome::Written`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/ipc/pipe_client.hpp#L26-L31), `WriteOutcome::Uncertain` (bytes possibly accepted), and a post-write response timeout ([`ipc_backend.cpp#L186-L216`](https://github.com/choicky/fusion-windows/blob/8bf4395344bf60f6aaf7ae86d1753dab13a98d06/src/ipc/ipc_backend.cpp#L186-L216)) all remain `k_rpc` samples, because such a request may have reached the Host and its time is real. A provably unwritten request (link down at send, or `WriteOutcome::NotWritten`) is excluded from `k_rpc` and counted in `k_link_fail`, the link-failure counter. `k_local_only` counts only keys that needed no RPC at all ([§5 e](#e-r54-refused-bind-key-loss)).

---

<a id="r53-results"></a>

## 6. R53 results and decision (2026-12-24)

Collected on the owner's 5700X from 2026-12-22 to 2026-12-24 on `0.4.2+91fd1b7`: a targeted typing session, then daily
use. The raw logs name the owner's applications, so they are not committed.

**Completeness.** 102 summary files. None reached the 2 MiB cap or carried a collision suffix, no `window_seq` is
missing, and the `k_total` samples equal the `KEY_PAIRING` `k` total (26,273). One Host ran for about 32 hours without a
restart.

### Pairing and outcomes

| Application | `t` | `t_true` | `k` | `t_true_without_k` | `t_repeated` | `k_without_t` |
|---|---:|---:|---:|---:|---:|---:|
| Firefox | 13,782 | 11,196 | 11,196 | 0 | 315 | 0 |
| Word | 9,752 | 4,421 | 5,600 | 0 | 1,338 | 1,179 |
| WeChat | 6,160 | 4,800 | 4,800 | 0 | 450 | 0 |
| Notepad++ | 1,373 | 1,225 | 1,225 | 0 | 9 | 0 |
| Notepad | 0 | 0 | 1,367 | 0 | 0 | 1,367 |
| Windows Terminal | 0 | 0 | 1,400 | 0 | 0 | 1,400 |
| Other | 847 | 654 | 685 | 0 | 62 | 31 |
| **All** | **31,914** | **22,296** | **26,273** | **0** | **2,174** | **3,977** |

`t_true_k_fail_open`, `bind_refused`, `k_link_fail` and `async_effects` are all 0. `k_rpc` is 24,765 and `k_local_only`
is 1,508. `t_repeated` may include auto-repeat of a held key, whose identity does not change.

### Latency (ms)

Percentiles are interpolated inside each bucket ([§5 g](#g-analysis-and-outputs)). P99.9 is indicative below 3,000 samples.

| Application (`k_total`) | n | Mean | P50 | P95 | P99 | P99.9 | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| Firefox | 11,196 | 9.2 | 7.7 | 22.8 | 29.3 | 39.6 | 436.6 |
| Word | 5,600 | 10.7 | 10.6 | 26.7 | 35.4 | 47.4 | 721.0 |
| WeChat | 4,800 | 8.7 | 6.9 | 23.1 | 29.5 | 39.1 | 54.0 |
| Notepad | 1,367 | 12.3 | 10.6 | 26.2 | 40.5 | indicative 96.3 | 871.2 |
| Notepad++ | 1,225 | 9.3 | 8.4 | 21.1 | 28.7 | indicative 35.9 | 38.5 |
| Windows Terminal | 1,400 | 0.3 | 0.2 | 0.4 | 6.0 | indicative 19.6 | 29.2 |

| Series, all applications | n | Mean | P50 | P95 | P99 | P99.9 | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| `t` | 31,914 | 0.09 | 0.07 | 0.19 | 0.39 | 1.67 | 97.7 |
| `k_total` | 26,273 | 9.1 | 7.9 | 23.8 | 29.9 | 45.7 | 871.2 |
| `k_link` | 26,273 | 0.00 | <0.1 | <0.1 | <0.1 | <0.1 | 1.1 |
| `k_rpc` | 24,765 | 5.8 | 4.6 | 18.4 | 25.4 | 35.4 | 854.5 |
| `k_local` | 26,273 | 3.6 | 3.1 | 8.9 | 17.4 | 28.2 | 704.6 |
| `host_invoke` | 25,601 | 5.7 | 4.4 | 18.3 | 25.2 | 37.3 | 854.3 |

- **Slow keys.** Four keys took longer than 100 ms. Three waited for the Host (291, 427 and 855 ms) within about a minute
  of its first request. The fourth spent 705 ms on the TIP side in Word's first window.
- **Autosave.** Both learning files were written at 18:40:37 on 2026-12-24 while the Host was still running, which
  confirms that periodic saving works. That write came after the logs were collected. The eleven Host requests of
  50 ms or more show no 30-minute pattern.
- **Observed, no action.** Word's `k_total` exceeded 30 ms on 2.2 % of keys on 2026-12-24, against 0.5 % the day before.
  Firefox's mean `k_local` rose from about 3 ms to 4 ms over the same process lifetime. Neither has a known cause.
- **Not measured.** Chrome and VS Code. The counters also cannot see a key that an application never received.
- **Owner report.** No stutter, lost key or missing response from the afternoon of 2026-12-23 to the evening of 2026-12-24.

### Decision 1: timeouts stay as they are (T1)

`kLinkTimeout` stays 200 ms and `kRequestTimeout` stays 2000 ms.

| Rule | Value on this data | Why not |
|---|---|---|
| **T1 (chosen)** | 200 / 2000 ms | Slowest link 1.1 ms, slowest request 855 ms |
| T2 | request about 1710 ms (2 × max); 3–5 × P99.9 gives about 110–180 ms | The first changes little. The second would have cut off three real keys |
| T3 | request 1000 or 500 ms | 1000 leaves 145 ms of headroom, 500 would have cut off one key |
| T4 | shorter link only | No link came near the limit, so typing gains nothing |

A shorter request limit does not speed up typing. It only fences a slow but healthy Host earlier.

### Decision 2: keep the current key rules

- **(B) is not needed now.** The keys lost while idle are fixed ([R53 and R71](windows-stage6-plan.md#r53)). What remains
  occurs only while composing.
- **What the data says about (B).** No claimed T went without its K in 22,296 cases, which favours it. But Notepad and
  Windows Terminal never call T, and 21 % of Word's K calls came without one, so (B) would have to keep a second path for
  K without T. It fails the `k_without_t == 0` test in [§5 g](#g-analysis-and-outputs).
- **(C) is not needed either.** It would still predict the engine from outside.
- **No further narrowing.** The owner compared Fusion with the WeChat IME on 2026-12-24 while composing `nihk`.
  `Shift+Home` in Notepad++ committed the letters in both, and `F5` in a Firefox text field did not reload the page in
  either. Handing these keys to the application could reload a page and lose typed text. `Insert` and the other
  `Shift` + navigation keys were not compared.

**(B) stays the long-term alternative.** Reopen it when either happens:

1. a new class of lost key appears;
2. the owner needs a Fcitx hotkey that a local rule blocks.

Start then with only the keys the local rule cannot decide, as Qingjian does for digits
([survey](windows-key-decision-survey.md)), instead of sending every key in T.
