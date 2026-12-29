# LaunchForge Studio v1.1

**Idea → Blueprint → Working app → Portfolio upload kit**

A private, portable studio for personal portfolio development, built with AI assistance. It generates **real runnable Python + JavaScript prototypes** from a constrained blueprint, with independent ZIP export, local preview, backend calculation/validation, editable fields, sample data, responsive light/dark views and publication materials.

## Quick start

1. Download and extract the source ZIP into a new folder, or clone this repository and open the launchforge-studio subfolder. Python 3.10+ is required; there are **no pip dependencies**. Use a private computer account and a non-shared folder.  
2. On Windows, double-click `start.cmd` (or in a terminal run `python server.py --port 8091`). On Mac/Linux use the same command.
3. Open **http://127.0.0.1:8091/** in your browser. Do not use localhost or a public address: exact 127.0.0.1 Host and Origin are enforced. Ctrl+C stops Studio.
4. Choose a unique name, describe your idea, choose workflow and palette, then **Suggest offline blueprint**. Edit the proposed JSON fields, rows and operation/weights if needed. Click **Validate & generate app**.
5. Open the actual local app from the project card, add/edit/remove records, calculate results and export data. Download full source ZIP, then extract separately and run the generated app's `start.cmd` or `python server.py --port 8000`. The generated app is independent of Studio.
6. Download the 1200×900 concept cover PNG in Studio for portfolio prep. It's a labeled concept with validated synthetic example counts, **not a real browser screenshot**. Capture a real screenshot when appropriate yourself.

## Supported workflows

- **Tracker:** custom records/types, add/edit/remove, browser persistence, backend validation, checkbox totals, exported records.
- **Calculator:** select two numeric fields and add/subtract/multiply/divide/percentage operations; undefined divisions safely reported.
- **Scorer:** define numeric criteria (0–100), editable weights, weighted normalized scores, sorted ranking.

Offline planning uses deterministic keyword-based suggestions, **not an AI service**. It supports these functional archetypes rather than arbitrary custom code. Use *Download advanced app brief* to transfer a richer out-of-scope idea into your existing Codex/OpenCode/Claude tool. No code is automatically executed. Every generated app includes a test suite; run it in that app's folder:

```sh
python -m unittest test_app.py
```

Studio stores generated blueprints locally under `generated-projects/`; generated app records remain in each browser (no cloud database, no syncing). Example known project names are checked along with local records, using normalized name comparison (not semantic deduplication). For your own private project inventory, create known-projects.json locally with a JSON array of names; Studio combines it with the example inventory. That private file is gitignored; never commit it to a public repository. Use independent judgement to avoid duplicate concepts. No sensitive records, raw contact details, credentials or URLs in app ideas/blueprints. Generated source has standard backend validation, bounded inputs, and no internet access unless the optional Studio integrations are explicitly triggered.

## Optional free AI planning

Offline mode needs no account. If you already have an authorized OpenRouter key with free-model access, set `OPENROUTER_API_KEY` only in your private launch terminal, then run Studio from that same terminal. Do not paste a key in the browser or save it in a file or chat. Example in PowerShell (secure input via prompt, variable cleared when the terminal closes):

```powershell
$s = Read-Host "OpenRouter API key" -AsSecureString
$p = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)
try { $env:OPENROUTER_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($p) } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($p) }
python server.py --port 8091
Remove-Item Env:OPENROUTER_API_KEY -ErrorAction SilentlyContinue
```

Review provider terms/privacy first. The UI asks for consent before sending a non-sensitive idea/name to the official OpenRouter free-model router. One bounded request, no paid fallback, no tools, no arbitrary executable code. The returned JSON is validated before use; malformed/unsupported output or rate limits fail closed and offline planning still works. Free service availability and limits are not guaranteed. The API integration is verified with mock responses only, not a real live inference/key call.

Official docs: https://openrouter.ai/docs/guides/routing/routers/free-router

## Optional GitHub source publishing

Studio is restricted to the existing authorized repository `GauriGandhi200517/fullstack-ai-project-studio` and will create source only inside `generated-apps/<slug>/` on an existing branch. It never force-pushes, creates a new repo or changes its privacy. The ZIP includes a Windows launcher and draft kit; those private/unsupported files are excluded from the public source commit. GitHub account credentials are not embedded. This standalone app does not inherit Dot's connector; you must provide your own **fine-grained GitHub personal access token limited to this repository, Contents write**, via environment variable `GITHUB_TOKEN`. Use the same secure prompt pattern above, replacing the environment variable name and prompt label. Do not copy an existing connector secret or use a broad/classic token. Review token scopes and revoke when no longer needed.

Read-only preflight checks branch, visibility, current head, duplicate folder and an exact path/hash/size manifest. The UI then shows exact public/private destination; review and type the specific approval phrase. Only after that, Studio performs a new preflight and one non-force atomic commit to the approved destination. It verifies exact source artifacts and preserves unrelated sibling paths. On errors or uncertain response, check GitHub manually before retrying. Generated-app publishing is tested using a fake transport only; no externally authenticated generated-app write is claimed. Public repository source may be visible to anyone.

GitHub REST docs: https://docs.github.com/en/rest/git/commits and https://docs.github.com/en/rest/git/refs

## Upwork and Peerlist handoff (manual)

- **Upwork:** Copy editable title (≤70 chars), role (≤100), description (≤600), max five suggested skills, source URL (only after review), optional verified live link. The disclosure stays even for long ideas. Download a clear concept PNG or use an actual approved screenshot; do not post contact details, credentials, or fake client/live claims. Open your profile and use the official portfolio form; **Save as draft**, and publish personally only when ready. Studio does not save a draft or publish to Upwork.
- **Peerlist:** Copy title, tagline, About, tech tags and cover; source/live links are distinct. Open your own profile; review its duplicate project list and add manually. Studio doesn't post there.
- **Dot handoff:** Attach the generated ZIP to your own assistant if you want help verifying a project and saving an approved Upwork draft / Peerlist project. No credentials. If Dot is unavailable, the manual paths still work.
- A public portfolio is not the same as live hosting. Only include live URLs after actual verification. Manually supplied links are not verified by Studio. Common private hosts, address literals, signed/token-like query parameters, and GitHub source URL query strings/fragments are rejected; this is a local validation guard, not a network reachability check.

Official Upwork portfolio guide: https://support.upwork.com/hc/en-us/articles/360016144974-How-to-enhance-your-freelancer-profile  
Peerlist project guide: https://blog.peerlist.io/p/streamlining-your-peerlist-profile-tips-for-efficiently-adding-new-projects

## Privacy and security

Both Studio and generated apps bind **127.0.0.1 only**. Exact Host/Origin, session token on every write/analysis request, JSON size and schema limits, local-only assets and strict CSP protect the intended private workflow. No CORS, no cookies, no account passwords. The optional API secrets are read from the process environment for authorized requests only; requests/bodies are not logged. Never port-forward, tunnel or deploy these loopback servers publicly without separate authentication, threat assessment, hosting adaptation and tests. Do not enter private credentials in a blueprint or expose sensitive ideas/data in a public repo. Obvious contact/credential-shaped inputs are rejected, but automated screening is not a substitute for a manual source/privacy review.

## Verify

Run `python -m unittest discover -v` in Studio. The tests exercise blueprint validation, export, generated HTTP server and publication controls with mocked network transports. Run the optional Node DOM integration checks with python run_dom_qa.py. The public source does not include private QA logs, account inventory or generated sample archives. No live public app deployment or externally authenticated upload is claimed.
