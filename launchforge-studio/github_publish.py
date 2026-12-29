"""LaunchForge GitHub publisher (standard library; explicit approval required).

The only network destination is https://api.github.com. This module never reads
environment credentials, writes a token to disk, retries a mutation, or calls
a force-update endpoint. The application must present the returned dry-run plan
and obtain an explicit approval before it invokes commit_upload.

The existing, authorized repository is fixed. Uploads create a single commit
beneath generated-apps/<slug>/ on an existing branch. Generated files must be
UTF-8 source/text; no workflows, credentials, symlinks or binary attachments.

The optional transport hook is for deterministic testing: callable
(method, path, body=None) -> decoded JSON dict. Tests must not make real calls.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import ssl
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import (
    HTTPRedirectHandler, HTTPSHandler, ProxyHandler, Request, build_opener,
)

OWNER = "GauriGandhi200517"
REPO = "fullstack-ai-project-studio"
DEFAULT_BRANCH = "main"
PREFIX = "generated-apps"
API_ORIGIN = "https://api.github.com"
API_VERSION = "2022-11-28"
MAX_FILES = 50
MAX_FILE_BYTES = 128 * 1024
MAX_TOTAL_BYTES = 1024 * 1024
MAX_RESPONSE = 8 * 1024 * 1024
TIMEOUT_SECONDS = 15
ALLOWED_EXTENSIONS = {
    "py", "js", "mjs", "cjs", "html", "css", "md", "json", "txt",
    "csv", "svg", "toml", "yaml", "yml",
}
_BLOCKED_FILE_PARTS = {
    "secrets", "secret", "credentials", "credential", "private-key",
    "private_key", "api-key", "api_key", "token", "tokens", "password",
    "passwords", "node_modules", "__pycache__", "workflows", "hooks",
    "dockerfile", "docker-compose", "compose", "id_rsa", "id_ed25519",
}
_RESERVED_WINDOWS = {
    "con", "prn", "aux", "nul", *("com" + str(i) for i in range(1, 10)),
    *("lpt" + str(i) for i in range(1, 10)),
}
_SECRET_PATTERN = re.compile(
    r"(?i)(?:github_pat_[a-z0-9_]{20,}|gh[pousr]_[a-z0-9]{20,}|"
    r"sk-(?:proj-|or-v1-)?[a-z0-9_-]{20,}|"
    r"AIza[a-z0-9_-]{35}|"
    r"(?:AKIA|ASIA)[A-Z0-9]{16}|"
    r"-----BEGIN [A-Z ]*(?:PRIVATE KEY|PRIVATE PGP KEY)-----|"
    r"(?:api[_ -]?key|access[_ -]?token|secret[_ -]?key|password)\s*[:=]\s*[\"'][^\"'\r\n]{12,}[\"'])"
)
_SHA_RE = re.compile(r"[a-f0-9]{40}\Z")
_DIGEST_RE = re.compile(r"[a-f0-9]{64}\Z")
_TOKEN_RE = re.compile(r"github_pat_[A-Za-z0-9_]{20,250}\Z")
_PATH_SEGMENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z")
_BRANCH_SEGMENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z")


class PublishError(Exception):
    """Safe user-facing publisher failure. No credentials or response body."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


Transport = Callable[[str, str, dict[str, Any] | None], dict[str, Any]]


def _error_for_status(status: int) -> str:
    return {
        401: "GitHub authentication failed. Use a valid fine-grained access token.",
        403: "GitHub denied permission. Check repository Contents access or rate limits.",
        404: "GitHub resource not found. Check the authorized repository and branch.",
        409: "GitHub reported a conflict. No force update is allowed.",
        422: "GitHub rejected the request. No force update is allowed.",
        429: "GitHub rate limit reached. Stop and retry later only after checking the repository.",
        301: "GitHub redirected the request. Redirects are disabled.",
        302: "GitHub redirected the request. Redirects are disabled.",
        303: "GitHub redirected the request. Redirects are disabled.",
        307: "GitHub redirected the request. Redirects are disabled.",
        308: "GitHub redirected the request. Redirects are disabled.",
    }.get(status, "GitHub request failed. Review the repository before attempting another upload.")


