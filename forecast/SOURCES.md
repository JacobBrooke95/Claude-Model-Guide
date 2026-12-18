# Sources: what the forecaster reads, how, and what it cannot read

Written 2026-12-02 after an audit asked for by Jacob ("Push towards more sources. Figure out why you can't get more source data on a regular basis"). Every failure reason below was tested on 2026-12-02 (UTC times in the notes) unless it says otherwise. Health is from `data/raw/sweep_log.csv`, 2026-11-23 to 2026-12-02 (10 sweep days). Lead times are from `data/raw/signals_notes.md` and `data/source_ledger.csv`.

**Network is not the cause of any failure.** The cloud environment allows all outbound hosts. Each failure is on the site's side (a block, a paywall, a missing host) or an access decision (a paid API, a permission rule, Jacob's own machine).

How to read the "fix" column: **auto** = done in `tools/sweep.py` today; **auto-able** = could be automated without anyone's say-so but was not done today; **Jacob** = needs a decision, credential, subscription, permission rule or his computer.

## Root causes, grouped (sources the forecaster wants but cannot read every day)

| Cause | Count | Sources |
|---|---|---|
| Site blocks automated clients (bot block, robots.txt) | 3 | x.ai/news (Cloudflare block page, to curl and to headless Chromium), Reddit (403 "blocked by network security", robots `Disallow: /`), X/Twitter search (redirects to login; robots `User-agent: * Disallow: /`) |
| Paid API or login required | 3 | X API (401 without a token; the read tiers are paid), Reddit Data API (OAuth app), Bluesky post search (`searchPosts` 403 on the public AppView without a login) |
| Paywall | 1 | The Information articles (the feed headlines and one-line summaries are readable and automated; an article page gives ~3 KB of text and "Subscribe") |
| Host does not exist | 1 | investors.anthropic.com: NXDOMAIN on public DNS (dns.google, Status 3), so the proxy's 502 "connect_unreachable" was never a block |
| Session permission rule, not GitHub | 2 | LiveBench repo (anonymous git refused by this session's permission layer on 2026-12-02, after Jacob's approval was relayed by the orchestrator); GitHub REST API for any repo not attached to the session (403 "GitHub access to this repository is not enabled for this session", served by the session's GitHub proxy) |
| Depends on Jacob's machine and account | 3 | Devin CLI, Cursor, Copilot desk checks (EAP strings). The public Devin CLI binary on npm (`devin@3000.16.11-linux-x64`, 2026-12-02) holds no current model ids, only an old 2025 enum, so the desk's `-eap` ids come from the logged-in model catalog |
| Wrong or script-rendered page, so the source read zero names while logging "nothing" | 2 | `bedrock` (models-supported.html), `azure_foundry` (models-sold-directly-by-azure): **blind since 2026-11-10**, now retired and replaced |
| Script-rendered page (fixed by headless load) | 1 | trust.anthropic.com/subprocessors |
| Feed exists but is frozen | 2 | Google Cloud Vertex AI release-notes feeds (newest entries 2026-03-16 and 2026-05-26) |
| Worker discipline (read by hand, coverage varied by run) | 5 | competitors (now mostly automated), press, x_tipsters, exec_statement, markets interpretation |

Fixed today: the two blind catalogs (replaced), the subprocessor list (headless load), the competitor step (8 feeds/pages; x.ai excepted), LiteLLM and SDK commit history (anonymous git instead of the API), the App Store check, and the DeepSeek "404" (a different URL works). Still needing Jacob: X (API subscription), Reddit (API app), The Information (subscription), and the three desk checks (his machine). No fix exists for x.ai/news (a site block) or investors.anthropic.com (no such host). Press, tipster reading and the market check stay worker steps.

## Tier 1: Anthropic first-party

| Source id | Tells us (lead) | Read by | Health 11-23..12-02 | Status today / reason | Fix, who |
|---|---|---|---|---|---|
| `anthropic_news`, `docs_*`, `support_release_notes`, `page_*`, `anthropic_system_cards`, `probe_*` | FIRST_PARTY_DOC, "coming weeks" = 6–18 d; a page heading ahead of release led Mythos 5.2 by 8 d | `tokens`, probes | 10/10 days, no errors | readable | none |
| `status_claude` (new) | a model name in an incident title: release-day confirmation, ~0 d | `feed` | new | 200, 16 items naming a model | auto |
| `claude_com_articles` (new, 2026-12-17) | product launches announced on claude.com (the 12-17 voice launch, V13, was announced there first) | `article_links` | new | 200, 20 cards, 1 marked VOICE | auto. The site's RSS (claude.com/resources/articles/rss.xml) lagged the listing by a day on 12-17, so the listing is read |
| `voice_subprocessors` | a new speech vendor (voice question) | `js_lines` (new; was manual) | 10/10 **skipped** ("script shell") | curl gets a 7 KB shell; plain headless Chromium gets the full list (22 vendors, 74 lines) | auto |
| `exec_statement` (darioamodei.com) | EXEC_TEASE, 34 d (n=1); delay statements | manual | 2 days logged | 200, readable | auto-able (a post-list diff); not done today |
| investors.anthropic.com | corporate context only | manual | 11 days "no response" | **host does not exist** (NXDOMAIN) | stop checking it; whoever knows the real investor-relations URL should replace it (worker can find it from the exchange listing) |

## Tier 2: catalogs and model lists

| Source id | Tells us (lead) | Read by | Health | Status today / reason | Fix, who |
|---|---|---|---|---|---|
| `litellm_prices` | CLOUD_CATALOG via catalog sync; the Azure Fable row was 27 d early | `tokens` (raw file) | 10/10 | readable | none |
| `git_litellm_prices` (new) | dates every Claude/Anthropic commit to the price file; catches a row added and removed within a day | `git_log` (anonymous git, no API) | new | 2 commits in the last 7 days (claude-opus-4-8 fast mode dropped 12-01) | auto. Replaces the `gh api` history read that has returned 403 every day |
| `openrouter_models` | same-day confirmation (never led) | `tokens` | 10/10 | readable | none |
| `bedrock` | CLOUD_CATALOG, bimodal 0–1 d or 16–149 d | `tokens` | 10/10 "nothing", **0 names read** | page is script-rendered; even headless gives no model list | **retired**; replaced by `bedrock_model_cards` (model-cards.md, 41 names) |
| `azure_foundry` | CLOUD_CATALOG | `tokens` | 10/10 "nothing", **0 names read** | wrong page (Claude is not "sold directly by Azure") | **retired**; replaced by `azure_foundry_partners` (models-from-partners, 28 names) |
| `vertex` | CLOUD_CATALOG | `tokens` | 10/10 | readable | none. Vertex release-notes feeds are frozen (newest 2026-05-26), not added |
| `aws_whats_new`, `azure_updates` (new) | a Bedrock/Foundry Claude announcement, 0–1 d | `feed` | new | 8 and 1 items | auto |
| `sdk_python_models`, `sdk_typescript_models` (new) | model enum of the public SDKs; public ids have never pre-staged (0 of 4), so a null says little | `tokens` (raw file) | new | 18 ids each, newest Opus/Sonnet 5.5, Fable/Mythos 5.2 | auto |
| `git_sdk_python`, `git_sdk_typescript`, `…_branches` (new) | SDK commits naming models; new branch names | `git_log`, `git_heads` | new | 12-01 "add Claude Managed Agents on Bedrock", 11-30 "remove retired Sonnet 4.5"; 39 and 17 branches | auto |
| `claude_code_changelog` (new) | models named in the Claude Code changelog (release-day) | `tokens` (raw) | new | 41 names | auto |
| `npm_claude_code`, `npm_anthropic_sdk` | version bumps only (metadata has no names) | `tokens` + manual unpack | 10/10 | readable; empty name set is expected | none |
| `bench_artificial_analysis` | BENCH_TRACKER_LISTING, hours ahead | `tokens` | 10/10 | readable | none |
| `bench_livebench` -> `git_livebench` | BENCH_TRACKER_LISTING ("melon" commit, 4 d ahead of Fable 5.1) | `git_log` (anonymous git, read-only) | manual: 4 errors, 7 nothing | readable from 2026-12-02: Jacob approved read-only access directly in the orchestrating session, and the orchestrator's own read succeeded (a worker's read on a relayed approval had been refused). If a daily worker's read is refused by the permission layer, the health check flags it; the durable fix is a permission rule Jacob sets. | auto; **Jacob** only if refusals recur |
| `app_store_ios` (new; was `voice_app_store`, manual) | app build/notes; Watch app 12-01 showed here | `app_store` (iTunes lookup API) | manual rows 10/10 | 1.261130.19, released 2026-12-01 18:42 UTC, generic notes | auto. Google Play has no public API (HTML only), not added |

