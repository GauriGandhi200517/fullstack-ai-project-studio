"""Offline mock tests for the GitHub publisher; no network, accounts or writes."""
from __future__ import annotations

import base64
import copy
import hashlib
import json
import unittest
from urllib.error import HTTPError
from unittest.mock import patch

import github_publish as g


OWNER, REPO, BRANCH, SLUG = g.OWNER, g.REPO, "main", "test-demo"
ROOT = "/repos/" + OWNER + "/" + REPO
# Deliberately fake token, split so static secret scanners never mistake it
# for a live credential. The production publisher never stores it.
TOKEN = "github_" + "pat_" + "x" * 30
FILES = {"README.md": "# Test\n", "src/app.py": "print('hello')\n", "src/web/index.html": "<h1>Hi</h1>\n"}


def fake_hash(obj):
    return hashlib.sha1(json.dumps(obj, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()


class FakeGitHub:
    """Stateful API model: Git trees, immutable objects and non-force refs."""
    def __init__(self):
        self.calls = []
        self.blobs = {}
        self.trees = {}
        self.commits = {}
        self.branches = {}
        self.public = True
        self.fail_on_patch = False
        self.patch_then_disconnect = False
        self.concurrent = None
        self.bad_blob = False
        self.bad_tree = False
        self.corrupt_unrelated = False
        self.corrupt_sibling = False
        self.deny_push = False
        self.truncated = False
        self.archived = False
        self.bad_ref = False
        self.preexisting = {
            "README.md": self.store_blob(b"Existing README"),
            "generated-apps/old-project/index.html": self.store_blob(b"Old project"),
            "unrelated/file.txt": self.store_blob(b"Keep this file"),
        }
        tree = self.make_tree(self.preexisting)
        head = self.make_commit("Initial", tree, [])
        self.branches["main"] = head

    def store_blob(self, data):
        sha = g._git_blob_sha(data)
        self.blobs[sha] = data
        return sha

    def make_tree(self, flat):
        grouped = {}
        leaves = []
        for path, sha in sorted(flat.items()):
            prefix, *rest = path.split("/", 1)
            if rest:
                grouped.setdefault(prefix, {})[rest[0]] = sha
            else:
                leaves.append({"path": path, "sha": sha, "type": "blob", "mode": "100644"})
        for name, subtree in sorted(grouped.items()):
            leaves.append({"path": name, "sha": self.make_tree(subtree), "type": "tree", "mode": "040000"})
        leaves.sort(key=lambda v: v["path"])
        sha = fake_hash(leaves)
        self.trees[sha] = leaves
        return sha

    def flatten(self, tree, prefix=""):
        out = {}
        for entry in self.trees[tree]:
            path = prefix + entry["path"]
            if entry["type"] == "tree":
                out.update(self.flatten(entry["sha"], path + "/"))
            else:
                out[path] = entry["sha"]
        return out

    def recursive(self, tree, prefix=""):
        out = []
        for entry in self.trees[tree]:
            item = dict(entry)
            item["path"] = prefix + item["path"]
            out.append(item)
            if entry["type"] == "tree":
                out.extend(self.recursive(entry["sha"], item["path"] + "/"))
        return out

    def make_commit(self, message, tree, parents):
        obj = {"message": message, "tree": {"sha": tree}, "parents": [{"sha": p} for p in parents]}
        sha = fake_hash(obj)
        obj["sha"] = sha
        self.commits[sha] = obj
        return sha

    def replace_head(self, branch="main", *, flat=None):
        old = self.branches[branch]
        tree = self.make_tree(self.flatten(self.commits[old]["tree"]["sha"]) if flat is None else flat)
        sha = self.make_commit("Concurrent change", tree, [old])
        self.branches[branch] = sha
        return sha

    def __call__(self, method, path, body=None):
        self.calls.append((method, path, copy.deepcopy(body)))
        if not path.startswith(ROOT):
            raise AssertionError("unexpected target")
        sub = path[len(ROOT):]
        if method == "GET" and sub == "":
            return {
                "full_name": OWNER + "/" + REPO, "private": not self.public,
                "visibility": "public" if self.public else "private",
                "archived": self.archived, "disabled": False, "permissions": {"push": not self.deny_push},
            }
        if method == "GET" and sub.startswith("/git/ref/heads/"):
            branch = sub.removeprefix("/git/ref/heads/")
            sha = self.branches.get(branch)
            if sha is None:
                raise g.PublishError("not found")
            return {
                "ref": "refs/heads/" + branch if not self.bad_ref else "refs/heads/wrong",
                "object": {"sha": sha, "type": "commit"},
            }
        if method == "GET" and sub.startswith("/git/commits/"):
            return copy.deepcopy(self.commits[sub.removeprefix("/git/commits/")])
        if method == "GET" and sub.startswith("/git/trees/"):
            raw = sub.removeprefix("/git/trees/")
            sha, *_ = raw.split("?")
            items = self.recursive(sha) if "?" in raw else self.trees[sha]
            return {"sha": sha, "tree": copy.deepcopy(items), "truncated": self.truncated}
        if method == "POST" and sub == "/git/blobs":
            if sorted(body) != ["content", "encoding"] or body["encoding"] != "base64":
                raise AssertionError("wrong blob payload")
            sha = self.store_blob(base64.b64decode(body["content"], validate=True))
            return {"sha": "1" * 40 if self.bad_blob else sha}
        if method == "POST" and sub == "/git/trees":
            flat = self.flatten(body["base_tree"])
            for entry in body["tree"]:
                if entry["mode"] != "100644" or entry["type"] != "blob" or entry["path"] in flat:
                    raise AssertionError("unsafe tree payload")
                flat[entry["path"]] = entry["sha"]
            if self.bad_tree:
                flat[g.PREFIX + "/" + SLUG + "/unexpected.txt"] = self.store_blob(b"unexpected")
            if self.corrupt_unrelated:
                flat["README.md"] = self.store_blob(b"corrupted unrelated")
            if self.corrupt_sibling:
                flat["generated-apps/old-project/index.html"] = self.store_blob(b"corrupted sibling")
            sha = self.make_tree(flat)
            return {"sha": sha}
        if method == "POST" and sub == "/git/commits":
            sha = self.make_commit(body["message"], body["tree"], body["parents"])
            if self.concurrent == "after_commit":
                self.replace_head()
            return copy.deepcopy(self.commits[sha])
        if method == "PATCH" and sub.startswith("/git/refs/heads/"):
            branch = sub.removeprefix("/git/refs/heads/")
            if set(body) != {"sha", "force"} or body["force"] is not False:
                raise AssertionError("force prohibited")
            if self.fail_on_patch:
                raise g.PublishError("branch protected")
            new = body["sha"]
            if self.commits[new]["parents"] != [{"sha": self.branches[branch]}]:
                raise g.PublishError("not a fast-forward")
            self.branches[branch] = new
            if self.patch_then_disconnect:
                raise RuntimeError("connection lost")
            return {"ref": "refs/heads/" + branch, "object": {"sha": new, "type": "commit"}}
        raise AssertionError("unexpected API request " + method + " " + sub)

    def mutations(self):
        return [c for c in self.calls if c[0] != "GET"]


class PublisherTests(unittest.TestCase):
    def setUp(self):
        self.api = FakeGitHub()

    def plan(self, files=FILES, branch=BRANCH, slug=SLUG, **overrides):
        params = dict(owner=OWNER, repo=REPO, branch=branch, slug=slug, files=files, token=TOKEN, transport=self.api)
        params.update(overrides)
        return g.plan_upload(**params)

    def publish(self, plan, files=FILES, branch=BRANCH, slug=SLUG):
        return g.commit_upload(OWNER, REPO, branch, slug, files, TOKEN, plan, transport=self.api)

    def test_plan_readonly_and_binds_all(self):
        plan = self.plan()
        self.assertEqual([], self.api.mutations())
        self.assertEqual("generated-apps/test-demo", plan["target"])
        self.assertEqual("public", plan["visibility"])
        self.assertEqual(3, plan["file_count"])
        self.assertEqual(self.api.branches[BRANCH], plan["head_sha"])
        self.assertEqual(g._digest(plan), plan["approval_digest"])
        self.assertNotIn(TOKEN, json.dumps(plan))
        self.assertEqual(["README.md", "src/app.py", "src/web/index.html"], [v["path"] for v in plan["manifest"]])
        self.assertEqual(hashlib.sha256(FILES["README.md"].encode()).hexdigest(), plan["manifest"][0]["sha256"])

    def test_success_preserves_unrelated_content_atomic(self):
        plan = self.plan()
        old_head = plan["head_sha"]
        result = self.publish(plan)
        self.assertEqual("verified", result["status"])
        self.assertEqual(result["commit_sha"], self.api.branches[BRANCH])
        new = self.api.commits[result["commit_sha"]]
        self.assertEqual([{"sha": old_head}], new["parents"])
        final = self.api.flatten(new["tree"]["sha"])
        for path, sha in self.api.preexisting.items():
            self.assertEqual(sha, final[path])
        for path, txt in FILES.items():
            self.assertEqual(g._git_blob_sha(txt.encode()), final[plan["target"] + "/" + path])
        self.assertEqual(["POST"] * 5 + ["PATCH"], [c[0] for c in self.api.mutations()])
        self.assertEqual({"sha": result["commit_sha"], "force": False}, self.api.mutations()[-1][2])

    def test_missing_approval_fails_before_writes(self):
        with self.assertRaises(g.PublishError):
            self.publish({})
        self.assertEqual([], self.api.mutations())

    def test_modified_approval_fails_before_writes(self):
        plan = self.plan()
        plan["file_count"] = 9
        with self.assertRaises(g.PublishError):
            self.publish(plan)
        self.assertEqual([], self.api.mutations())

    def test_changed_source_rejected_before_writes(self):
        plan = self.plan()
        with self.assertRaises(g.PublishError):
            self.publish(plan, files=FILES | {"README.md": "# changed"})
        self.assertEqual([], self.api.mutations())

    def test_changed_visibility_rejected_before_writes(self):
        plan = self.plan()
        self.api.public = False
        with self.assertRaises(g.PublishError):
            self.publish(plan)
        self.assertEqual([], self.api.mutations())

    def test_concurrent_head_before_start(self):
        plan = self.plan()
        self.api.replace_head()
        with self.assertRaises(g.PublishError):
            self.publish(plan)
        self.assertEqual([], self.api.mutations())

    def test_concurrent_head_after_objects(self):
        plan = self.plan()
        self.api.concurrent = "after_commit"
        with self.assertRaisesRegex(g.PublishError, "branch moved"):
            self.publish(plan)
        self.assertFalse(any(c[0] == "PATCH" for c in self.api.calls))

    def test_duplicate_project_fails_preflight(self):
        with self.assertRaisesRegex(g.PublishError, "already exists"):
            self.plan(slug="old-project")
        self.assertEqual([], self.api.mutations())

    def test_case_conflicting_project_fails(self):
        self.api.replace_head(flat=self.api.preexisting | {"generated-apps/Test-Demo/app.py": self.api.store_blob(b"old")})
        with self.assertRaisesRegex(g.PublishError, "case-conflicting"):
            self.plan()
        self.assertEqual([], self.api.mutations())

    def test_no_overwrite_when_target_created_after_plan(self):
        plan = self.plan()
        self.api.replace_head(flat=self.api.preexisting | {"generated-apps/test-demo/app.py": self.api.store_blob(b"someone else")})
        with self.assertRaises(g.PublishError):
            self.publish(plan)
        self.assertEqual([], self.api.mutations())

    def test_idempotent_retry_is_readonly(self):
        plan = self.plan()
        result = self.publish(plan)
        before = len(self.api.mutations())
        retry = self.publish(plan)
        self.assertEqual("already_verified", retry["status"])
        self.assertEqual(result["commit_sha"], retry["commit_sha"])
        self.assertEqual(before, len(self.api.mutations()))

    def test_uncertain_patch_verify_only(self):
        plan = self.plan()
        self.api.patch_then_disconnect = True
        result = self.publish(plan)
        self.assertEqual("verified", result["status"])
        self.assertEqual(result["commit_sha"], self.api.branches[BRANCH])
        self.assertEqual(1, sum(c[0] == "PATCH" for c in self.api.calls))

    def test_rejected_patch_never_force_or_retry(self):
        plan = self.plan()
        self.api.fail_on_patch = True
        with self.assertRaisesRegex(g.PublishError, "could not be verified"):
            self.publish(plan)
        self.assertEqual(plan["head_sha"], self.api.branches[BRANCH])
        self.assertEqual(1, sum(c[0] == "PATCH" for c in self.api.calls))

    def test_blob_content_mismatch_prevents_ref_write(self):
        plan = self.plan()
        self.api.bad_blob = True
        with self.assertRaisesRegex(g.PublishError, "blob verification failed"):
            self.publish(plan)
        self.assertFalse(any(c[0] == "PATCH" for c in self.api.calls))

    def test_tree_content_mismatch_prevents_ref_write(self):
        plan = self.plan()
        self.api.bad_tree = True
        with self.assertRaisesRegex(g.PublishError, "tree content"):
            self.publish(plan)
        self.assertFalse(any(c[0] == "PATCH" for c in self.api.calls))

    def test_unrelated_change_rejected_before_ref_update(self):
        plan = self.plan()
        self.api.corrupt_unrelated = True
        with self.assertRaisesRegex(g.PublishError, "unrelated repository entries"):
            self.publish(plan)
        self.assertFalse(any(c[0] == "PATCH" for c in self.api.calls))

    def test_existing_sibling_change_rejected_before_ref_update(self):
        plan = self.plan()
        self.api.corrupt_sibling = True
        with self.assertRaisesRegex(g.PublishError, "unrelated generated projects"):
            self.publish(plan)
        self.assertFalse(any(c[0] == "PATCH" for c in self.api.calls))

    def test_wrong_repo_and_nonexistent_branch(self):
        with self.assertRaises(g.PublishError):
            self.plan(owner="another")
        self.assertEqual([], self.api.calls)
        with self.assertRaises(g.PublishError):
            self.plan(branch="nonexistent")
        self.assertEqual([], self.api.mutations())

    def test_truncated_tree_fails_closed(self):
        self.api.truncated = True
        with self.assertRaisesRegex(g.PublishError, "incomplete"):
            self.plan()
        self.assertEqual([], self.api.mutations())

    def test_invalid_ref_rejected(self):
        self.api.bad_ref = True
        with self.assertRaises(g.PublishError):
            self.plan()
        self.assertEqual([], self.api.mutations())

    def test_permission_or_archive_rejected(self):
        self.api.deny_push = True
        with self.assertRaises(g.PublishError):
            self.plan()
        self.api.deny_push = False
        self.api.archived = True
        with self.assertRaises(g.PublishError):
            self.plan()
        self.assertEqual([], self.api.mutations())

    def test_rejects_unsafe_paths(self):
        for path in ("../README.md", "/app.py", ".github/workflows/deploy.yml", "src/.env", "x//app.py",
                     "x\\app.py", "credentials.json", "src/PRIVATE_KEY.txt", "AUX.txt", "node_modules/foo.js", "x.exe"):
            with self.subTest(path=path), self.assertRaises(g.PublishError):
                self.plan(files={path: "test"})
        self.assertEqual([], self.api.calls)

    def test_case_duplicate_and_file_directory_conflict(self):
        for files in ({"README.md": "a", "readme.MD": "b"}, {"x.py": "a", "x.py/file.txt": "b"}):
            with self.subTest(files=files), self.assertRaises(g.PublishError):
                self.plan(files=files)
        self.assertEqual([], self.api.calls)

    def test_secret_rejected_before_network(self):
        for value in (TOKEN, "gh" + "p_" + "a"*25, "sk-" + "a"*25, "password = 'a_long_fake_password'"):
            with self.subTest(), self.assertRaises(g.PublishError) as error:
                self.plan(files={"README.md": value})
            self.assertNotIn(value, str(error.exception))
        self.assertEqual([], self.api.calls)

    def test_invalid_token_and_size_bounds(self):
        with self.assertRaises(g.PublishError):
            self.plan(token="classic")
        with self.assertRaises(g.PublishError):
            self.plan(files={"README.md": "x" * (g.MAX_FILE_BYTES + 1)})
        with self.assertRaises(g.PublishError):
            self.plan(files={str(i) + ".txt": "x" for i in range(g.MAX_FILES + 1)})
        with self.assertRaises(g.PublishError):
            self.plan(files={"README.md": b"binary"})
        self.assertEqual([], self.api.calls)

    def test_invalid_branch_and_slug(self):
        for branch in ("../main", "main?bad", "refs//heads/main", "foo.lock", "-main", "a..b", "main#frag"):
            with self.subTest(branch=branch), self.assertRaises(g.PublishError):
                self.plan(branch=branch)
        for slug in ("../x", "x/y", "UPPER", "x--y", "x-", "x" * 65, "nul"):
            with self.subTest(slug=slug), self.assertRaises(g.PublishError):
                self.plan(slug=slug)
        self.assertEqual([], self.api.calls)

    def test_digests_change_on_manifest_diff_and_order_independent(self):
        one = self.plan()
        two = self.plan(files=dict(reversed(list(FILES.items()))))
        changed = self.plan(files=FILES | {"README.md": "x"})
        self.assertEqual(one["approval_digest"], two["approval_digest"])
        self.assertNotEqual(one["approval_digest"], changed["approval_digest"])

    def test_transport_errors_are_sanitized(self):
        def transport(method, path, body):
            raise RuntimeError("secret " + TOKEN)
        with self.assertRaises(g.PublishError) as error:
            self.plan(transport=transport)
        self.assertNotIn(TOKEN, str(error.exception))

    def test_default_transport_does_not_follow_redirects(self):
        class FakeOpener:
            def open(self, req, timeout):
                self.req = req
                raise HTTPError(req.full_url, 302, "redirect", {}, None)
        fake = FakeOpener()
        with patch.object(g, "build_opener", return_value=fake) as build:
            call = g._transport(TOKEN)
            with self.assertRaisesRegex(g.PublishError, "Redirects are disabled"):
                call("GET", ROOT)
        self.assertEqual(g.API_ORIGIN + ROOT, fake.req.full_url)
        self.assertEqual("Bearer " + TOKEN, fake.req.get_header("Authorization"))
        self.assertTrue(any(isinstance(x, g._NoRedirect) for x in build.call_args.args))
        self.assertIsNone(g._NoRedirect().redirect_request(None, None, 302, "", {}, "https://elsewhere.invalid"))

    def test_default_transport_rejects_non_api_path(self):
        with patch.object(g, "build_opener") as build:
            call = g._transport(TOKEN)
            for path in ("//attacker.invalid", "https://attacker.invalid", "/other"):
                with self.subTest(path=path), self.assertRaises(g.PublishError):
                    call("GET", path)
        build.return_value.open.assert_not_called()


if __name__ == "__main__":
    unittest.main()