def _transport(token: str) -> Transport:
    # HTTPS-only, standard public CA validation, no redirects or environment
    # proxies. Avoid any unverified intermediary seeing credentials.
    opener = build_opener(
        ProxyHandler({}), HTTPSHandler(context=ssl.create_default_context()),
        _NoRedirect(),
    )

    def request(method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        if method not in {"GET", "POST", "PATCH"}:
            raise PublishError("Unsupported GitHub operation.")
        if not isinstance(path, str) or not path.startswith("/repos/") or path.startswith("//") or "\\" in path:
            raise PublishError("Invalid GitHub API path.")
        data = None if body is None else json.dumps(body, ensure_ascii=True, allow_nan=False).encode("utf-8")
        req = Request(API_ORIGIN + path, data=data, method=method, headers={
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + token,
            "X-GitHub-Api-Version": API_VERSION,
            "Content-Type": "application/json",
            "User-Agent": "LaunchForge-Studio",
        })
        try:
            with opener.open(req, timeout=TIMEOUT_SECONDS) as response:
                if response.geturl() != API_ORIGIN + path:
                    raise PublishError("GitHub redirected the request. Redirects are disabled.")
                raw = response.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise PublishError("GitHub response was too large for a safe verification.")
            value = json.loads(raw)
            if type(value) is not dict:
                raise PublishError("GitHub returned an unexpected response.")
            return value
        except HTTPError as exc:
            # Never read or display error bodies; they may echo credentials or input.
            status = exc.code
            exc.close()
            raise PublishError(_error_for_status(status)) from None
        except PublishError:
            raise
        except (URLError, OSError, TimeoutError, ValueError, TypeError):
            raise PublishError("GitHub connection or response failed. Check the repository before retrying.") from None

    return request


def _call(request: Transport, method: str, path: str, body=None) -> dict[str, Any]:
    try:
        result = request(method, path, body)
    except PublishError:
        raise
    except Exception:
        # Keep unexpected transport exceptions private, especially URLs and headers.
        raise PublishError("GitHub request failed. Check the repository before retrying.") from None
    if type(result) is not dict:
        raise PublishError("GitHub returned an unexpected response.")
    return result


def _token(value: str) -> None:
    if type(value) is not str or not _TOKEN_RE.fullmatch(value):
        raise PublishError("Provide a fine-grained GitHub access token (github_pat_...) for this repository. It is never saved.")


def _destination(owner: str, repo: str, branch: str, slug: str) -> tuple[str, str, str, str]:
    if type(owner) is not str or type(repo) is not str or owner.casefold() != OWNER.casefold() or repo.casefold() != REPO.casefold():
        raise PublishError("LaunchForge can publish only to the authorized existing repository: " + OWNER + "/" + REPO + ".")
    if (
        type(branch) is not str or not 1 <= len(branch) <= 160
        or ".." in branch or "@{" in branch
        or any(
            not _BRANCH_SEGMENT.fullmatch(segment)
            or segment.endswith(".") or segment.lower().endswith(".lock")
            for segment in branch.split("/")
        )
    ):
        raise PublishError("Invalid existing branch name.")
    if (
        type(slug) is not str or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}[a-z0-9]|[a-z0-9]", slug)
        or "--" in slug or slug.lower() in _RESERVED_WINDOWS
    ):
        raise PublishError("Invalid project slug. Use 1–64 lowercase letters, digits and hyphens.")
    return OWNER, REPO, branch, slug