## Tier 3: clients and early-access strings

| Source id | Tells us (lead) | Read by | Health | Status today / reason | Fix, who |
|---|---|---|---|---|---|
| `vault` | the desk's checks: the best source (42 of 104 rows) | manual, through the vault connector | 10/10 read; no new desk run since 11-08 | readable when the connector is attached; empty because no desk runs were written | **Jacob**: run the desk |
| `devin_cli` | CLIENT_STRING `-eap` ids, 1–29 d; removals the day before launch | desk only | 10/10 **skipped** | npm binary has no current ids; the strings come from the logged-in catalog | **Jacob** (his account and machine). Partial stand-ins automated: `devin_cli_changelog`, `devin_desktop_models` (90 names; windsurf.com/changelog now redirects to Devin Desktop) |
| `cursor` | codename in the picker (Honeycomb 16 d) | desk only | 10/10 **skipped** | picker codenames need a logged-in client | **Jacob**. Stand-ins automated: `cursor_models` (cursor.com/docs/models, which now redirects to docs.grok.com, 31 names), `cursor_changelog` (RSS, 0 Claude items in 21 days) |
| `copilot` | picker / changelog model additions, 0–1 d | desk only | 10/10 **skipped** | as above | **Jacob** for the picker. Stand-ins automated: `copilot_models` (GitHub Docs supported-models, 20 names), `github_changelog` (RSS; 11-30 Opus 4.8 fast deprecation) |

