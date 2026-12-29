# Accepted Decisions

This file records durable accepted product/architecture decisions and concise
supersession boundaries. Detailed experiment transcripts, benchmark tables,
CI logs, device checklists, and release execution evidence remain in the
referenced evidence documents or Git history. Historical decisions are retained
when their rationale or supersession remains useful; a superseded clause is
not current authority.

### Related decisions

- **Punctuation:** [D098](#d098) governs paired marks. [D051](#d051--paired-punctuation) is the superseded experiment. [D061 / D066](#d061--d066--punctuation-and-rc-supersession) records the reversal of the first-release pin decision.
- **Windows architecture:** [D072](#d072--windows-boundary) establishes the architecture authority. [D082](#d082--advanced-windows-native-architecture--faithful-fcitx5-port) scopes the semantic-authority change. [D083](#d083--stage-4-closure-and-onpopcontext-scope) scopes the popped-context lifecycle change.
- **Windows settings:** [D085](#d085--windows-next-work-after-the-minimal-tray-official-settings-ui-then-the-exe-installer-partial-supersession-of-u1s-selection-method-and-of-the-broad-settings-ui-exclusion) governs order, installer form and user data. [D086](#d086--scoped-windows-settings-executable-licence-and-upstream-integration) governs the upstream-derived executable's licence. [D087](#d087--windows-settings-ui-fusion-owned-c--winui-3-presentation-supersedes-d085s-presentation-clause-only) governs presentation. [D088](#d088--windows-candidate-presentation-configuration-narrow-supersession-of-d085d087s-no-additional-configuration-store-for-presentation-only) governs the candidate-layout storage exception. [D093](#d093) covers candidate appearance and the Settings gear. [D094](#d094) governs the input indicator and TIP registration cleanup. [D095](#d095) is the licensing authority for the Fusion-owned Windows code. [D096](#d096) permits the configuration and tray entry for the input state per application. [D097](#d097) covers personal data backup and restore.
- **Windows Host recovery:** [D084](#d084--windows-stage-6-wp7-daily-use-acceptance-u6-open-on-new-window-u7-presentation) decides the U7 presentation. [D092](#d092--windows-host-automatic-orderly-restart-with-a-cap-partial-supersession-of-d084-u7) replaces its no-automatic-restart and no-hang-detection exclusion and is the only automatic Host restarter.

## D001–D021 — project and initial architecture

### D001 — Android first
Android is the first target platform; other platforms are separate tracks.

### D002 — Pinyin/Shuangpin primary input; MoQi auxiliary
Pinyin and Shuangpin remain primary input. MoQi is an Auxiliary Filter, not a
decoder or replacement input engine.

### D003 — MoQi interaction
MoQi uses the bounded on-demand per-character/word interaction: filter,
partial-select, preserve composition, continue typing, and permit another
filter pass. It must not force whole-string commit.

### D004 — shared Auxiliary Filter infrastructure
Reuse and minimally generalize the upstream Stroke Filter infrastructure.

### D005 — trigger/implementation separation
The Auxiliary Filter trigger enters the configured implementation. It is not
hard-bound to Stroke or MoQi and no general plugin framework is introduced.

### D006 — MoQi target semantics
MoQi filters the target character after the current selection frontier. It does
not inherit Stroke’s arbitrary-character-in-phrase predicate.

### D007 — LibIME boundary
Reuse LibIME partial-selection and composition APIs. LibIME remains unmodified
unless a new, concrete source/API conflict is accepted.

### D008 — fixed MoQi table
The product table is `gaboolic/moqima-tables@6d8ba8f1c57466f358e682baefe11bbd0fe389ab`,
file `moqima_gb18030.txt`, MIT. The pin, digest, and configure-time packaging
are the single source for the product table.

### D009 — Rime reference
Rime is a reference/alternative, not a hard dependency.

### D010 — Android generic configuration
Reuse the existing generic Fcitx configuration UI and descriptor path.

### D011 — data/update separation
Dictionary updates and user-input upload are independent. Enabling an update
does not authorize uploading user input.

### D012 — default Voice trigger
The microphone button is the default Voice trigger.

### D013 — optional Space trigger
Long-press Space may trigger the same Voice Input flow; it does not create a
second pipeline.

### D014–D015 — System ASR boundary
Reuse Android SpeechRecognizer/upstream-compatible work. System
SpeechRecognizer/RecognitionService is one optional ASR backend, not the whole
Voice architecture and not the internal Provider abstraction.

### D016 — Provider independence
Voice flow, ASR backend, and concrete Provider remain separate. Provider changes
must not change the trigger/session contract.

### D017 — ASR and post-processing separation
ASR ends at Raw Transcript. Optional TextPostProcessor is independently
configurable and fully disableable. A concrete processor requires a
separate decision/task. See [ROADMAP](ROADMAP.md#current-state) for the
configured product path and Android PR #15 for closure evidence.

### D018 — auditable Voice data flow
Voice routing, lifecycle, receiving party, fallback, and termination must be
auditable without default transcript/audio/credential/endpoint-content logging.
Content-level transcript logging requires a separate explicit privacy decision.

### D019–D021 — repository and scope boundaries
Fusion is the controller repository; upstream forks remain separate. Do not
choose a repository-wide license prematurely. Prefer minimal, reviewable
changes and existing upstream infrastructure over parallel abstractions.

## D022–D040 — productization decisions

### D022 — batched validation
Validation is staged after source/diff review and uses the applicable local,
CI, device, and service route; a lower gate never substitutes for a higher one.

### D023 — configuration persistence
Auxiliary Filter persistence follows the upstream path; unit tests need not
claim filesystem persistence they cannot exercise.

### D024 — MoQi Android packaging
The addon retrieves the fixed table at configure time and installs it through
the config component; Android requires no MoQi-specific product source change.

### D025 — historical MoQi release identity
The old `.moqi` package/signing line is historical and separate from Fusion
Enhanced. It is not the current signer or migration path.

### D026 — no single OEM System ASR dependency
System RecognitionService cannot be the only usable Voice path.

### D027 — Architecture A VoiceBackend
Voice uses an internal VoiceBackend boundary:
SystemAsrBackend → SpeechRecognizer/RecognitionService, and DirectAsrBackend →
Fcitx-owned AudioRecord → configured Local/Managed/Self-hosted Provider.
This is not a public plugin framework.

### D028 — Provider categories and scope
The logical categories are System, Local, Managed Cloud, and Self-hosted.
Provider-specific implementations are acceptable; no generic protocol/plugin
framework is required. Current Managed Cloud scope is Doubao, Alibaba/Qwen, and
Tencent.

### D029 — Provider-specific settings
Provider credentials/configuration are independent, securely stored, and never
cross-reused. Local models are separately managed from the Local runtime.
Maintainer credentials never enter source, CI, APK, or release artifacts.

### D030 — Voice visibility
Voice trigger visibility follows configured-backend semantics and availability,
not a hardcoded System-ASR assumption.

### D031 — shared Voice panel
Mic and Space sessions use shared lifecycle/panel semantics; Direct capture may
provide a real level visualization, while System uses a non-PCM indicator.

### D032 — historical Local A/B study
The first A/B Local comparison was a bounded research/device study with external
models. Its evidence remains historical and does not select the current model
set.

### D033 — four Provider categories
All Providers use the same Voice flow. Self-hosted does not create a separate
pipeline. Historical checkpoint claims that Qwen/Tencent real-device work was
pending are superseded by later owner acceptance; Self-hosted device testing is
DEFERRED/non-blocking.

### D034 — selection and first recommendation
Users configure/enable concrete services; “current service” selects one. First
recommendation is one-time and Local-first, then disclosed/authorized System,
then configuration guidance. It never silently selects a cloud/self-hosted
service or rewrites the user’s selection.
Disabling the current service must prompt for a new choice rather than silently
selecting another cloud service; System authorization and disclosure remain
required before use. The durable selection/recommendation contract is also in
REQUIREMENTS.md §9.1–9.2.

### D035 — bounded runtime fallback
Only a selected external/network ASR may fall back on early technical/service
failure before usable session establishment. The target is one eligible,
installed, enabled, runtime-ready production Local ASR. System is never an
automatic target; there is no external-to-external chaining, quality-triggered
fallback, post-establishment migration, or PCM replay. `onStarted` is not
session establishment. The core early-failure path is DEVICE VERIFIED /
COMPLETE; edge/race permutations are not a reopened core gate.
User stop/cancel ends the session without fallback; Local/System failures do
not chain; no external-to-external, Local-to-cloud, or any-to-System fallback
is permitted. The detailed trigger, privacy, and session boundary contract is
in REQUIREMENTS.md §9.3.

### D036–D038 — Local model selection
The old A/B checkpoint remains historical. Current product models and order are
fixed by D050. Each Local model is an independently enabled/selectable service;
installed, enabled, current, production, recommendation eligibility, and
runtime readiness remain separate dimensions.

### D039–D040 — dictionary distribution
Dictionary distribution uses fixed, reproducible, license-reviewed candidates
and preserves the required license/provenance boundaries. D080 closes the
productized Dictionary Manager update path.

## D045–D055 — retained boundaries and Voice architecture

### D045 — current Local recommendation
The current Local model set and recommendation semantics are governed by D050;
the old Zipformer research collection is not restored.

### D046–D049 — UI boundaries
Toolbar configuration is canonical state projected by the UI; runtime width does
not rewrite it. Voice Settings is presentation/navigation and does not change
Provider, dictionary, or lifecycle semantics. Toolbar/Voice Settings device
regression and defect closure are COMPLETE.

### D050 — current Local ASR release line
Current production/recommendation-eligible Local order is:
X-ASR offline INT8 → X-ASR 960 ms streaming INT8 → FunASR Nano.
See [D099](#d099) for the additional manual choice.
Models are downloaded from fixed upstream sources on demand; weights are not
bundled, mirrored, or project-hosted. Core release-device lifecycle and
abnormal/error Model Manager paths are COMPLETE / DEVICE VERIFIED. Fixed-
upstream download/distribution approval is distinct from independent
provenance, license, and NOTICE evidence: the latter remains itemized and
incomplete where `docs/THIRD_PARTY_LICENSES.md` says so. This evidence debt is
not a blanket download or release blocker.

### D051 — paired punctuation
**Superseded by [D098](#d098) on 2026-12-27.** The experiment added a second
column to the key table for some keys. It could not cover marks on two keys,
keys with several marks, or the Android symbol panel.

[D066](#d061--d066--punctuation-and-rc-supersession) excluded the experiment
from the first release. D098 removes the two-line shared-engine mapping that
shipped later.

### D052–D053 — MoQi downstream boundary
MoQi remains downstream-only. Upstream contribution work is closed/non-blocking;
the product table and Auxiliary Filter semantics remain.

### D054 — Fusion Enhanced identity
The current Fusion Enhanced application identity is distinct from historical
MoQi identity and does not perform old-install migration.

### D055 — top-level Voice providers
External Android Voice Input, System ASR, Local, Managed Cloud, and Self-hosted
are top-level provider choices with the existing ownership/selection semantics.

## D056–D068 — release and authority closure

### D056 — Local release JNI closure
The sherpa-onnx R8/JNI runtime issue was fixed with the accepted package keep
boundary and closed by release/minified three-engine device verification.

### D057 — System ASR diagnostics
System ASR runtime failure must be visible/diagnosable within the accepted
SpeechRecognizer boundary. Do not add ROM-specific service selection or rewrite
system settings.

### D058 — release signing identity
Fusion Enhanced has its own permanent release signing identity, separate from
historical MoQi and debug identities. The canonical public certificate
fingerprint is `A5:15:B7:4A:C4:C3:84:51:54:E1:7C:AD:D1:3D:02:75:BE:70:01:DD:CF:2B:97:2A:4F:2F:06:1A:FD:26:89:0C`;
all `.fusionenhanced` release artifacts must verify against it or stop. Private
keys, passwords, and secret material never enter Git, `/tmp`, logs, or chat;
`.moqi` and `.fusionenhanced` identities remain permanently separate.
The storage location and the conditions for use are recorded in `AGENTS.md`,
in the signing rules. The owner confirmed a separate backup of the signing
directory on 2026-12-26. Losing every copy would end in-place upgrades.

### D059 — Local distribution four-rights closure
For tinyasr and Silero VAD see [D099](#d099).
Bundle, mirror/re-host, fixed-upstream in-app download, and manual import are
separate rights. The fixed-upstream download path is approved; project
mirroring/bundling is not. `licenseAuditComplete` is disclosure state, not a
download gate. Independent license/provenance/NOTICE evidence remains an
honest, per-model evidence status and is not converted into an audit PASS by
download approval or used as a blanket release blocker. Reopen only when:
(1) a model artifact, revision, URL, or SHA-256 changes; (2) an upstream
license or authorization changes or is clarified; (3) the download host is no
longer the author/original host; (4) the project starts mirroring or
re-hosting weights; (5) the project bundles weights in the APK; or (6)
concrete legal evidence contradicts this record. These conditions are
exhaustive for reopening the A/B/C distribution record; per-model evidence
remains in `docs/THIRD_PARTY_LICENSES.md`.

### D060 — stable baseline and authority
`docs/first-release-baseline.md` is the frozen D068 first-release matrix and
historical release authority. Other documents must not rewrite its rows with
post-D068 status; current post-release state and next work belong in
`docs/ROADMAP.md` and later accepted decisions.

### D061 / D066 — punctuation and RC supersession
**D061 (2026-10-05) — superseded by D066.** D061 accepted the expanded
46-line punctuation table in pin `9b3448e6` for the first release, with
bounded runtime regression checks as validation debt.

**D066 (2026-10-05) — accepted first-release correction.** D062's two failed
RC.1 checks exposed inclusion of an experiment outside first-release scope.
The owner excluded D051, rejected RC.1 and required a new RC.2 artifact and
SHA-256 for acceptance. The corrected pin `47401b04` restored the 41-line
upstream table byte-for-byte while preserving MoQi. See the
[frozen baseline](first-release-baseline.md) §6
for the pin evidence and D068 for exact promotion of RC.2.

### D063–D064 — signed RC and debug identity
Signed RC production uses the existing signing route or its CI fallback, puts
one SHA-256-recorded artifact in a draft release, and promotes that exact
artifact only after the applicable device gate; publishing must not rebuild
it. The D058 certificate is a hard gate. Never expose or copy private signing
material, passwords, or GitHub secrets. Debug identity is separate from
release identity and is shared by local/CI Debug/Test builds; do not mix
identities or rebuild a tested release artifact. Reopen D063 only for a
signing identity/material change, a second/bypass signing path, CI secret or
permission changes, a regression invalidating the accepted artifact, a change
to draft exact-artifact promotion, an owner-approved release-policy change, or
a changed frozen baseline premise. Ordinary inability to access local signing
credentials is not a reopen condition.
The accepted Debug identity is the permanent Fusion Enhanced Debug/Test
identity (certificate SHA-256
`DC:49:71:82:C5:48:66:34:FD:68:E5:71:B8:78:A3:3E:CE:A6:8B:DA:D2:05:C3:D6:1A:ED:09:B9:83:92:A5:6A`),
shared by local and CI Debug/Test builds and never used for Release/Signed RC.

**Release-specific owner authorization (2026-10-25).** The owner authorized
publishing `v0.1.3-fusion.14` from the existing draft without waiting for
device acceptance. The published asset is the same locally built, D058-signed
APK (SHA-256 `878c2930…`); publication did not rebuild, re-sign or regenerate
it through CI. Device acceptance status is tracked in [ROADMAP](ROADMAP.md#current-state) and
[the acceptance record](asr-productization-acceptance.md). This is a one-release
exception: the exact-artifact promotion rule and the device gate remain in
force for later releases.

### D068 — first release
RC.2 was exactly promoted and the first Fusion Enhanced release was published.
Release evidence is historical; post-release development state is tracked by
[ROADMAP](ROADMAP.md).

## D069–D080 — Mixed Input, governance, lexicon, and latest release

### D069–D071 — Mixed Input foundations
Preserve the accepted bounded mixed-input architecture: Chinese and English
hypotheses share one bounded search, while sourcing, lexicon, learning, and
resource ownership remain separate. Preserve raw/output alignment, selection
frontier, partial selection, canonical/literal coexistence, and the rule that
uncalibrated heterogeneous raw scores are not directly compared. Auxiliary
Filter remains downstream of primary candidate generation. These decisions
are not licenses to revive superseded Architecture A' or old ranking
experiments; the normative architecture contract is in REQUIREMENTS.md §2.1.

**Partially superseded by D091:** the canonical/literal coexistence clause now
covers only words the user typed in full (an Exact/Canonical hit); a Completion
does not mirror its lowercase literal. The rest of this decision stands.

### D072 — Windows boundary
Accepted on 2026-10-07. Windows Fusion is a separate product/research track.
[Windows architecture](windows-architecture.md) is its normative authority
and supersedes the research snapshot. D082 narrows the provisional backend
and independent Windows semantic-authority wording, including the associated
key-admission direction. D083 resolves only the popped member of the §9
context-stack scope. The other D072 Windows mechanisms and remaining open
boundaries continue under the architecture authority, subject to later
explicit decisions.

### D073–D075 — M2+/r4 closure
D073’s M3-B proposal was not accepted. D074 preserves the mixed-input contract
and explicitly supersedes A' as product architecture. D075 accepts M2+/r4 as
the current Mixed Input architecture baseline; A' is historical/reference,
architecture competition is CLOSED, and no r5/r6 or new held-out competition is
planned. The validated r4 implementation uses `ENG_STATE=reset`; that is not
a permanent architecture invariant. Preserve a centralized English transition
strategy, Pinyin/Shuangpin support, the LibIME-unmodified principle, and the
bounded-search/alignment/selection contract in REQUIREMENTS.md §2.1. M3-B and
cross-English LM-state preservation remain deferred research, not
productization blockers. Phase 11 productization and merged Android
integration are VERIFIED / COMPLETE. Reopen only on concrete conflicting
source/API/device/CI/release evidence or applicable accepted Decision
conditions; more testing alone is not a reopen trigger.

### D076 — branch governance
Canonical branches, PR/review flow, gitlink reachability, and deletion
preconditions are governed by `docs/branch-policy.md`.

### D077 — versioning
Fusion versions use the canonical upstream-version + `-fusion.N` policy, the
sole primary authority for version/tag semantics; `docs/branch-policy.md` §9
points to it. Preserve the complete upstream release version. The upstream
component may advance only after that upstream baseline passes the branch
policy integration/validation flow and enters permanent `fusion` trunk; an
upstream release alone does not change the Fusion baseline. Fusion revisions
increase monotonically within one upstream baseline and reset to 1 only when
the accepted upstream baseline changes. Release tags are
`v<complete-upstream-version>-fusion.<N>` with optional `-rc.K` after the
Fusion revision; do not invent alpha/beta syntax without a future accepted
decision. Android `versionCode` is independent and strictly monotonic across
installable Fusion releases. Historical tags and release records are never
rewritten. Reopen only for an unforeseen version representation ambiguity or
a real release-infrastructure conflict, resolved by a new Accepted Decision.

### D078–D079 — English lexicon
The current English Core uses one bundled system lexicon generated from the
D079 Ice/Frost/curated replacement; Android Spell remains separate and is not
merged into Fusion’s mixed-input lexicon. Do not restore the retired SCOWL
comparison, a second runtime lexicon, external raw frequency/ranking metadata,
or an uncalibrated ranking dimension. Preserve the M2+/r4 bounded-search,
sourcing/ownership, and OOV boundaries in REQUIREMENTS.md §2.1. Any future
downloadable/updatable English resource must carry a runtime/scoring
compatibility generation and pass the corresponding mixed-input regression
gate; this is not current implementation authorization. The D079 curated
replacement supersedes only D078’s SCOWL-source wording; the remaining D078
architecture and forward-compatibility rules remain valid.

### D080 — v0.1.3-fusion.7 and Dictionary Manager closure
The v0.1.3-fusion.7 exact-artifact release, addons pin advancement, and
productized Dictionary Manager Phase 5D are recorded as COMPLETE / historical
release facts. Do not treat the old Phase 5D forward pointer or release
execution transcript as current NEXT.

### D081 — Bounded ASR capture-duration policy
Auto-stop (endpointing) remains the normal Microphone-session termination;
the watchdog endpointing values recorded in `docs/voice-closure-checkpoint.md`
are unchanged. Independently of endpointing, every Fcitx-owned Direct PCM
capture path keeps a mandatory hard safety ceiling: it is the only bound on
sessions that never auto-stop, such as a held Space gesture. The
common Direct ceiling is 180 s where no lower applicable bound exists, and the
effective bound is `min(common ceiling, applicable model/engine/protocol lower
limit)`. Lower limits honored here: the FunASR Nano current pin gets a
temporary 30 s protective ceiling (dual-device empty finals at ~34–39 s for
that pinned export; revisiting it is a re-pin decision, not a policy change);
selecting the Tencent Hy-ASR-3.0-preview engine honors its documented 60 s
per-session limit; OpenAI-compatible whole-file self-hosted capture stays at
60 s because its post-stop upload/transcription timeout is premised on at most
60 s of audio. Ceiling expiry finalizes the session exactly like a user stop
and releases the microphone: it is not a cancel, not an error, and never
triggers D035 fallback. System ASR remains service-controlled and gains no
Fcitx duration timer. A longer ceiling is a safety bound, not a claim that
recognition quality at 180 s is device-verified.

X-ASR offline INT8 keeps the 180 s ceiling. Its pinned export fails above
about 40 s, so Android decodes segments of at most 35 s and returns one
final result. The owner observed long-speech failures on a phone without a
measured threshold. The threshold and successful segmented runs come from
x86_64 host tests. The owner reported on 2026-12-29 that the phone checklist
passed, covering offline sessions of about 60 and 120 s, joins and
cancellation. No durations or logs were recorded. Released in Android
v0.1.3-fusion.23. Streaming beyond the former 60 s bound still awaits device
validation.

## D082 — Windows-native architecture carrying a faithful Fcitx5 port (scoped supersession of one implementation direction)

### D082 — Advanced Windows-native architecture + faithful Fcitx5 port
The Windows line pursues both an advanced, reliable, Windows-native input-method
architecture and a faithful Windows port of Fcitx5; the two are complementary.

**Fcitx WHAT.** Fcitx5 framework/engines (with chinese-addons and LibIME) are
the default semantic authority for mature ordinary IME behavior: Pinyin/
Shuangpin, engine key-event handling, consume/forward semantics, punctuation,
QuickPhrase, composition, candidate generation/selection/partial selection,
commit/preedit behavior and ordering, frontend callbacks/InputContext contract,
and user learning. Mature Fcitx functionality, semantics, frontend contracts,
event behavior and implementation mechanisms are preserved and reused by
default and are not changed merely to fit a Windows-specific abstraction.

**Windows HOW.** Windows owns the platform adaptation and reliability TSF
requires: TSF hard policy and ownership disposition, context/document
identity, DLL/Host isolation and transport, causal ordering/barriers,
generation fencing, lawful EditSession materialization, recovery, bounded
ledger/reliability mechanisms, Host/link health, observability, and
candidate/preedit/UI projection. These mechanisms may be sophisticated and
robust; they exist to carry Fcitx faithfully and reliably on Windows, not to
become an independent input-method semantic authority.

**Evidence threshold.** A mature Fcitx behavior or implementation mechanism is
changed only when concrete evidence establishes at least one of: a correctness
defect; a serious portability defect; a major product-relevant defect; a
genuine Windows/TSF incompatibility that cannot be solved faithfully in the
Windows adaptation layer; or an existing Fcitx API/frontend boundary that is
demonstrably insufficient for a required TSF capability. "The Windows
implementation would be easier if Fcitx behaved differently" is not
sufficient. Such changes stay minimal and scoped to the evidenced defect.

**Scoped supersession.** Superseded only to that extent: (1) the Stage 3C
working direction of first expanding an independent Windows key-admission/
ownership semantic model and then adapting or selectively exposing Fcitx
behavior through it — a Windows-side classifier must not keep an input from
Fcitx merely because Windows predicts the engine's behavior, absent a proven
TSF constraint requiring pre-admission; (2) D072 wording that frames
Fcitx5/chinese-addons/LibIME as a provisional v0.x reference backend or the
Host as an independent semantic authority — the Host hosts Fcitx semantics, and
replacing or departing from Fcitx requires this Decision's evidence threshold
(D072 §15 Exit Gate signals are such evidence candidates). D072 otherwise
remains accepted: thin TSF DLL/out-of-process Host separation, A′ ordering,
drain-before-PASS, watermarks, EVENT/STATE/EFFECT, ownership/terminal
disposition, ledgers, fencing, recovery, observability and the SendInput-replay
prohibition are valid Windows HOW mechanisms, not invalidated for being
Windows-specific.

**Stage 3C framing and closure.** Historical pre-Stage-3C evidence that the
Windows path could keep ordinary keys such as comma from reaching Fcitx,
because Windows predicted semantic ownership first, remains valid as history.
One Fcitx key dispatch may legitimately produce an ordered sequence (e.g.
`CommitText("你好")`, `SetPreedit("")`, `CommitText("，")`); the Windows port
preserves that semantics and order unless a real TSF constraint proves a
specific adaptation necessary. The merged Stage 3C result (fusion-windows PR #7) supports D082. The faithful
frontend carries ordered callbacks as separate ordered records/settlements.
The earlier proposals to merge consumed + CommitText into one Effect, require
one semantic Effect per physical key, fold callbacks into the envelope or
introduce a FcitxTransaction abstraction remain rejected. See
[Windows architecture](windows-architecture.md) §1–§2, §15 and §22–§25 for
normative wording and [ROADMAP Phase 8](ROADMAP.md#phase-8--additional-platforms)
for closure status and evidence.

## D083 — Windows Stage 4 closure and the popped-context lifecycle boundary (partial supersession of the D072 §9 open scope)

### D083 — Stage 4 closure and OnPopContext scope

Merged fusion-windows PR #8 (Stage 4A), #9 (Stage 4B) and #10 (Stage 4C) close
Windows Stage 4 as recorded in `docs/windows-architecture.md` §22/§25. Stage 4 is
COMPLETE / VERIFIED over the boundary it implemented and validated on the real
product path: a thin client-only TSF DLL plus out-of-process `FusionHost.exe` over
a per-user/per-session Named Pipe, the D072 §13 reconnect ladder with per-context
semantic readiness, Host-incarnation/connection-generation fencing, and the TSF
lifecycle obligation table.

**Accepted lifecycle boundary (the part that was previously OPEN).** The popped
context-stack member is reconciled/torn down on `OnPopContext`: the Fusion semantic
incarnation for that popped context is audited, fenced to explicit terminals,
unbound from the Host, and its entry generation advanced so late edit sessions and
pumps can no longer match. This is **partial** supersession of D072 §9's statement
that which TSF lifecycle events constitute a semantic discontinuity remains OPEN:

- it does **not** mean the whole `ITfDocumentMgr` is destroyed — document-manager
  destruction is the separate `OnUninitDocumentMgr` path;
- it does **not** imply teardown of a different context (an underlying/main context
  returning to the top of the stack);
- a later push or use of an `ITfContext` establishes or binds a Fusion semantic
  incarnation under the current Fusion lifecycle contract and must not resurrect
  stale Host state — the Stage 4B incarnation/connection-generation fence carries
  that barrier;
- lifecycle sub-boundaries not actually resolved by Stage 4 evidence (transitory
  contexts, context reuse/discontinuity, natural destruction while an async request
  is pending, and every application other than Notepad) remain **OPEN / UNFROZEN**.

**Evidence.** Microsoft TSF's context-stack contract (applications and text services
both add and remove stack members through `ITfDocumentMgr::Push`/`Pop`, and a text
service's own modal UI, such as a word list, enters and leaves the stack the same
way — so popping one stack member is neither document destruction nor removal of
the stack); mature TSF precedent such as Mozc establishing per-context private
state on push and removing it on pop, carried here as independently reviewed
rationale rather than first-hand verification by this Decision; and Fusion's own
Stage 4C implementation and product-path evidence, where Notepad pops the context
before `DOCMGR_UNINIT`, every teardown records an explicit `CONTEXT_TEARDOWN`
audit, and closing a document that held an open composition delivers **no**
`OnCompositionTerminated` callback.

**Not superseded, not claimed.** D072's remaining §9 principle stands unchanged
(`focus ≠ semantic incarnation`; focus loss alone neither advances the epoch nor
terminates a composition), as do A′, drain-before-PASS, the consumed-STATE →
EFFECT watermark, EVENT/STATE/EFFECT, the product replay prohibition, and the
thin-DLL/out-of-process Host separation. At Stage 4 closure P0-A, P0-B and
P0-D remained OPEN, including the user-visible disposition of work that a
teardown or a Host crash leaves unresolved. D089 later excepted taskbar
SearchHost from P0-D. This closure claims **no** multi-application out-of-process
re-verification: the real-product-path application evidence is Notepad, Firefox
contributes one incidental reconnect observation only, and Chromium/Edge remain
DEFERRED UNKNOWN (`docs/windows-architecture.md` §7.6/§18); that breadth is
recorded as VALIDATION DEBT for the Stage 6 application gate, not as a Stage 4
mechanism failure. No product code, requirement or runtime behavior changes under
this Decision; current normative wording is in `docs/windows-architecture.md`
(header, §9, §13, §18, §22–§25).

## D084 — Windows Stage 6: WP7 daily-use acceptance, U6 open-on-new-window, U7 presentation

### D084 — WP7 daily use carries WP5/WP6 acceptance
The owner directs Stage 6 to proceed to **WP7 daily use** (2026-10-19). WP5 (failure and recovery) and WP6 (application
compatibility) are accepted through daily use: the owner reports a problem when one occurs, it is assessed and repaired
by impact, and **closing the daily-use period without reported problems is acceptance**. This supersedes the separate
WP5/WP6 acceptance campaigns, deliberate crash/hang injection for stage acceptance, and the mandatory pre-WP8 fault-test
session; none of them is a release blocker. Unexecuted scenarios are never recorded as PASS, and daily use is not
complete until the owner closes it. The Stage 6 plan's §8.2 and §8.3 remain the **analysis reference** for a reported
problem, not a mandatory campaign.

**U6 decided:** a newly opened application window starts with Fusion open, while an explicit Ctrl+Space close remains
effective (before or after the first key) and ordinary focus changes are not overridden. Implementation and validation
status are tracked in the Stage 6 plan (U6 row) and in the fusion-windows PR, not in this decision; the evidence that
motivated it is that the keyboard open/close compartment reads open at activation and closed at the first key of a new
context, and that attributing the change to the application or to Windows is an unconfirmed hypothesis.
[D094](#d094) observes this state without writing the compartments.

**U7 presentation decided:** a persistent tray status, a fault balloon notification, and actions to restart the Host and
open its log directory; no focus stealing, no input content and no repeated per-key notifications. The minimal design is
in `docs/windows-daily-use.md` §5. [D093](#d093) adds the explicit candidate-window Settings trigger. **Partially superseded by [D092](#d092--windows-host-automatic-orderly-restart-with-a-cap-partial-supersession-of-d084-u7) (2026-12-14):** this record
also excluded automatic restart and hang detection; D092 now decides detection and a capped automatic restart of an
alive-but-unhealthy or exited Host. The presentation above still stands. Implementation, validation and package state are
**not** part of this record — they are tracked in the Stage 6 plan's U7 row, `docs/windows-daily-use.md` §5 and the
fusion-windows PR, so a moving implementation head never has to be edited into an accepted decision.

**Not changed:** U2's scheduled-task start mechanism and its no-restart-on-failure task setting, which stays off (D092 makes its own path the only automatic restarter, crash included); U3 (diagnostics off by default,
technical content only); U4 (signing/channel) stayed open. D084 left P0-A/P0-B/P0-D open; D089 later excepted taskbar SearchHost from P0-D. Current normative wording is in
`docs/windows-architecture.md` (§10, §14) and `docs/windows-stage6-plan.md`.

## D085 — Windows next work after the minimal tray: official settings UI, then the EXE installer (partial supersession of U1's selection method and of the broad-settings-UI exclusion)

Decided by the owner on 2026-10-20.

**Order and deliverable.** Close the minimal U7 tray batch, then deliver
the official settings UI, then the installer that packages it. Each
implementation batch requires its own bounded instruction, and this decision
advances no other work ahead of those batches. The installer
deliverable is a single EXE. This decision leaves its framework and U4
signing/channel undecided. See [ROADMAP](ROADMAP.md#current-next) for
implementation and delivery state.

**U1 and settings scope.** The settings UI fronts the same Fcitx configuration
used for file-based selection. D085 supersedes U1's file-only selection method
to permit a UI and lifts the broad-settings exclusion only for the product's
own settings surface. The UI covers what the product exposes; a general
desktop-configuration product stays outside scope.

**Storage and user data.** Use official Fcitx configuration formats and
standard per-user paths (`%APPDATA%\Fcitx5\{config,data}`). Keep engine
and global values in their official sources. U1's prohibition on Fusion
files, switches or registry keys bars an additional configuration store,
subject only to the D088 candidate-layout exception and the [D096](#d096) application-state exception. The prohibition on a
Fusion-specific data location stands. Upgrade preserves user data; uninstall
keeps it unless the user chooses removal.

**Presentation history.** D085 originally preferred adapting upstream
Fcitx5's UI and withheld authorization for a Fusion-written UI. D086 scoped
licence authorization for the bounded upstream-derived implementation.
D087 superseded D085's presentation clause on 2026-10-21. The upstream
adaptation investigation is retained in the [feasibility record](windows-settings-ui-feasibility.md).

**Other boundaries retained.** D084 still governs WP7 acceptance, the tray's
first installed run is the owner's check, and U6 and the minimal tray scope remain effective with two extensions. See [D092](#d092--windows-host-automatic-orderly-restart-with-a-cap-partial-supersession-of-d084-u7) for automatic recovery and [D093](#d093) for the candidate-window Settings trigger. [D094](#d094) scopes TIP registration and cleanup. [D096](#d096) adds the tray entry for the most recent application.

## D086 — scoped Windows settings executable licence and upstream integration

Accepted by the owner on 2026-10-20 through the bounded implementation instruction for the upstream-derived Windows settings UI.

**Scope of the licence authorization.** The separate Windows settings executable (`FusionSettings.exe`) and source code derived from the retained `fcitx5-configtool` 5.1.16 widget/configtool sources may be distributed under **GPL-2.0-or-later**. Preserve all upstream copyright/SPDX notices and the full GPL text, and provide the complete corresponding source, exact upstream revision, maintained patch/source integration, and build instructions with the owner-test package. This authorization is limited to the settings executable and its derivative source; it does **not** select a repository-wide license and does **not** apply GPL to `FusionHost.exe`, `FusionTray.exe`, `FusionTsf.dll`, the existing Host/backend/runtime, or unrelated repository content.

**Other components retain their own licenses.** `fcitx5-qt` modules retain their per-file licenses (LGPL-2.1-or-later for widgetsaddons and BSD-3-Clause for dbusaddons); the Qt shared libraries/plugin use their applicable upstream open-source license terms (the owner-test build selects the LGPL-3.0-only shared-library path and supplies the license texts/source-access instructions); pinned Fcitx/chinese-addons/LibIME runtime components retain their own upstream LGPL-2.1-or-later terms. The implementation must preserve these notices and check the actual linked/distributed dependency set; this decision does not blanket-license the product.

**Relationship to D085 and D087.** D086 supplied the licence prerequisite
for the bounded upstream-derived implementation. Its scope remains attached
to that executable and derivative code after D087. This authorization covers
neither public release, machine installation/registration, merge, selection
of U4 signing/channel, nor EXE installer implementation. D085 governs work
order, configuration and user data, with the D088 and [D096](#d096) storage exceptions.

**Historical upstream maintenance (2026-10-20).** The owner-maintained `choicky/fcitx5-configtool` fork was the source home for reusable configtool UI adaptations, on a dedicated branch based on the pinned upstream 5.1.16 commit. The Windows product repository owns FusionHost transport, tray, packaging and source-pin/build integration. The single `fcitx5-qt` MSVC path-portability fix remains a separate, reviewable patch; no fork was authorized or created for fcitx5-qt by this decision.

The owner confirmed on 2026-12-04 that the October 2026 `0.0.0-wp7+…` packages containing the Qt settings client were built and installed only on the owner's own machines, using copied ZIPs or local builds. None was uploaded to a GitHub release or given to anyone else. The [published Windows release audit](https://github.com/choicky/fusion-controller/pull/100) checked all 19 releases and their 19 installer assets and found no Qt settings client, configtool or fcitx5-qt binary. This history did not trigger a corresponding-source obligation for the Qt settings client. On 2026-12-04 the owner decided to retire the Qt client build and delete the `choicky/fcitx5-configtool` repository after this PR merges.

D086 changed none of U4, U6, WP7 or the P0 boundaries.

**Licensing superseded in part by [D095](#d095) (2026-12-26).** The Fusion-owned Windows code is now under
LGPL-2.1-or-later. The GPL-2.0-or-later authorization above covers only the retired Qt client and its derivative sources.

## D087 — Windows settings UI: Fusion-owned C# + WinUI 3 presentation (supersedes D085's presentation clause only)

Decided by the owner on 2026-10-21.

**Presentation technology.** The Windows settings surface is a **Fusion-owned C# + WinUI 3** application. This
supersedes exactly one clause of D085 — "The settings UI reuses upstream first … A Fusion-written UI is a fallback, not
the default, and it is not authorized here." That clause is replaced: the **presentation layer is Fusion-written**, while
upstream Fcitx remains the authority for **configuration semantics** (schema, defaults, storage, apply path), not for the
widget technology.

**Accepted with it.** The task-oriented navigation (Input methods · Keys · Candidates and input · About and diagnostics),
lower-frequency settings under "More settings" sections rather than one advanced dump, and the interaction rules the
owner stated for the key editor, shared Pinyin/Shuangpin state and saving.

**Surviving authority.** D085 governs work order, installer form,
configuration formats and paths, and user data. D088 subsequently provides
the single candidate-layout storage exception. D087 leaves U4 and the
installer framework undecided and grants no merge, installation,
registration or publication authority.

**Licensing superseded in part by [D095](#d095) (2026-12-26),** which selects LGPL-2.1-or-later for the new client and the
other Fusion-owned Windows code. When D087 was accepted:

**D086 is not changed.** Its scoped GPL-2.0-or-later authorization remains attached to the retained upstream-derived
`FusionSettings.exe` and the `fcitx5-configtool`-derived sources. The new client is Fusion-owned code and does **not**
inherit that authorization, and this decision selects **no repository-wide licence**. While the upstream-derived
executable continues to ship, its notices, corresponding source and build instructions remain required; whether it is
retained or retired is a packaging decision taken with its own evidence.

**Out of scope.** No engine-semantic change, no new configuration store beyond the single Windows presentation
configuration D088 authorizes, no TSF key-routing policy (the bare-Shift
boundary stays unresolved), no EXE installer implementation, no machine installation.

**Status.** The presentation change is **accepted**. See [ROADMAP](ROADMAP.md#current-next)
and the linked Stage 6 record for implementation, and the
[option-coverage inventory](../evidence/settings-winui3-2026-10-21/migration-inventory.md).

## D088 — Windows candidate-presentation configuration (narrow supersession of D085/D087's "no additional configuration store", for presentation only)

Accepted by the owner on 2026-10-22 through the bounded instruction for the horizontal/vertical candidate-layout setting.

**The decision.** A **Windows-specific presentation setting may have its own configuration**, while **official input
semantics must not acquire duplicate stores**. A setting that decides how the Windows candidate window presents itself has
no official Fcitx configuration to live in in this runtime, and inventing a second copy of an *input semantic* is not an
acceptable substitute. The owner therefore authorized exactly one narrowly scoped configuration for presentation.

**What it is.** `fcitx://config/candidate-presentation` — one Fcitx `FCITX_CONFIGURATION`
(`CandidatePresentationConfig`) holding the candidate layout only, served over the existing `GetConfig`/`SetConfig`
messages with the same `dumpDescription` / `safeSave` / reload semantics as the three official URIs, and stored through
Fcitx's own standard per-user configuration path (`…/Fcitx5/config/fcitx5/conf/candidate-presentation.conf`, measured on
this runtime beside `pinyin.conf`). It is **not** an additional configuration *system*: schema, serializer, storage
location, apply path and per-user policy are all Fcitx's. The Host owns the stored value and is its only reader and
writer; the WinUI client edits it through the Host; the candidate renderer consumes it.

**Why not the official option.** Upstream's only candidate-layout option is `verticalCandidateList`, a member of
`ClassicUIConfig` owned by the classicui addon (`classicui.h:129`, stored in `conf/classicui.conf`, read by that addon's own
`reloadConfig()` at pinned fcitx5 `a7f2528`). At acceptance the runtime did not build, ship or load classicui, and the Host served only
`global`, `inputmethod/pinyin` and `inputmethod/shuangpin`; `GlobalConfig` and the shipped addons have no layout option.
Reusing that key would mean loading the Linux classic UI (explicitly excluded) or storing a value with no reader. The new
configuration therefore uses its own namespace and never classicui's.

**Narrow supersession.** Exactly one statement is narrowed, and only for Windows presentation settings: D085's
"*no Fusion-specific file, switch or registry key* … means no *additional* configuration store" and D087's unchanged
"prohibition on an additional Fusion configuration store". For presentation, a Fusion-owned Fcitx configuration in Fcitx's
own storage is permitted for the candidate layout only. D085 continues to
govern the configuration formats and paths, user data and work order. D086
and D087 continue to govern scoped licensing and presentation technology. [D095](#d095) now governs the licence of the
Fusion-owned Windows code.
D088 authorizes no duplicate engine or global value, engine-semantic
change, new key-routing policy, matrix layout, theme or font work, or
general configuration-framework expansion. [D093](#d093) separately authorizes system appearance within its narrow scope. [D094](#d094) adds no presentation preference.

**Precedence.** The stored preference is a **default**; an engine `CandidateLayoutHint` that names a layout wins. This is
classicui's own rule (`inputwindow.cpp:598-603`, again at `938-943`) adopted verbatim, so a semantic hint (clipboard,
unicode, imselector) keeps working and no stored value can silently override one. The default is **vertical**, which
preserves the presentation shipped before the option existed — deliberately the opposite of classicui's default, because
preserving existing behaviour outranks copying upstream's default.

**Status.** Accepted. See [ROADMAP](ROADMAP.md#current-next) and the linked
Stage 6 record for implementation and delivery, and the
[option-coverage inventory](../evidence/settings-winui3-2026-10-21/migration-inventory.md)
for evidence.

## D089 — The taskbar search box is the one supported AppContainer client (narrow lifting of P0-D for that surface)

Accepted by the owner on 2026-10-28 through the R49 instruction, with the identity rule fixed as **option 甲**: the
AppContainer client verifies the **pipe object**, not the server process.

**The decision.** The taskbar search box — `SearchHost.exe`, package family
`MicrosoftWindows.Client.CBS_cw5n1h2txyewy` — is lifted out of **P0-D** and supported. **Every other
AppContainer/LPAC application stays excluded.** This is not general UWP or AppContainer support: it is one package
family, one object, one grant, and one client-side check.

**Why the surface, and not a new mechanism.** R49's measurements had already established that activation is not the
problem: with `GUID_TFCAT_TIPCAP_IMMERSIVESUPPORT` registered, the box activates the TIP, and the TIP then fails at
`CreateFileW` with `ERROR_ACCESS_DENIED` because the pipe's DACL named only the user's SID. Adding one allow ACE for
the package made the open succeed and the next barrier appeared at `verify_server_identity`, which opens the server
*process* — something an AppContainer token may not do. So the two changes are the minimum that matches the measured
failures, and neither invents a new endpoint, a new protocol or a new admission path.

**The grant.** Exactly one further ACE on the **data pipe**: the package's AppContainer SID, with exactly
`FILE_READ_DATA | FILE_WRITE_DATA | FILE_READ_ATTRIBUTES | FILE_WRITE_ATTRIBUTES | READ_CONTROL | SYNCHRONIZE`.
`FILE_WRITE_ATTRIBUTES` is `SetNamedPipeHandleState`; `READ_CONTROL` is what makes the client-side object check
possible. **`FILE_APPEND_DATA` is excluded deliberately**: for a named pipe it *is* `FILE_CREATE_PIPE_INSTANCE`, so
granting it would let the package create a second instance of the Host's pipe name and pose as the Host — the reason
#54 was withdrawn. `WRITE_DAC`, `WRITE_OWNER`, `DELETE`, the extended-attribute rights and every generic right are
excluded for the same class of reason. The user's own ACE keeps the rights it always had, and clients now open the
pipe with the same explicit mask instead of `GENERIC_READ | GENERIC_WRITE`. The descriptor's owner is set explicitly
to the Host's `TokenUser` SID rather than left to the token default. **The Host claim event and the Host stop event
are not touched**: a packaged client that could signal the stop event could end the Host.

**The identity check.** A client whose own token has `TokenIsAppContainer` set verifies three facts about the pipe
object and refuses if any fails: the server session (`GetNamedPipeServerSessionId` vs the client's `TokenSessionId`),
the object owner (`GetSecurityInfo(OWNER)` vs the client's `TokenUser`), and the mandatory label (absent reads as
Medium; below Medium is refused). It performs no `OpenProcess` and no `ProcessIdToSessionId` on the server PID.
Non-AppContainer clients keep the existing process-based check unchanged. The two halves of this decision hold each
other up: the grant is what stops another package from creating the name, and the integrity check is what refuses a
pipe that a package did create — an AppContainer-created object carries a Low label even though its owner SID is the
same user.

**Rejected: grant the package query access to the Host process.** Adding `PROCESS_QUERY_LIMITED_INFORMATION` for the
package SID on the Host's process object is the alternative that keeps the existing check unchanged. **It is
untested** — no pass changed that ACL, so nothing here claims it would have been sufficient, and it is rejected on
its shape rather than on a measurement. It widens a *process* ACL for every future package that can name it, and the
fact it would then assert — "the server runs as the same user" — is one the package already satisfies trivially; it
is not what separates the Host from another package. It also leaves the Host's process object as a shared surface for
no gain over reading the object the client already holds.

**Rejected: Host-side client admission.** Having the Host verify which client connected would move the check to the
server and require new admission state, a new failure path and a new policy for every client type. That is new
infrastructure for one surface, and it inverts the existing direction (the client verifies the server, because the
server is the thing that can be impersonated).

**What stays out of scope.** No general AppContainer or LPAC support; no change to the claim or stop events; no new
endpoint or protocol message; no weakening of the normal client's check; and no UI work for the candidate popup's
z-order against the immersive flyout — that was left to a separate decision, and the owner's run of 2026-10-28 showed
the popup behind the flyout, which is the fact that separate decision now has to answer. `SetWindowBand`, undocumented
APIs and similar hacks stay excluded here and there.

**Status.** Accepted. The 2026-10-28 owner run on `0.0.0-winui3+51467cf`
verified activation, connection and commit. The visible-candidates result
was outside that verification and is governed by D090. See the
[Stage 6 plan](windows-stage6-plan.md) R49 row and fusion-windows PRs #53
and #55 for the diagnostic and product evidence.

## D090 — The candidate window is owned by the application it types into and kept topmost, in every application

Accepted by the owner on 2026-10-28 through the R49 part-B instruction, as option **乙 + 置顶** (owned, and topmost) —
the choice between the options the R49 record left open once D089's connection half was verified.

**The decision.** For **every** application, the candidate popup is created with the window that owns the text being
composed as its **owner** and with `WS_EX_TOPMOST`, and every raise uses `HWND_TOPMOST`. The owner window is resolved
on each anchor probe from the context itself — `ITfContext::GetActiveView` → `ITfContextView::GetWnd`, falling back to
the thread's focus window (the Win32 `GetFocus()`, **not** `ITfThreadMgr::GetFocus`, which returns a document manager
rather than an HWND) when no view reports a window — and is stored per `ContextEntry`, so it is a fact about the
document, not about the process. `EVENT_OBJECT_IME_SHOW` / `_CHANGE` / `_HIDE` are raised so a client that tracks the
candidate surface by accessibility events sees it. One content-free line is logged per show
(`CANDIDATE_VIEW shown owner=… owner-source=view|focus|none rect=… topmost=1 immersive=…`).

**No owner is not no window.** When neither the view nor the thread focus yields a window, the page is **still shown**:
unowned, but created with `WS_EX_TOPMOST` and raised with `HWND_TOPMOST`, and the line says `owner-source=none`. The
first draft of this decision hid the page in that case (`hidden reason=no-owner`); that was a regression — the build
before the owner work displayed the popup there, so hiding it could only lose candidates — and it is removed. An
unowned topmost window is the fallback, not a failure.

**A page that was hidden on purpose stays hidden.** Ownership and topmost-ness are what make a *re-show that nobody asked
for* land above the wrong application, so the same PR fixes when a page may come back. A layout re-probe, and the
reposition message that session posts, are statements about the page as it was **when the request was made**; between
that moment and delivery the application can hide the page for reasons that have nothing to do with layout — the thread
lost the foreground, focus moved to another document, the context was torn down, the composition ended, the projection
emptied. Every product-path hide therefore goes through one door (`TextService::hide_candidate_page`), which clears the
deferred flag the re-probe path waits on, and each of the three requests (`note_layout_change`, the read-only session,
the delivered message) asks the same question through one predicate — `popup_may_be_placed(visible, deferred)`: a page is
re-placed only while it is on screen (the anchor moved) or off screen *because* this context had no anchor for it yet
(R46's deferred page). A refusal is one content-free line, `FENCE kind=reposition hidden cid=…`, so a log distinguishes
"nothing happened" from "something refused". `layout_reprobe_pending` is deliberately not part of that door: it records
an async session TSF still owes the context, and clearing it on a hide would only let a notification burst queue a
second session behind the first.

**Why ownership, and why topmost — the two answer different facts.** The R49 measurement said the window was created
and placed where the anchor resolved, and the owner could not see it: the popup had no owner, no `WS_EX_TOPMOST`, and
every raise was `HWND_TOP`. `HWND_TOP` re-orders only within one thread's window list, so another process's window —
the search flyout — stays above it. Topmost is what makes the popup win that particular contest. Ownership is what
makes the popup *belong*: it rises with the application, is not left floating over another application, minimises with
its owner and is destroyed with it, which is also what the daily-use record has always claimed a candidate window does.
The precedent for the combination — a topmost popup owned by the document window — is in Microsoft's own SampleIME and
in CorvusSKK, and was read at these commits on 2026-10-29 (each file fetched from the repository at the commit named;
line numbers are that commit's):

- `microsoft/Windows-classic-samples` @ `434f6002bdf9cf9829406c3ff2b33387982d6168` —
  `Samples/IME/cpp/SampleIME/CandidateWindow.cpp:93-104`: `_CreateMainWindow` calls
  `CBaseWindow::_Create(atom, WS_EX_TOPMOST | WS_EX_TOOLWINDOW, WS_BORDER | WS_POPUP, NULL, 0, 0, parentWndHandle)`;
  `BaseWindow.cpp:104-114`: `CreateWindowEx(…, _pParentWnd ? _pParentWnd->_GetWnd() : parentWndHandle, …)` — the window
  passed in occupies the parent slot, which for a `WS_POPUP` is its **owner**; `SampleIME.h:129` defines
  `_IsStoreAppMode()` over `TF_TMF_IMMERSIVEMODE`, and `CandidateWindow.cpp` never calls it, so the same window is
  created whatever the mode.
- `nathancorvussolis/corvusskk` @ `2de2d6ac5b5ab507de1e263e1287df622dacb874` — `imcrvtip/CandidateList.cpp:308-315`:
  `GetActiveView` → `ITfContextView::GetWnd`, and `if (FAILED(…) || hwnd == nullptr) hwnd = GetFocus();` (line 314);
  `imcrvtip/CandidateWindow.cpp:19-22`: `CreateWindowExW(WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE, …,
  WS_POPUP, …, _hwndParent, …)`.

Out-of-process IMEs, for contrast — none of them gates the window on immersive mode either: `rime/weasel` @
`82b50c9e9b9ee0bd31357db6f25ddc804546c7f7`, `WeaselUI/WeaselPanel.cpp:374-379` (`WS_EX_TOPMOST` in the extended style,
dropped only in the panel's own preview mode) and `:891` (`SetWindowPos(…, HWND_TOPMOST, …)`); `google/mozc` @
`d766d25d253141eff71e25c593aaf753f8d91cee`, `src/renderer/win32/candidate_window.h:62`
(`WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE`); `metasequoiaime/msime-windows` @
`e2552328060a2ab405006fd75e77a5f5962ac765`, `server/src/window/candidate_presenter.cpp:763` and `:893`
(`SetWindowPos(…, HWND_TOPMOST, …)`).

What the survey supports is the combination, not any single line's behaviour; it is also why the next paragraph rejects
a mode-dependent variant.

**Rejected: applying it only in immersive mode.** The variant would own and top the popup only when the thread reports
`TF_TMF_IMMERSIVEMODE`, leaving the desktop path as it is. It is rejected for two reasons. (1) None of the sources above
gates the window on immersive mode — SampleIME reads the flag and never consults it for the candidate window, and the
other four do not read it at all — so the difference would be Fusion-specific and unevidenced.
(2) It would leave **two code paths** for one window: the same presentation would have to be reasoned about, tested
and debugged twice, and a future report of "the popup is behind something" would first need the mode that produced it.
The immersive flag is therefore still read and logged — for diagnosis — and **no behaviour depends on it**.

**Rejected, and still excluded: `SetWindowBand`, undocumented APIs, and a UILess-mode implementation.** A band change
would put the popup into the flyout's own z-order band, which is a per-surface hack requiring an undocumented call;
UILess replaces the whole presentation model. Neither is authorized by this decision, and this decision is what makes
the question sharp rather than postponing it: if an owned, topmost popup still loses to the flyout on the owner's
machine, the `shown` line already carries the rect, the owner and the flag, and a UILess-mode presentation becomes a
**separate later owner decision** on that evidence.

**What this decision does not touch.** The renderer's process and location stay UNFROZEN (architecture §16): this
fixes who owns the window and how it is raised, not who draws it. The candidate content, page order, partial selection
and commit semantics are unchanged — no semantic channel is added. The anchor rule that came with the same product PR
(`TS_E_NOLAYOUT` keeps the last-good anchor; a layout notification re-probes in a read-only session) and the
selection-replacement rule are recorded in §16 as presentation boundaries, not as decisions here.

**Status.** Accepted. See fusion-windows PR #56 (reviewed fix `5565972`)
for the implementation and native test evidence, and the
[Stage 6 plan](windows-stage6-plan.md) R49 row and state-by-level record
for packaging and owner results. D089's connection verification and
D090's visible-candidates verification are separate checks.

## D091 — Canonical/literal coexistence is limited to fully typed words (narrowing of D069–D071)

Accepted 2026-12-04. A word the user typed in full keeps its literal sibling:
an Exact/Canonical English dictionary hit yields both the canonical display and
the typed literal (for example `chatgpt` → ChatGPT + chatgpt). A Completion no
longer emits the lowercase typed span; `ipho` yields iPhone only, not iphone.
This narrows only D069–D071's canonical/literal coexistence clause; the rest of
the mixed-input architecture boundary in REQUIREMENTS.md §2.1 is unchanged.
The placement rule itself is stated once in the fork's `classifyMixedPlacement`
doc comment (`im/pinyin/mixed/placement.h`); see the R59 row for the
implementation and test evidence.

## D092 — Windows Host automatic orderly restart with a cap (partial supersession of D084 U7)

Accepted by the owner on 2026-12-14, with its requirements completed the same day. Windows line only; no shared-engine or
pin change. This record is the single authority for the requirements below; other documents point here.

**The decision.** Fusion restarts FusionHost automatically, up to a cap, in two cases: a Host that is **alive but
unhealthy** (the process runs and accepts connections, but its backend no longer answers: the R7 fence, the R69 stall),
and a Host that has **exited** (crash). This supersedes the part of
[D084](#d084--windows-stage-6-wp7-daily-use-acceptance-u6-open-on-new-window-u7-presentation)'s U7 record that excluded
automatic restart and hang detection. The rest of U7 stands: tray status, fault balloon, restart and open-log actions, no
focus stealing, no input content and no per-key notifications.

**Requirements.**

- **Detection off the key path.** Detecting either case is separate from the key path and adds no wait to any key.
- **Alive but unhealthy: orderly stop, then start.** Use the existing orderly stop (the named per-user stop event), then
  the existing logon task. If the orderly stop does not finish within a bounded wait, force-stop only the instance
  verified as the current user × session (the rule `restart-host.ps1` uses); that counts as an attempt and is logged.
  Accepted cost: a force-stopped Host does not run Fcitx's save, so learning since the last autosave is lost (Fcitx
  `Behavior/AutoSavePeriod`, default 30 minutes at the pinned Fcitx `a7f2528`).
- **Exited: start only.** A Host that has exited is restarted by the same path, without the stop step, under the same cap.
- **Scope.** A restart only ever touches the current user × session.
- **Cap.** Attempts are capped by a count within a time window. After the cap, retrying stops and the tray shows its
  existing fault balloon.
- **Local log.** Every attempt and its reason, including a forced stop, are logged locally.
- **Local dump before restarting an alive-but-unhealthy Host.** Only when Host diagnostics are enabled
  (`FUSION_HOST_DIAGNOSTICS=1`); written only on this machine; at most the 2 most recent kept; never uploaded. A dump may
  contain recently typed text. Manual restarts keep the manual procedure in the R69 row.
- **Single restart authority.** This path is the only automatic restarter. The logon task's own restart-on-failure
  setting stays off.
- **Not a WP8 entry condition.**

**Not changed.** The D072 key path, P0-A and P0-B; U2's start mechanism (the logon task still starts the Host, with
restart-on-failure off).

**Owner parameters (2026-12-14).**

- **Restarter.** FusionTray is the single automatic restarter. If the user exits the tray, automatic restart stops until
  the tray starts again (next logon); accepted.
- **Cap values.** At most 3 automatic restarts within 30 minutes; the count resets after 30 minutes with no automatic
  restart. After the cap, no further automatic restart; the tray shows its existing fault balloon.
- **After the cap.** Automatic restart resumes once 30 minutes pass with no automatic restart (the count's reset).
- **Orderly-stop wait.** Before a force-stop, the same 20 s bound the manual `restart-host.ps1` uses, defined once and
  shared, not a second constant.
- **Attempt log.** The local attempt log (`recovery.log`) is always written, not only with `FUSION_HOST_DIAGNOSTICS=1`.
  It is technical only: times, reasons, pids and results; no keys, text or application names. This is a stated
  exception to the tray's former "no log at all" principle; U3 diagnostics otherwise stay default-off.
- **Balloon.** No balloon for a Host exit that the tray restarts automatically within the cap. The balloon is shown when
  the cap is reached.
- **Host absent at tray start.** A Host that is already absent when the tray starts is not started automatically (the
  tray's baseline rule); the user uses **Restart FusionHost**.
- **Stale preedit on Host loss.** When the Host is lost during a composition, the stale preedit text is removed, as the
  existing cleanup does.
- **Delivery precedence (2026-12-14).** R69 recovery keeps the 2026-10-30 silent-death delivery and routes Host-loss
  keys through the existing §7.3 rules; see [§8.7 e](windows-stage6-plan.md#r69-recovery-design).

How these requirements are met is designed in the [Stage 6 plan §8.7](windows-stage6-plan.md#r69-recovery-design); the
implementation state is tracked in the [R69 row](windows-stage6-plan.md#r69).

<a id="d093"></a>
## D093 — Windows candidate appearance and Settings entry

Accepted by the owner on 2026-12-23. Windows only.

**The decision.** Allow the Windows candidate panel and full-text box to follow the system light or dark appearance, accent and High Contrast. Lift the Stage 6 §7.4 theme deferral only for these surfaces. Extend the presentation scope beyond D088 without adding any preference, store or engine policy. Keep the user's candidate font and layout precedence.

Add one explicit user trigger to the tray actions bounded by D084 U7 and D092. A candidate-window gear may ask a compatible running FusionTray for the same user and session to perform its existing Settings action. Only the tray may open or raise Settings for this request. The TIP never starts a process. The request carries no input or arguments and grants no other command. Without that tray the gear is hidden.

Keep D089 access, D090 ownership and visibility, and the existing focus rules. Status and recovery never take focus. FusionTray remains the sole automatic Host restarter with unchanged detection, limits, logging and startup rules. No Host message, protocol change or configuration change follows from the gear itself.

**Boundaries.** D085 continues to govern configuration formats, paths and user data. D088's storage
exception stays unchanged. The D084 U7 extension uses the existing tray action and leaves D092 recovery
independent. Keep the D089 taskbar search grant unchanged and apply D090 to every refresh.

**Status.** Accepted. See the [R75 design](windows-candidate-refresh.md#candidate-refresh-design) for
the owner's layout, compatibility, preview and capacity choices and [Stage 6](windows-stage6-plan.md#r75)
for implementation status. The later input indicator and its protocol step belong to [D094](#d094).

<a id="d094"></a>
## D094 — Windows input state and profile migration

Accepted by the owner on 2026-12-23. Windows only.

**The decision.** Permit the Windows TIP to display the current context's engine mode through the system input indicator. Allow a display-only observation in existing replies and a coordinated protocol step. Keep Windows policy, key decisions, recovery and engine configuration independent of the observation.

Show 双 for Shuangpin, 拼 for full Pinyin and 英 for Fusion English, closed or disconnected.
For an unknown active engine show the brand alone until an observation resolves the mode.
The mode item has no click actions. Shift switches inside Fusion and never changes the Windows language.

Register Fusion 输入法 only under Chinese (Simplified), with the existing CLSID and profile GUID
and a brand icon. Install and upgrade may remove the exact
non-0804 Fusion registrations without asking, only after confirming that 0804 Fusion is registered and
enabled for that user and that Chinese (Simplified) is in the user's languages. Otherwise preserve access,
continue and explain how to add it. They never write the language list (narrowed 2026-12-26: on the owner's
machine the extra entry was a registration, not a list entry). Uninstall removes the exact Fusion
registrations in every language. Preserve all other methods, languages, properties and ordering.
Report cleanup failures without failing setup or uninstall.

R76 never changes the default input method or its override. If the legacy English profile is the default,
keep legacy access on upgrade, explain how to select Chinese (Simplified) Fusion in Windows Advanced
keyboard settings and ask the user to rerun setup. An installer migration choice stays with R72.
Adding languages and changing the default still require explicit user choice.

**Boundaries.** D072 context identity, D084 U6, D085 user data, D088 storage, D089 access and D092
recovery stand. The protocol step belongs to the indicator alone. D093's candidate work stays separate.

**Status.** Accepted (2026-12-23). See the [R76 design](windows-input-indicator.md#input-indicator-design)
for migration and verification and [Stage 6](windows-stage6-plan.md#r76) for implementation status.

<a id="d095"></a>
## D095 — LGPL-2.1-or-later for the Fusion-owned Windows code

Decided by the owner on 2026-12-26. The code owned by `choicky/fusion-windows`, including the settings client,
is licensed under **LGPL-2.1-or-later**. This ends the "no repository-wide licence" state recorded in D086 and D087
for that repository. It selects no licence for this repository or for the forks.

**Reasons.** It matches Fcitx5, LibIME and the addons fork, so code can move between them. The input method component
is loaded into closed-source applications, and the settings client uses the Windows App SDK, where the GPL would need
an additional permission. Changes to the Fusion code still have to be shared. MIT, Apache-2.0, MPL-2.0 and GPL-3.0
were considered.

**Boundaries.** Third-party components and data keep their own terms, including the GPL-3.0-only English data. D086's
authorization for the retired Qt client is history. Signing and the distribution channel (U4) stay open.

**Status.** Accepted (2026-12-26). It applies from the first release after 0.5.0.

<a id="d096"></a>
## D096 — Windows input state per application: its configuration and tray entry

Accepted by the owner on 2026-12-26. Windows only.

**The decision.** Fusion may keep one more Fcitx configuration of its own, for the input state per application
([R81](windows-stage6-plan.md#r81)). It holds the application list, when entries apply, and what the feature needs to
migrate once. It uses Fcitx's schema, serializer and per-user configuration path, and the Host is its only reader and
writer. The tray may offer the same choice for the application last typed in, and save it through the settings channel.

**Why.** Fcitx has no such option. fcitx5-macos keeps its list in the configuration of its own frontend, and the Windows
frontend has none. Storing the list in an upstream file risks losing it when upstream rewrites that file.

**Narrow supersession.** [D085](#d085--windows-next-work-after-the-minimal-tray-official-settings-ui-then-the-exe-installer-partial-supersession-of-u1s-selection-method-and-of-the-broad-settings-ui-exclusion)'s
bar on an additional configuration store is lifted for this configuration only, beside the D088 exception. The tray
actions of D084 U7, D092 and D093 gain this one entry.

**Boundaries.** The global options `ActiveByDefault`, `ShareInputState` and `resetStateWhenFocusIn` stay in Fcitx's own
configuration and are not copied. D084 U6 is unchanged: the feature never opens or closes the keyboard. D072 §9 stands:
focus ends no composition. The D094 observation stays display-only. This feature writes no application name to any log. Existing diagnostics keep their own rules, including the
opt-in process line of [R53](windows-stage6-plan.md#r53).

**Status.** Accepted (2026-12-26). See the [design](windows-app-input-state.md#r81-design). Implementation status is in
the R81 row.

<a id="d097"></a>
## D097 — Windows personal data backup and restore

Accepted by the owner on 2026-12-27. Windows only.

**The decision.** Settings may save the user's settings, learned words and phrases to one local file and restore them from
it. A restore replaces the selected data and does not merge it. The present state is saved first. The file has no
password. Dictionaries, including imported ones, are listed by name and not copied.

**Narrow exception.** The Host stays the only writer of these files while it runs. For a restore only, Settings may
replace the listed files while the Host is stopped in order. [D085](#d085--windows-next-work-after-the-minimal-tray-official-settings-ui-then-the-exe-installer-partial-supersession-of-u1s-selection-method-and-of-the-broad-settings-ui-exclusion) continues to govern formats and paths.

**Status.** Accepted (2026-12-27). See the [design](windows-personal-data-backup.md). Implementation status is in the
[R82](windows-stage6-plan.md#r82) row.

<a id="d098"></a>
## D098 — Paired marks follow the mark, on both lines

Accepted by the owner on 2026-12-27. Shared engine, affects Android and Windows. Supersedes
[D051](#d051--paired-punctuation).

**The decision.** An opening mark gets its closing mark, with the caret between them, wherever the mark came from: a key,
the candidates or the Android symbol panel. The shared punctuation module holds the only table of pairs. Each platform
decides from its document whether a closing mark is passed over. Fourteen full-width pairs, no half-width ones. The
upstream option `TypePairedPunctuationsTogether` is the switch and is on by default in Fusion, also for profiles saved under
the earlier default. A choice that differs from the default is kept.

**Windows (owner, 2026-12-28).** Pairing works only in listed applications. Elsewhere an opening mark is typed alone, as
before. In listed applications that ignore the requested caret, the TIP presses Left once after it has written the pair.
In the same applications it presses Right once to pass over
the closing mark of a pair that is still open. These two are the only synthesized keys in the product and the only exception to
[D072 §7.4](windows-architecture.md). No Delete is sent, so Backspace removes a pair only in Notepad and Word. Spreadsheets and browsers are not listed: in a cell, Left ends the entry and moves to
the next cell, so later text could replace its content, and a browser does not tell whether a page is a spreadsheet.

**Removed.** The two lines for `«` and `‹` in the shared key table, so that the table equals upstream again.

**Fork cost.** A small extension of the upstream punctuation module and of its candidate commit, and one changed default.
LibIME and Fcitx stay unmodified.

**Status.** Accepted (2026-12-27, the Windows part extended 2026-12-28). See the [design](paired-punctuation.md). Implementation status is in the
[R86](windows-stage6-plan.md#r86) row.

<a id="d099"></a>
## D099 — User-selected tinyasr Chinese on Android

**Accepted (2026-12-29).** The owner explicitly confirmed GPL version 3
distribution of the combined public APK. Owner device acceptance passed the
same day. Released in Android v0.1.3-fusion.23.

On arm64-v8a Android, ship the tinyasr runtime in process for a small,
punctuated Chinese INT4 option. Users download the two compressed files
from the author at a fixed revision or import them through the existing
installer. Never bundle, mirror or re-host weights. The user must enable
and select this model. It is ineligible for recommendation and D035 fallback.

sherpa-onnx cannot load TZF. The extra runtime costs a Rust toolchain,
JNI maintenance and additional APK space. Keep it isolated in
`:lib:tinyasr`. The linked APK is distributed under GPL version 3.
Project source remains LGPL-2.1-or-later. Record the Android tag, addons
commit and engine revision with each release and attach the exact tinyasr
source subset alongside the build scripts in the tagged tree. Data and
models retain their respective terms. See [licences](THIRD_PARTY_LICENSES.md)
for the audit status.

Reopen on a runtime, ABI, pin, licence, source-availability or distribution
change, proposed automatic selection, or evidence that device quality,
privacy, latency or resource cost invalidates this choice.

## Current authority rule

For current post-release product state, use the compact current-state/current-
next sections in `docs/ROADMAP.md` and later accepted decisions. Use
`docs/first-release-baseline.md` for the frozen D068 first-release matrix. For
requirements use `docs/REQUIREMENTS.md`; for evidence use the referenced
checkpoint/report documents. Historical PENDING/NOT RUN rows do not reopen
later CLOSED, VERIFIED, STOPPED, or DEFERRED facts.