def _files(files: dict[str, str], token: str) -> dict[str, bytes]:
    if type(files) is not dict or not 1 <= len(files) <= MAX_FILES:
        raise PublishError("Provide between 1 and 50 generated text files.")
    output: dict[str, bytes] = {}
    canonical: set[str] = set()
    total = 0
    for path, value in files.items():
        if type(path) is not str or not 1 <= len(path) <= 240:
            raise PublishError("Invalid generated source path.")
        parts = path.split("/")
        if len(parts) > 5:
            raise PublishError("Generated path is too deeply nested.")
        for part in parts:
            if (
                not _PATH_SEGMENT.fullmatch(part) or ".." in part
                or part.endswith(".") or part.lower().endswith(".lock")
                or part.casefold() in _BLOCKED_FILE_PARTS
                or part.split(".")[0].casefold() in _RESERVED_WINDOWS
                or part.split(".")[0].casefold() in _BLOCKED_FILE_PARTS
            ):
                raise PublishError("Generated files must use safe relative source paths; hidden, credential and workflow files are blocked.")
        filename = parts[-1]
        if "." not in filename or filename.rsplit(".", 1)[-1].lower() not in ALLOWED_EXTENSIONS:
            raise PublishError("Only supported UTF-8 source and documentation files can be uploaded.")
        low = path.casefold()
        if low in canonical:
            raise PublishError("Duplicate generated file path.")
        canonical.add(low)
        if type(value) is not str:
            raise PublishError("Only UTF-8 text files can be published.")
        if any(ord(c) < 32 and c not in "\t\r\n" for c in value) or "\x7f" in value:
            raise PublishError("Generated text contains unsupported control characters.")
        if token in value or _SECRET_PATTERN.search(value):
            raise PublishError("Generated source appears to contain a credential. Remove it before publication.")
        try:
            data = value.encode("utf-8", errors="strict")
        except UnicodeError:
            raise PublishError("Generated source must be valid UTF-8 text.") from None
        if len(data) > MAX_FILE_BYTES:
            raise PublishError("A generated file exceeds 128 KiB.")
        total += len(data)
        if total > MAX_TOTAL_BYTES:
            raise PublishError("Generated source exceeds the 1 MiB upload limit.")
        output[path] = data
    for candidate in canonical:
        parts = candidate.split("/")
        if any("/".join(parts[:i]) in canonical for i in range(1, len(parts))):
            raise PublishError("Generated file and directory paths conflict.")
    return dict(sorted(output.items()))


def _base(owner: str, repo: str) -> str:
    return "/repos/" + quote(owner, safe="") + "/" + quote(repo, safe="")


def _ref_path(base: str, branch: str, singular: bool = True) -> str:
    return base + ("/git/ref/heads/" if singular else "/git/refs/heads/") + quote(branch, safe="/")


def _sha(value: Any) -> str:
    if type(value) is not str or not _SHA_RE.fullmatch(value):
        raise PublishError("GitHub returned an invalid Git object identifier.")
    return value


def _head(request: Transport, base: str, branch: str) -> str:
    ref = _call(request, "GET", _ref_path(base, branch))
    obj = ref.get("object")
    if ref.get("ref") != "refs/heads/" + branch or type(obj) is not dict or obj.get("type") != "commit":
        raise PublishError("GitHub did not return the exact requested branch.")
    return _sha(obj.get("sha"))


def _commit_tree(request: Transport, base: str, head: str) -> dict[str, Any]:
    commit = _call(request, "GET", base + "/git/commits/" + head)
    if _sha(commit.get("sha")) != head or type(commit.get("tree")) is not dict:
        raise PublishError("GitHub returned an unexpected commit.")
    _sha(commit["tree"].get("sha"))
    return commit


def _tree(request: Transport, base: str, sha: str, *, recursive: bool = False) -> list[dict[str, Any]]:
    response = _call(request, "GET", base + "/git/trees/" + sha + ("?recursive=1" if recursive else ""))
    if _sha(response.get("sha")) != sha or response.get("truncated") is not False or type(response.get("tree")) is not list:
        raise PublishError("GitHub tree is incomplete or invalid; safe publication cannot be verified.")
    entries = response["tree"]
    if len(entries) > 100_000 or any(type(e) is not dict or type(e.get("path")) is not str for e in entries):
        raise PublishError("GitHub tree is incomplete or invalid; safe publication cannot be verified.")
    return entries