## Tier 4: outlets and tipsters

| Source id | Tells us (lead) | Read by | Health | Status today / reason | Fix, who |
|---|---|---|---|---|---|
| `testingcatalog_anthropic` | best outlet: 21 hits, median 8 d | `tokens` + manual | 10/10 | readable | none |
| `bsky_testingcatalog`, `bsky_btibor91` (new) | TestingCatalog's and Tibor Blaho's posts (Blaho: 3 hits, 0–2 d, artifact-based) | `bsky` (public AppView, no login) | new | 6 and 14 Anthropic-related posts in their last 40 | auto. Checked the other tracked accounts on Bluesky: kimmonismus.bsky.social last posted 2024-02, chetaslua.bsky.social has no posts, lyraxana / synthwavedd / legit_api / TokenGremlin not found |
| `hn_stories` (new) | relay and leads (A/B reports, launches) | `hn` (Algolia API, 48 h, titles naming a family or a Claude launch/model) | new | 16 stories | auto |
| `the_information` | PRESS_REPORT, median ~10 d | `headlines` (feed) + manual | 10/10 | feed readable; articles paywalled | **Jacob**: a subscription, if he wants article text. The feed already gives headline + summary daily |
| `press` | PRESS_REPORT | manual web search | 13 nothing, 2 signal, 3 error | search is a worker step; Reuters/Bloomberg/FT paywalls | stays manual (a search engine API would need a key: **Jacob**) |
| `x_tipsters` | TIPSTER: lyra 4 d median; dated calls miss late | manual | 7 nothing, 2 signal, 1 error, 2 skipped | profile pages load logged-out with recent posts; search redirects to login; robots.txt disallows all bots; API 401 without a paid token | **Jacob**: an X API subscription and token, if he wants it automated. Not scraped: robots.txt says no |
| Reddit | relay | manual | 1 error | 403 "blocked by network security"; robots `Disallow: /` | **Jacob**: a Reddit API app (OAuth) |

## Tier 5: markets

| Source id | Read by | Status | Fix |
|---|---|---|---|
| `markets` (Polymarket, Kalshi, Manifold prices) | `pull_markets.py` (automated); the 10-point check is a worker step | readable | none |
| market comment threads | not added | Polymarket's public comments endpoint returns `[]` for the Opus event (1071679); Manifold comments are public but mostly noise | not worth it today |

## Tier 6: competitors (was one manual step; now mostly automated)

| Source id | Read by | Status today | Notes |
|---|---|---|---|
| `comp_openai_news` | `feed_all` | 55 posts in 21 days | |
| `comp_deepmind_blog`, `comp_google_ai_blog` | `feed_all` | 8, 13 | DeepMind's feed is gzip-only; curl now asks for compression |
| `comp_gemini_changelog` | `headings` | newest entry December 1, 2026 | ai.google.dev now redirects to aistudio.google.com |
| `comp_mistral_news` | `feed_all` (mistral.ai/rss.xml) | 2 | |
| `comp_xai_release_notes` | `headings` | newest "November: grok-build-0.1 end of life" | docs.x.ai redirects to docs.grok.com. **x.ai/news itself is blocked** (Cloudflare "Sorry, you have been blocked", 403, to curl and to plain headless Chromium, 13:10 UTC); not worked around |
| `comp_deepseek_updates` | `headings` | newest 2026-11-13 | the 404 the workers saw was www.deepseek.com/news; api-docs.deepseek.com/updates is 200 |
| `comp_meta_research` | `headings` | 25 posts | ai.meta.com/blog shows nothing newer than July (stale or script-built); research.meta.ai/blog is current |
| Alibaba Model Studio, Moonshot, Z.ai | manual (weekly depth) | not automated | auto-able later if they matter |

## Voice watch

All `voice_*` sources are automated and healthy (10/10), except two job-board errors on 11-30 (HTTP 406, once). `voice_subprocessors` moved from skipped to automated (above). `voice_app_store` is replaced by `app_store_ios`. `voice_vertex` and `voice_foundry` are manual reads of the same catalog pages; `bedrock_model_cards` and `azure_foundry_partners` now cover the catalog side.

2026-12-18: `voice_bedrock_*` parser fixed. Bedrock's cards changed to "Audio — No" cells, and the old pattern then read the endpoint and region tables' bare Yes/No instead (tokens like "input No: not-supported"). It now reads only the table under the Input/Output Modalities header, cell by cell, as "input audio: not-supported", and errors if a modality name comes out as Yes/No. The 12-19 read will show every token as changed (new names, lower case): a one-time format change, not news. Checked live 12-18: Opus 5.5, Sonnet 5.5 and Fable 5.2 show audio and speech not supported, in and out.

2026-12-17: added `voice_support_release_entries` and `voice_docs_release_entries` (kind `voice_entries`). The support release notes' 12-15 entry "Voice conversations in Claude Code" was missed on 12-16 because `voice_support_release_notes` keeps only model-level terms (speech-to-speech, audio input, realtime api, ...). The new kind keeps every dated entry whose text or tag says voice, audio, speech, spoken, dictation or listening. First read is a baseline; the 12-15 entry is logged as V12.

## What changed in the sweep, in numbers

- Before: 84 checks per run (22 page sources, 30 voice sources, 32 probes), 32.6 s wall.
- After: 114 checks (32 newly automated sources, counting `voice_subprocessors`, which moved from manual; 2 blind ones retired), 46.5 s wall in the 12-02 test run. Every new source has its own timeout (40 s for pages, 90 s for git, 60 s for the headless load).
- `sweep.py run` now ends with a **source health** block: any automated source that has logged only errors for 3+ days running, and any name-list source that answers 200 but reads no names. That second check would have caught Bedrock and Azure three weeks earlier.