def _lookup(entries: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    matching = [e for e in entries if e["path"].casefold() == name.casefold()]
    if not matching:
        return None
    if len(matching) != 1 or matching[0]["path"] != name:
        raise PublishError("Repository contains a case-conflicting project path. Nothing was overwritten.")
    return matching[0]


def _target_entry(request: Transport, base: str, root_tree: str, slug: str) -> dict[str, Any] | None:
    parent = _lookup(_tree(request, base, root_tree), PREFIX)
    if parent is None:
        return None
    if parent.get("type") != "tree" or parent.get("mode") != "040000":
        raise PublishError("The intended project parent is not an ordinary Git directory. Nothing was overwritten.")
    return _lookup(_tree(request, base, _sha(parent.get("sha"))), slug)


def _repo_visibility(request: Transport, base: str, owner: str, repo: str) -> str:
    result = _call(request, "GET", base)
    if type(result.get("full_name")) is not str or result["full_name"].casefold() != (owner + "/" + repo).casefold():
        raise PublishError("GitHub did not return the authorized repository.")
    if result.get("archived") or result.get("disabled"):
        raise PublishError("The authorized repository is archived or disabled.")
    if type(result.get("private")) is not bool:
        raise PublishError("GitHub did not confirm the repository visibility.")
    visibility = result.get("visibility")
    if visibility not in ("public", "private", "internal"):
        visibility = "private" if result["private"] else "public"
    if (visibility == "public") == result["private"]:
        raise PublishError("GitHub reported inconsistent repository visibility.")
    permissions = result.get("permissions")
    if type(permissions) is dict and permissions.get("push") is False:
        raise PublishError("The token cannot push repository contents.")
    return visibility


def _digest(plan: dict[str, Any]) -> str:
    # Ensure portable deterministic canonical JSON and bind visibility, branch,
    # content, exact path and current base commit/tree. It is a confirmation
    # binding, not an authorization secret; the token never appears in a plan.
    core = {k: v for k, v in plan.items() if k != "approval_digest"}
    return hashlib.sha256(json.dumps(core, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


def _build_plan(request: Transport, owner: str, repo: str, branch: str, slug: str,
                files: dict[str, bytes], *, allow_existing: bool = False) -> tuple[dict[str, Any], dict[str, Any] | None]:
    base = _base(owner, repo)
    visibility = _repo_visibility(request, base, owner, repo)
    head = _head(request, base, branch)
    commit = _commit_tree(request, base, head)
    root_tree = _sha(commit["tree"]["sha"])
    entry = _target_entry(request, base, root_tree, slug)
    if entry is not None and not allow_existing:
        raise PublishError("A project already exists at " + PREFIX + "/" + slug + ". Choose a new slug; nothing was overwritten.")
    plan = {
        "owner": owner,
        "repo": repo,
        "branch": branch,
        "slug": slug,
        "target": PREFIX + "/" + slug,
        "head_sha": head,
        "tree_sha": root_tree,
        "visibility": visibility,
        "file_count": len(files),
        "total_bytes": sum(len(data) for data in files.values()),
        "manifest": [
            {"path": path, "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
            for path, data in files.items()
        ],
        "html_url": "https://github.com/" + owner + "/" + repo + "/tree/" + quote(branch, safe="/") + "/" + PREFIX + "/" + slug,
    }
    plan["approval_digest"] = _digest(plan)
    return plan, entry


def plan_upload(owner: str, repo: str, branch: str, slug: str,
                files: dict[str, str], token: str, *, transport: Transport | None = None) -> dict[str, Any]:
    """Read-only dry run; obtain separate user approval of returned exact plan."""
    owner, repo, branch, slug = _destination(owner, repo, branch, slug)
    _token(token)
    contents = _files(files, token)
    request = transport if transport is not None else _transport(token)
    plan, _ = _build_plan(request, owner, repo, branch, slug, contents)
    return plan


def _git_blob_sha(data: bytes) -> str:
    # Git's existing SHA-1 object ID protocol; SHA-256 binds the approved
    # manifest independently. This is not a password or security hash.
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data, usedforsecurity=False).hexdigest()


def _entries_except(entries: list[dict[str, Any]], excluded: str) -> dict[str, tuple[str, str, str]]:
    result = {}
    for e in entries:
        path = e["path"]
        if path == excluded:
            continue
        if path in result or type(e.get("type")) is not str or type(e.get("mode")) is not str:
            raise PublishError("GitHub tree contains unexpected entries.")
        result[path] = (e["type"], e["mode"], _sha(e.get("sha")))
    return result


def _verify_preservation(request: Transport, base: str, base_tree: str, new_tree: str, slug: str) -> None:
    """Independently verify unchanged old root entries and sibling projects."""
    old_entries = _tree(request, base, base_tree)
    new_entries = _tree(request, base, new_tree)
    if _entries_except(old_entries, PREFIX) != _entries_except(new_entries, PREFIX):
        raise PublishError("GitHub tree changed unrelated repository entries. The branch was not updated.")
    old_parent = _lookup(old_entries, PREFIX)
    new_parent = _lookup(new_entries, PREFIX)
    if new_parent is None or new_parent.get("type") != "tree" or new_parent.get("mode") != "040000":
        raise PublishError("GitHub tree did not preserve the generated project directory.")
    old_children = [] if old_parent is None else _tree(request, base, _sha(old_parent.get("sha")))
    new_children = _tree(request, base, _sha(new_parent.get("sha")))
    if _entries_except(old_children, slug) != _entries_except(new_children, slug):
        raise PublishError("GitHub tree changed unrelated generated projects. The branch was not updated.")


def _verify_target(request: Transport, base: str, root_tree: str, slug: str, files: dict[str, bytes]) -> None:
    entry = _target_entry(request, base, root_tree, slug)
    if entry is None or entry.get("type") != "tree" or entry.get("mode") != "040000":
        raise PublishError("GitHub did not verify the intended generated directory.")
    expected = {path: _git_blob_sha(data) for path, data in files.items()}
    actual = {}
    expected_dirs = {"/".join(path.split("/")[:i]) for path in files for i in range(1, len(path.split("/")))}
    seen_dirs = set()
    for leaf in _tree(request, base, _sha(entry.get("sha")), recursive=True):
        path = leaf["path"]
        kind, mode = leaf.get("type"), leaf.get("mode")
        if kind == "tree" and mode == "040000":
            if path in seen_dirs or path not in expected_dirs:
                raise PublishError("GitHub tree verification found an unexpected directory.")
            seen_dirs.add(path)
            continue
        if kind != "blob" or mode != "100644" or path in actual:
            raise PublishError("GitHub tree verification found an unexpected generated entry.")
        actual[path] = _sha(leaf.get("sha"))
    if actual != expected or seen_dirs != expected_dirs:
        raise PublishError("GitHub tree content does not match the approved source manifest.")


def _message(slug: str, approval_digest: str) -> str:
    return "LaunchForge: add " + slug + "\n\nLaunchForge approval digest: " + approval_digest


def _verified_result(plan: dict[str, Any], commit_sha: str, status: str) -> dict[str, Any]:
    return {
        "status": status,
        "commit_sha": commit_sha,
        "html_url": plan["html_url"],
        "commit_url": "https://github.com/" + plan["owner"] + "/" + plan["repo"] + "/commit/" + commit_sha,
        "target": plan["target"],
        "file_count": plan["file_count"],
        "visibility": plan["visibility"],
        "approval_digest": plan["approval_digest"],
    }


def _commit_parent_is(commit: dict[str, Any], parent: str) -> bool:
    parents = commit.get("parents")
    return type(parents) is list and len(parents) == 1 and type(parents[0]) is dict and parents[0].get("sha") == parent


def _validate_approved(approved: dict[str, Any], fresh: dict[str, Any]) -> None:
    if type(approved) is not dict or set(approved) != set(fresh):
        raise PublishError("A complete approved upload plan is required. Run preflight and review the target again.")
    value = approved.get("approval_digest")
    if type(value) is not str or not _DIGEST_RE.fullmatch(value):
        raise PublishError("Invalid upload approval. Run preflight and review the target again.")
    try:
        expected = _digest(approved)
    except (TypeError, ValueError, RecursionError):
        raise PublishError("Invalid upload approval. Run preflight and review the target again.") from None
    if not hmac.compare_digest(value, expected):
        raise PublishError("Approved upload details were modified. Run a new preflight.")


def commit_upload(owner: str, repo: str, branch: str, slug: str,
                  files: dict[str, str], token: str, plan: dict[str, Any] | str,
                  *, transport: Transport | None = None) -> dict[str, Any]:
    """Commit exact explicitly approved plan, with fresh verification.

    An unchanged branch and empty target are required before mutations. If the
    same approved plan already landed as the current branch head, return a
    verified existing result without making a second mutation. Never accept
    a changed branch, visibility, target, or file manifest. No automatic
    retry is performed if a mutation fails or times out.
    """
    owner, repo, branch, slug = _destination(owner, repo, branch, slug)
    _token(token)
    contents = _files(files, token)
    request = transport if transport is not None else _transport(token)
    fresh, existing = _build_plan(request, owner, repo, branch, slug, contents, allow_existing=True)
    base = _base(owner, repo)

    if type(plan) is str:
        # Convenience for clients using a digest only: only a fresh unchanged
        # plan can be authorized, never an existing project or uncertain retry.
        if not _DIGEST_RE.fullmatch(plan) or not hmac.compare_digest(plan, fresh["approval_digest"]):
            raise PublishError("The approved target, files or branch changed. Run preflight and approve the new plan.")
        approved = fresh
    else:
        _validate_approved(plan, fresh)
        approved = plan

    digest = approved["approval_digest"]
    if existing is not None:
        if type(plan) is str or fresh["visibility"] != approved["visibility"]:
            raise PublishError("A project already exists at the target. Nothing was overwritten.")
        # Compare every approval field other than the original branch head/tree
        # and derived approval hash. Then verify the current head carries our
        # exact digest and is a direct child of the base approved earlier.
        stable_keys = set(fresh) - {"head_sha", "tree_sha", "approval_digest"}
        if any(approved[k] != fresh[k] for k in stable_keys):
            raise PublishError("A project already exists and differs from the approved plan. Nothing was overwritten.")
        parent = _sha(approved.get("head_sha"))
        _sha(approved.get("tree_sha"))
        current = _commit_tree(request, base, fresh["head_sha"])
        if current.get("message") != _message(slug, digest) or not _commit_parent_is(current, parent):
            raise PublishError("A project already exists at the target. No duplicate upload was attempted.")
        _verify_target(request, base, fresh["tree_sha"], slug, contents)
        return _verified_result(approved, fresh["head_sha"], "already_verified")

    if approved != fresh:
        raise PublishError("The approved target, files or branch changed. Run preflight and approve the new plan.")

    # Re-read the branch just before preparing objects. All writes below are
    # content-addressed Git objects until the one non-force branch update.
    if _head(request, base, branch) != fresh["head_sha"]:
        raise PublishError("The branch changed during preflight. No upload was attempted.")

    entries = []
    for path, data in contents.items():
        result = _call(request, "POST", base + "/git/blobs", {
            "content": base64.b64encode(data).decode("ascii"), "encoding": "base64",
        })
        returned_sha = _sha(result.get("sha"))
        if returned_sha != _git_blob_sha(data):
            raise PublishError("GitHub blob verification failed. The branch was not updated.")
        entries.append({
            "path": fresh["target"] + "/" + path,
            "mode": "100644",
            "type": "blob",
            "sha": returned_sha,
        })
    new_tree = _sha(_call(request, "POST", base + "/git/trees", {
        "base_tree": fresh["tree_sha"], "tree": entries,
    }).get("sha"))
    _verify_target(request, base, new_tree, slug, contents)
    _verify_preservation(request, base, fresh["tree_sha"], new_tree, slug)
    commit_obj = _call(request, "POST", base + "/git/commits", {
        "message": _message(slug, digest), "tree": new_tree, "parents": [fresh["head_sha"]],
    })
    new_commit = _sha(commit_obj.get("sha"))
    checked = _commit_tree(request, base, new_commit)
    if (
        checked.get("message") != _message(slug, digest)
        or not _commit_parent_is(checked, fresh["head_sha"])
        or _sha(checked["tree"].get("sha")) != new_tree
    ):
        raise PublishError("GitHub commit verification failed. The branch was not updated.")

    if _repo_visibility(request, base, owner, repo) != fresh["visibility"]:
        raise PublishError("Repository visibility changed. No branch update was attempted.")
    if _head(request, base, branch) != fresh["head_sha"]:
        raise PublishError("The branch moved while the commit was prepared. No branch update was attempted.")

    # GitHub REST refs has no compare-and-swap parameter. Checking the exact
    # head immediately before this one non-force PATCH sharply limits races;
    # a concurrent fast-forward/branch protection rejection is never bypassed.
    # If update response is lost or uncertain, verify using one read instead
    # of attempting another mutation.
    try:
        result = _call(request, "PATCH", _ref_path(base, branch, singular=False), {
            "sha": new_commit, "force": False,
        })
        obj = result.get("object")
        if result.get("ref") != "refs/heads/" + branch or type(obj) is not dict or obj.get("type") != "commit" or obj.get("sha") != new_commit:
            raise PublishError("GitHub returned an unexpected branch-update response.")
    except PublishError:
        try:
            verified = _head(request, base, branch)
        except PublishError:
            verified = None
        if verified != new_commit:
            raise PublishError("The branch update could not be verified. Check GitHub before retrying; no duplicate update was attempted.") from None
        return _verified_result(fresh, new_commit, "verified")

    if _head(request, base, branch) != new_commit:
        raise PublishError("The branch update could not be verified. Check GitHub before retrying; no duplicate update was attempted.")
    return _verified_result(fresh, new_commit, "verified")
