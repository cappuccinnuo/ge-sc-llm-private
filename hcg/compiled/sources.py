"""Where an imported file comes from: the audited project, its repository, npm or a URL.

A DAppSCAN file of Dataset B is the MANDO-LLM authors' cleaned copy of one file of an
audited project (InPlusLab/DAppSCAN, ``DAppSCAN-source/contracts/<project>/...``). The
release holds only the labelled files, so almost every import is missing from it. The
imported files are taken from the authentic sources, in this order:

1. the project's own tree at the pinned DAppSCAN commit: the path the import names,
   relative to the file's original location; else the project file whose path ends
   with the import path (the closest to the importing file when several do), which
   covers vendored packages (``<project>/.../@openzeppelin/...``) and build-tool
   remappings (``contracts/...``);
2. the project's repository at the audited commit, when the snapshot lacks the file:
   DAppSCAN names a snapshot ``<repo>-<40-hex commit>``; the commit is looked up on
   GitHub (``GitHub.locate``) and the file taken from that commit's tree, at the path
   the import names or else the closest path ending with it;
3. npm, for a package import (``@scope/name/...`` or ``name/...``) the project does
   not vendor: the newest release that has the file, whose files the compiler being
   tried accepts, and, when the audited commit's ``package.json`` names the package,
   that its version range admits (``Npm.pick``);
4. a URL import (``https://github.com/<owner>/<repo>/blob/<ref>/<path>``, or
   brownie's ``<owner>/<repo>@<version>/<path>``): that file at that ref.

Every resolved file carries its provenance (DAppSCAN path and commit, npm package and
version, or URL) and SHA-256, so the compiled view can be rebuilt and audited.
"""
import hashlib
import io
import json
import os
import re
import subprocess
import tarfile
import time
import urllib.parse
import urllib.request
from functools import lru_cache
from pathlib import Path, PurePosixPath

from hcg.compiled import pragma, solidity

DAPPSCAN_URL = "https://github.com/InPlusLab/DAppSCAN.git"
DAPPSCAN_COMMIT = "66a56619c44770e05c2db600fa6468115ff0dcd5"
NPM_REGISTRY = "https://registry.npmjs.org/"
_GITHUB_PLAIN = re.compile(r"https?://github\.com/([^/]+)/([^/]+)/(.+\.sol)")
_GITHUB_BLOB = re.compile(r"https?://github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+)")


class Unresolved(Exception):
    """An import with no authentic source."""


class Repin(Exception):
    """A package pin changed (a later import needs a file the pinned release lacks);
    the unit's resolution restarts with the new pin."""


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class Source:
    """One resolved file: identity, text and provenance."""

    def __init__(self, ident, data, provenance, base, package=None):
        self.ident, self.data, self.provenance = ident, data, provenance
        self.base, self.package = base, package      # base: resolves its relative imports
        self.text = data.replace(b"\r\n", b"\n").decode("utf8", errors="replace")

    def record(self):
        return dict(self.provenance, sha256=sha256(self.data))


# ----------------------------------------------------------------------- npm --
class Npm:
    """npm packages, downloaded once into ``cache`` (``<name>@<version>/package/...``)."""

    def __init__(self, cache):
        self.cache = Path(cache)

    @lru_cache(maxsize=None)
    def versions(self, name):
        """Releases, stable ones first, each group newest first ([] if no such package)."""
        path = self.cache / "meta" / (name.replace("/", "__") + ".json")
        if not path.exists():
            try:
                data = urllib.request.urlopen(NPM_REGISTRY + urllib.parse.quote(name, safe="@"),
                                              timeout=120).read()
            except urllib.error.HTTPError as error:
                if error.code == 404:
                    data = b'{"versions": {}}'
                else:
                    raise
            path.parent.mkdir(parents=True, exist_ok=True)
            meta = json.loads(data)
            slim = {v: dict(tarball=m["dist"]["tarball"], shasum=m["dist"].get("shasum"))
                    for v, m in meta.get("versions", {}).items()}
            path.write_text(json.dumps(slim))
        slim = json.loads(path.read_text())
        stable = [v for v in slim if re.fullmatch(r"\d+\.\d+\.\d+", v)]
        other = [v for v in slim if v not in stable and re.match(r"\d+\.\d+\.\d+", v)]
        order = sorted(stable, key=pragma.key, reverse=True) + \
            sorted(other, key=lambda v: (pragma.key(re.match(r"\d+\.\d+\.\d+", v).group(0)), v), reverse=True)
        return [(v, slim[v]["tarball"]) for v in order]

    def root(self, name, version, tarball):
        root = self.cache / ("%s@%s" % (name.replace("/", "__"), version))
        if not (root / ".complete").exists():
            data = urllib.request.urlopen(tarball, timeout=300).read()
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
                for member in archive.getmembers():
                    if member.isfile() and member.name.endswith(".sol") and ".." not in member.name:
                        target = root / member.name.split("/", 1)[1]
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(archive.extractfile(member).read())
            root.mkdir(parents=True, exist_ok=True)
            (root / ".complete").write_text(sha256(data))
        return root

    def closure_admits(self, root, subpath, compiler, seen=None):
        """True if ``subpath`` and the package-internal files it imports exist and all
        admit ``compiler`` (imports of other packages are checked when resolved)."""
        seen = set() if seen is None else seen
        path = root / subpath
        if path in seen:
            return True
        seen.add(path)
        if not path.is_file():
            return False
        text = solidity.strip_comments(path.read_text(errors="replace"))
        if compiler is not None and not all(pragma.satisfies(compiler, e) for e in pragma.pragmas(text)):
            return False
        for spec in solidity.import_specs(text):
            if spec.startswith("."):
                rel = PurePosixPath(subpath).parent / spec
                if not self.closure_admits(root, _normalize(rel), compiler, seen):
                    return False
        return True

    def pick(self, name, subpaths, compiler, ranges=(), banned=()):
        """(version, root) of the newest release that every range in ``ranges`` admits
        (stable releases before pre-releases), in which every one of ``subpaths``
        exists and its closure admits ``compiler``; None if none. ``banned``: releases
        the compiler already rejected for this unit."""
        for candidate, tarball in self.versions(name):
            if candidate in banned:
                continue
            core = re.match(r"\d+\.\d+\.\d+", candidate).group(0)
            if not all(r == candidate or _admits(core, r) for r in ranges):
                continue
            if any(_exact_prerelease(r) and r != candidate for r in ranges):
                continue
            root = self.root(name, candidate, tarball)
            if all(self.closure_admits(root, sub, compiler) for sub in subpaths):
                return candidate, root
        return None


def _exact_prerelease(npm_range):
    return re.fullmatch(r"=?\d+\.\d+\.\d+-[\w.-]+", npm_range) is not None


def _admits(version, npm_range):
    try:
        return pragma.satisfies(version, npm_range)
    except ValueError:                      # git URLs, tags such as "latest": no constraint
        return True


# -------------------------------------------------------------------- GitHub --
_SNAPSHOT = re.compile(r"(.+)-([0-9a-f]{40})")


class GitHub:
    """Repositories at audited commits: the commit is found with GitHub's commit search
    (``gh api``); trees and files come from a partial git fetch of that one commit."""

    def __init__(self, cache, api=None):
        self.cache = Path(cache)
        self.api = api or _gh_api

    def locate(self, repo_name, commit):
        """"owner/repo" holding ``commit`` whose name is ``repo_name`` (None if none).

        GitHub's commit search first; it misses commits it has not indexed, so then the
        repositories named ``repo_name`` (a fork network shares its commits), keeping
        the first that serves the commit."""
        path = self.cache / "locate" / ("%s.json" % commit)
        if not path.exists():
            found = self.api("search/commits?q=hash:%s" % commit) or {}
            names = sorted({i["repository"]["full_name"] for i in found.get("items", [])})
            same = [n for n in names if n.split("/")[1].lower() == repo_name.lower()]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps((same or names or [None])[0]))
        located = json.loads(path.read_text())
        if located is None:
            located = self._by_name(repo_name, commit)
        return located

    def _by_name(self, repo_name, commit):
        path = self.cache / "locate-by-name" / ("%s.json" % commit)
        if not path.exists():
            found = self.api("search/repositories?q=%s+in:name&per_page=15"
                             % urllib.parse.quote(repo_name)) or {}
            located = None
            for item in found.get("items", []):
                if self._checkout(item["full_name"], commit) is not None:
                    located = item["full_name"]
                    break
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(located))
        return json.loads(path.read_text())

    def _checkout(self, repo, ref):
        """Git directory holding ``ref`` of ``repo`` (trees only; blobs on demand)."""
        directory = self.cache / "git" / repo.replace("/", "__")
        marker = directory / ("fetched-" + re.sub(r"[^\w.-]", "_", ref))
        if not marker.exists():
            if not (directory / ".git").exists():
                directory.mkdir(parents=True, exist_ok=True)
                _git(directory, "init", "-q")
                _git(directory, "remote", "add", "origin", "https://github.com/%s.git" % repo)
            spec = ref if re.fullmatch(r"[0-9a-f]{40}", ref) else \
                "HEAD:refs/heads/hcg-head" if ref == "HEAD" else "refs/tags/%s:refs/tags/%s" % (ref, ref)
            if _git(directory, "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", spec) is None:
                return None
            marker.write_text(ref)
        return directory

    def tree(self, repo, commit):
        directory = self._checkout(repo, commit)
        listing = directory and _git(directory, "ls-tree", "-r", "--name-only", _rev(commit))
        return listing.split("\n") if listing else []

    def head(self, repo):
        """Commit of the default branch, fetched now (None if unavailable)."""
        directory = self._checkout(repo, "HEAD")
        return directory and _git(directory, "rev-parse", "hcg-head")

    def release(self, repo, version):
        """Ref of ``version`` of an EthPM package's repository: tag v<version>, else the
        latest commit whose ethpm.json states that version."""
        if self._checkout(repo, "v" + version) is not None:
            return "v" + version
        path = self.cache / "release" / ("%s@%s.json" % (repo.replace("/", "__"), version))
        if not path.exists():
            directory = self.cache / "git" / repo.replace("/", "__")
            if not (directory / ".git").exists():
                directory.mkdir(parents=True, exist_ok=True)
                _git(directory, "init", "-q")
                _git(directory, "remote", "add", "origin", "https://github.com/%s.git" % repo)
            _git(directory, "fetch", "-q", "--filter=blob:none", "origin", "HEAD:refs/heads/hcg-history")
            found = None
            for commit in (_git(directory, "log", "--format=%H", "hcg-history", "--", "ethpm.json") or "").split():
                text = _git(directory, "show", "%s:ethpm.json" % commit) or "{}"
                try:
                    if json.loads(text).get("version") == version:
                        found = commit
                        break
                except ValueError:
                    continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(found))
            if found:
                (directory / ("fetched-" + found)).write_text(found)
        return json.loads(path.read_text())

    def submodules(self, repo, commit):
        """{path: (owner/repo, commit)} of the GitHub submodules pinned at ``commit``."""
        directory = self._checkout(repo, commit)
        listing = directory and _git(directory, "ls-tree", "-r", _rev(commit))
        pinned = {}
        for line in (listing or "").split("\n"):
            parts = line.split(None, 3)
            if len(parts) == 4 and parts[1] == "commit":
                pinned[parts[3]] = parts[2]
        modules = (self.file(repo, commit, ".gitmodules") or b"").decode("utf8", "replace")
        urls = dict(re.findall(r"path\s*=\s*(\S+)\s+url\s*=\s*(\S+)", modules))
        found = {}
        for path, sub in pinned.items():
            url = next((u for p, u in urls.items() if p == path or p.endswith("/" + path)), None)
            match = url and re.search(r"github\.com[/:]([^/]+)/([^/]+?)(?:\.git)?/?$", url)
            if match:
                found[path] = ("%s/%s" % match.groups(), sub)
        return found

    def file(self, repo, commit, path):
        directory = self._checkout(repo, commit)
        if directory is None:
            return None
        result = subprocess.run(["git", "-C", str(directory), "show", "%s:%s" % (_rev(commit), path)],
                                capture_output=True, timeout=300)
        return result.stdout if result.returncode == 0 else None


def _rev(ref):
    """The local name of a fetched ref (the default branch is fetched as hcg-head)."""
    return "hcg-head" if ref == "HEAD" else ref


def _git(directory, *args):
    result = subprocess.run(["git", "-C", str(directory)] + list(args), capture_output=True,
                            text=True, timeout=600)
    return result.stdout.strip() if result.returncode == 0 else None


def _gh_api(endpoint, attempts=6):
    """JSON of a GitHub API endpoint; None for 404/422; waits out rate limits."""
    for attempt in range(attempts):
        result = subprocess.run(["gh", "api", endpoint], capture_output=True, text=True, timeout=120)
        if result.returncode == 0:
            return json.loads(result.stdout)
        if "HTTP 404" in result.stderr or "HTTP 422" in result.stderr:
            return None
        time.sleep(min(60, 10 * (attempt + 1)))      # rate limit or a transient failure
    raise RuntimeError("GitHub API %s failed: %s" % (endpoint, result.stderr.strip()[:200]))


def snapshot(path, dappscan_root):
    """(repo name, commit, path inside the repository) of a DAppSCAN file, or None."""
    parts = Path(path).relative_to(dappscan_root).parts
    for index, part in enumerate(parts[1:], 1):
        match = _SNAPSHOT.fullmatch(part)
        if match:
            return match.group(1), match.group(2), "/".join(parts[index + 1:])
    return None


# ---------------------------------------------------------------- resolution --
def _normalize(path):
    parts = []
    for part in PurePosixPath(path).parts:
        if part == "..":
            if parts:
                parts.pop()
        elif part != ".":
            parts.append(part)
    return "/".join(parts)


# EthPM v1 packages (Truffle's ``ethpm.json``): the GitHub repository each was published
# from; version x.y.z is that repository's tag vx.y.z
ETHPM = {"tokens": "ConsenSys/Tokens", "ens": "ensdomains/ens", "dll": "skmgoldin/sol-dll",
         "attrstore": "skmgoldin/sol-attrstore"}
_ALIGNED = ("@openzeppelin/contracts", "@openzeppelin/contracts-upgradeable")
_VERSIONED = re.compile(r"(.+?)-v?(\d+\.\d+(?:\.\d+)?)")
_SCOPE_MAJOR = re.compile(r"@([a-z]+)V(\d+)")
_BROWNIE = re.compile(r"([\w.-]+)/([\w.-]+)@([\w.-]+)/(.+)")


def split_package(spec):
    """("@scope/name" or "name", path inside the package, version range or None).

    Package aliases projects declare for a release line are read as that line:
    ``openzeppelin-solidity-2.3.0/...`` (2.3.0), ``@openzeppelin/contracts-v4.4/...``
    (4.4.x) and ``@openzeppelinV3/contracts/...`` (3.x)."""
    parts = spec.split("/")
    count = 2 if spec.startswith("@") else 1
    name, wanted = "/".join(parts[:count]), None
    scope = _SCOPE_MAJOR.match(name)
    if scope:
        name, wanted = "@%s/%s" % (scope.group(1), name.split("/", 1)[1]), scope.group(2)
    match = _VERSIONED.fullmatch(name)
    if match:
        name, wanted = match.groups()
    return name, "/".join(parts[count:]), wanted


class Resolver:
    """Resolves import specs of one compiled unit (fixed compiler, per-package pins)."""

    def __init__(self, dappscan_root, project, npm, compiler, github=None, target=None, strict=True,
                 overrides=None):
        self.dappscan_root = Path(dappscan_root)
        self.project_root = self.dappscan_root / project
        self.project = project
        self.npm, self.compiler, self.github = npm, compiler, github
        self.strict = strict                 # npm releases must admit the compiler
        self.overrides = overrides or {}     # import spec -> chosen source (hcg.compiled.manual)
        self.banned = {}                     # package -> releases the compiler rejected
        self.pins = {}                       # (package, alias range) -> (version, root)
        self.needs = {}                      # (package, alias range) -> files imported from it
        self._files = None
        # the labelled file's own original: an import cycle back to it is the target itself
        self.target_ident = None if target is None else self._ident(Path(target))
        self._target, self._repo, self._manifest = target, False, None

    # ------------------------------------------------------------ project tree --
    def project_files(self):
        if self._files is None:
            self._files = sorted(p for p in self.project_root.rglob("*.sol") if p.is_file())
        return self._files

    def _ident(self, path):
        return "dappscan:" + path.relative_to(self.dappscan_root.parent.parent).as_posix()

    def _dappscan(self, path):
        rel = path.relative_to(self.dappscan_root.parent.parent).as_posix()
        return Source("dappscan:" + rel, path.read_bytes(),
                      dict(kind="DAppSCAN", path=rel, commit=DAPPSCAN_COMMIT), base=path.parent)

    def _closest(self, suffix, near):
        hit = _closest([p.as_posix() for p in self.project_files()], suffix, Path(near).as_posix())
        return None if hit is None else Path(hit)

    # ------------------------------------------------------------- repository --
    @property
    def repo(self):
        """(owner/repo, commit, path of the target in it), looked up when first needed."""
        if self._repo is False:
            self._repo = None
            found = snapshot(self._target, self.dappscan_root) if self._target and self.github else None
            if found:
                name, commit, inner = found
                full = self.github.locate(name, commit)
                if full:
                    self._repo = (full, commit, inner)
        return self._repo

    def _repo_dir(self, base):
        """Directory inside the repository of an importer (target base or GitHub base)."""
        if isinstance(base, str) and base.startswith("gh:"):
            return base.split(":", 2)[2]
        found = snapshot(Path(base) / "x.sol", self.dappscan_root)
        return str(PurePosixPath(found[2]).parent) if found else None

    def _repository(self, spec, base):
        """The audited commit's copy of a file the snapshot lacks (None if not there);
        for an importer that itself came from a repository, that repository and ref."""
        if isinstance(base, str) and base.startswith("gh:"):
            full, rest = base[3:].split("@", 1)
            commit = rest.split(":", 1)[0]
            directory = rest.split(":", 1)[1]
            tree = self.github.tree(full, commit)
            exact = _normalize(PurePosixPath(directory) / spec) if spec.startswith(".") else None
            if exact is not None and exact not in tree:     # a submodule of that repository
                for prefix, (sub, sub_commit) in self.github.submodules(full, commit).items():
                    if exact.startswith(prefix + "/") and exact[len(prefix) + 1:] in self.github.tree(sub, sub_commit):
                        return self._github(sub, sub_commit, exact[len(prefix) + 1:])
            path = exact if exact in tree else _closest(tree, _normalize(spec), directory)
            return None if path is None else self._github(full, commit, path)
        if self.repo is None:
            return None
        full, commit, _ = self.repo
        tree = self.github.tree(full, commit)
        directory = self._repo_dir(base)
        exact = _normalize(PurePosixPath(directory or "") / spec) if spec.startswith(".") else None
        if exact is not None and exact not in tree:
            found = self._repo_path(exact)            # inside a pinned submodule
            if found is not None:
                return found
        path = exact if exact in tree else _closest(tree, _normalize(spec), directory or "")
        return None if path is None else self._github(full, commit, path)

    def _repo_path(self, path):
        """Source for a path of the audited repository, through a pinned submodule if
        the path lies in one (None if neither has it)."""
        full, commit, _ = self.repo
        if path in self.github.tree(full, commit):
            return self._github(full, commit, path)
        for prefix, (sub, sub_commit) in self.github.submodules(full, commit).items():
            if path.startswith(prefix + "/"):
                inner = path[len(prefix) + 1:]
                if inner in self.github.tree(sub, sub_commit):
                    return self._github(sub, sub_commit, inner)
        return None

    def _github(self, full, commit, path):
        data = self.github.file(full, commit, path)
        if data is None:
            return None
        return Source("github:%s@%s/%s" % (full, commit, path), data,
                      dict(kind="GitHub", repository=full, commit=commit, path=path),
                      base="gh:%s@%s:%s" % (full, commit, PurePosixPath(path).parent))

    def remapped(self, spec):
        """The audited commit's remappings.txt applied to a package import (or None)."""
        if self.repo is None:
            return None
        full, commit, _ = self.repo
        text = (self.github.file(full, commit, "remappings.txt") or b"").decode("utf8", "replace")
        rules = [line.strip().split("=", 1) for line in text.splitlines() if "=" in line]
        rules = sorted(((a.split(":")[-1], b) for a, b in rules), key=lambda r: -len(r[0]))
        for prefix, target in rules:
            if spec.startswith(prefix):
                found = self._repo_path(_normalize(target + spec[len(prefix):]))
                if found is not None:
                    return found
        return self._brownie(spec)

    def _brownie(self, spec):
        """brownie-config's remappings (``"@x=owner/repo@version"``): the import from
        that GitHub repository at tag v<version> (or <version>)."""
        full, commit, _ = self.repo
        tree = self.github.tree(full, commit)
        for name in ("brownie-config.yaml", "brownie-config.yml"):
            if name not in tree:
                continue
            text = (self.github.file(full, commit, name) or b"").decode("utf8", "replace")
            rules = re.findall(r"""-\s*["']?([^"'=\s]+)=([\w.-]+/[\w.-]+)@([\w.-]+)["']?""", text)
            for prefix, repo, version in sorted(rules, key=lambda r: -len(r[0])):
                if spec.startswith(prefix.rstrip("/") + "/"):
                    path = spec[len(prefix.rstrip("/")) + 1:]
                    for ref in ("v" + version, version):
                        found = self._github(repo, ref, path) if self.github._checkout(repo, ref) else None
                        if found is not None:
                            return found
        return None

    def workspaces(self):
        """{package name: directory/} of the package.json files of the audited repository
        (monorepo workspaces are imported by package name)."""
        if getattr(self, "_workspaces", None) is None:
            self._workspaces = {}
            full, commit, _ = self.repo
            for path in self.github.tree(full, commit):
                if not path.endswith("package.json") or "node_modules/" in path or path == "package.json":
                    continue
                try:
                    name = json.loads(self.github.file(full, commit, path) or b"{}").get("name")
                except (ValueError, AttributeError):
                    continue
                if isinstance(name, str):
                    self._workspaces.setdefault(name, path[:-len("package.json")])
        return self._workspaces

    def ethpm(self, package):
        """(GitHub repository, tag) of an EthPM package the audited ethpm.json pins."""
        full, commit, _ = self.repo
        try:
            data = json.loads(self.github.file(full, commit, "ethpm.json") or b"{}")
        except ValueError:
            return None
        version = (data.get("dependencies") or {}).get(package)
        if package in ETHPM and version:
            ref = self.github.release(ETHPM[package], version)
            return (ETHPM[package], ref) if ref else None
        return None

    def manifest_range(self, package):
        """The version range the audited commit's package.json gives ``package``."""
        if self.repo is None:
            return None
        if self._manifest is None:
            full, commit, inner = self.repo
            tree = self.github.tree(full, commit)
            manifests = [p for p in tree if p.endswith("package.json") and "node_modules/" not in p]
            near = [p for p in manifests if inner.startswith(str(PurePosixPath(p).parent).lstrip("."))]
            self._manifest = {}
            closest = sorted(near, key=len, reverse=True) or sorted(manifests, key=len)
            for path in closest[:1]:
                try:
                    data = json.loads(self.github.file(full, commit, path) or b"{}")
                except ValueError:
                    continue
                for field in ("devDependencies", "dependencies"):
                    self._manifest.update(data.get(field) or {})
        value = self._manifest.get(package)
        return value if isinstance(value, str) else None

    # ------------------------------------------------------------- resolution --
    def resolve(self, spec, importer):
        """Source for ``spec`` imported by ``importer`` (a Source, or the target's base);
        None when a hand-chosen source drops the import."""
        if spec != "*" and spec in self.overrides:
            return self._override(spec, self.overrides[spec])
        base = importer.base if isinstance(importer, Source) else Path(importer)
        package = importer.package if isinstance(importer, Source) else None
        if isinstance(base, str) and base.startswith("dsg:") and spec.startswith("."):
            return self._dappscan_git(_normalize(PurePosixPath(base[4:]) / spec))
        if spec.startswith(("http://", "https://")):
            return self._url(spec)
        if isinstance(base, str) and base.startswith("url:"):
            if spec.startswith("."):
                return self._url(urllib.parse.urljoin(base[4:], spec))
        if spec.startswith("."):
            if package is not None:          # inside an npm package: same release
                name, version, root = package
                rel = _normalize((Path(base) / spec).relative_to(root).as_posix())
                return self._npm_file(name, version, root, rel)
            if isinstance(base, str) and base.startswith("gh:"):
                found = self._repository(spec, base)
                if found is None:
                    raise Unresolved("relative import %s not at the audited commit" % spec)
                return found
            path = Path(_normalize_abs(Path(base) / spec))
            if path.is_file():
                return self._dappscan(path)
            if not spec.endswith(".sol"):        # Truffle's resolver adds the extension
                return self.resolve(spec + ".sol", importer)
            hit = self._closest(_normalize(spec), base)
            if hit is not None:
                return self._dappscan(hit)
            if "node_modules/" in spec:          # a relative path into the npm tree
                return self.resolve(spec.split("node_modules/", 1)[1], importer)
            found = self._repository(spec, base)
            if found is not None:
                return found
            found = self._sibling(spec)
            if found is not None:
                return found
            raise Unresolved("relative import %s not in project %s" % (spec, self.project))
        hit = self._closest(spec, base if not isinstance(base, str) else self.project_root)
        if hit is not None:
            return self._dappscan(hit)
        brownie = _BROWNIE.fullmatch(spec)
        if brownie and not spec.startswith("@"):
            owner, repo, ref, path = brownie.groups()
            for candidate in ("v" + ref, ref):
                data = self.github and self.github.file("%s/%s" % (owner, repo), candidate, path)
                if data:
                    return Source("github:%s/%s@%s/%s" % (owner, repo, candidate, path), data,
                                  dict(kind="GitHub", repository="%s/%s" % (owner, repo),
                                       commit=candidate, path=path),
                                  base="gh:%s/%s@%s:%s" % (owner, repo, candidate, PurePosixPath(path).parent))
        found = self.remapped(spec)
        if found is not None:
            return found
        if self.repo is not None:            # a path of the repository root (or a pinned submodule)
            found = self._repo_path(_normalize(spec))
            if found is not None:
                return found
        return self._package(spec, importer)

    def _declared_elsewhere(self, name, subpath):
        """A package the audited project took from GitHub (package.json
        ``owner/repo#ref``) or from EthPM (ethpm.json), not from npm."""
        if self.repo is None:
            return None
        declared = self.manifest_range(name) or ""
        git = re.fullmatch(r"(?:github:|git\+https://github\.com/|https://github\.com/)?"
                           r"([\w.-]+/[\w.-]+?)(?:\.git)?#([\w./-]+)", declared)
        if git:
            repo, ref = git.groups()
            if self.github._checkout(repo, ref) is not None:
                tree = self.github.tree(repo, ref)
                for path in (subpath, "contracts/" + subpath):
                    if path in tree:
                        return self._github(repo, ref, path)
        workspace = self.workspaces().get(name)
        if workspace is not None:              # a package of the audited monorepo itself
            full, commit, _ = self.repo
            tree = self.github.tree(full, commit)
            for path in (workspace + subpath, workspace + "contracts/" + subpath):
                if path in tree:
                    return self._github(full, commit, path)
        pinned = self.ethpm(name)
        if pinned and self.github._checkout(*pinned) is not None:
            tree = self.github.tree(*pinned)
            for path in (subpath, "contracts/" + subpath):
                if path in tree:
                    return self._github(pinned[0], pinned[1], path)
        return None

    def _override(self, spec, choice):
        """The source a hand-written entry chose for ``spec`` (see hcg.compiled.manual)."""
        if "omit" in choice:
            return None
        if "dappscan" in choice:
            return self._dappscan_git(choice["dappscan"])
        if "github" in choice:
            found = self._github(choice["github"], choice["ref"], choice["path"])
        elif "npm" in choice:
            tarball = dict(self.npm.versions(choice["npm"])).get(choice["version"])
            if tarball is None:
                raise Unresolved("npm %s@%s does not exist" % (choice["npm"], choice["version"]))
            root = self.npm.root(choice["npm"], choice["version"], tarball)
            found = self._npm_file(choice["npm"], choice["version"], root, choice["path"])
        else:
            raise ValueError("unknown override for %s: %s" % (spec, choice))
        if found is None:
            raise Unresolved("hand-chosen source for %s unavailable" % spec)
        return found

    def is_target(self, ident):
        """True for the labelled file's own original, also when an import cycle reaches
        it through the repository chosen in hcg.compiled.manual (``"*": {"github"}``)."""
        if ident == self.target_ident:
            return True
        if ident.startswith("github:") and self._repo:   # the audited commit's copy of the target
            full, commit, inner = self._repo
            hit = _closest(self.github.tree(full, commit), inner, str(PurePosixPath(inner).parent))
            if hit is not None and ident == "github:%s@%s/%s" % (full, commit, hit):
                return True
        choice = self.overrides.get("*") or {}
        if "github" in choice and self._target is not None:
            found = snapshot(self._target, self.dappscan_root)
            inner = found[2] if found else Path(self._target).name
            tree = self.github.tree(choice["github"], choice["ref"])
            hit = _closest(tree, inner, choice.get("dir", ""))
            return hit is not None and ident == "github:%s@%s/%s" % (choice["github"], choice["ref"], hit)
        return False

    def _sibling(self, spec):
        """A hand-chosen other snapshot of the same project in DAppSCAN (``"*":
        {"dappscan_dir": ...}`` in hcg.compiled.manual): the file there whose path ends
        with the import's path."""
        choice = self.overrides.get("*")
        if not choice:
            return None
        if "github" in choice:               # the audited commit, from another repository of its network
            tree = self.github.tree(choice["github"], choice["ref"])
            hit = _closest(tree, _normalize(spec), choice.get("dir", ""))
            return None if hit is None else self._github(choice["github"], choice["ref"], hit)
        if "npm" in choice:                  # the project's own npm release of its sources
            tarball = dict(self.npm.versions(choice["npm"]))[choice["version"]]
            root = self.npm.root(choice["npm"], choice["version"], tarball)
            listing = sorted(p.relative_to(root).as_posix() for p in root.rglob("*.sol"))
            hit = _closest(listing, _normalize(spec), choice.get("dir", ""))
            return None if hit is None else self._npm_file(choice["npm"], choice["version"], root, hit)
        directory = choice["dappscan_dir"].rstrip("/") + "/"
        listing = [p for p in _dappscan_index(self.dappscan_root.parent.parent) if p.startswith(directory)]
        hit = _closest(listing, _normalize(spec), directory)
        return None if hit is None else self._dappscan_git(hit)

    def _dappscan_git(self, path):
        """A file of the pinned DAppSCAN commit, from any project (read from git, as
        the partial checkout holds only Dataset B's projects)."""
        checkout = self.dappscan_root.parent.parent
        on_disk = checkout / path
        if on_disk.is_file():
            return self._dappscan(on_disk)
        result = subprocess.run(["git", "-C", str(checkout), "show", "%s:%s" % (DAPPSCAN_COMMIT, path)],
                                capture_output=True, timeout=300)
        if result.returncode:
            raise Unresolved("DAppSCAN has no %s" % path)
        return Source("dappscan:" + path, result.stdout,
                      dict(kind="DAppSCAN", path=path, commit=DAPPSCAN_COMMIT),
                      base="dsg:" + str(PurePosixPath(path).parent))

    def _package(self, spec, importer=None):
        name, subpath, alias = split_package(spec)
        if not subpath:
            raise Unresolved("package import %s names no file" % spec)
        found = self._declared_elsewhere(name, subpath)
        if found is not None:
            return found
        key = (name, alias)
        needs = self.needs.setdefault(key, set())
        if subpath not in needs or key not in self.pins:
            needs.add(subpath)
            declared = self.manifest_range(name)
            # OpenZeppelin's two packages share files (Initializable, interfaces); from one
            # release they are identical and flatten once, from two they collide
            sibling = next((v for (other, _), (v, _) in self.pins.items()
                            if other != name and {other, name} <= set(_ALIGNED)), None)
            picked = None
            compiler = self.compiler if self.strict else None
            options = [[r for r in (alias, declared, sibling) if r], [r for r in (alias, declared) if r],
                       [alias] if alias else []]
            for ranges in options:
                picked = self.npm.pick(name, sorted(needs), compiler, ranges, self.banned.get(name, ()))
                if picked is not None:
                    break
            if picked is None:
                needs.discard(subpath)
                # the package's own layout differs from the import path by a top folder
                variants = [subpath.split("/", 1)[1] for top in ("contracts/", "src/") if subpath.startswith(top)] + \
                    ["contracts/" + subpath, "src/" + subpath]
                for variant in variants:
                    if variant not in needs and self.npm.pick(name, sorted(needs | {variant}), compiler, [alias] if alias else []):
                        return self._package("%s/%s" % (spec[:len(spec) - len(subpath) - 1], variant))
            outer = importer.package if isinstance(importer, Source) else None
            if picked is None and outer is not None and outer[0] != name:
                # another package imports this file: an older release of that package
                # may import a layout this package's releases still have
                needs.discard(subpath)
                self.banned.setdefault(outer[0], set()).add(outer[1])
                for other in [k for k in self.pins if k[0] == outer[0]]:
                    del self.pins[other]
                raise Repin(outer[0])
            if picked is None:
                raise Unresolved("package import %s: no project file, no npm release %sadmitting %s"
                                 % (spec, "(%s) " % alias if alias else "", self.compiler))
            if key in self.pins and self.pins[key][0] != picked[0]:
                self.pins[key] = picked
                raise Repin(name)
            self.pins[key] = picked
        version, root = self.pins[key]
        return self._npm_file(name, version, root, subpath)

    def _npm_file(self, name, version, root, subpath):
        path = Path(root) / subpath
        if not path.is_file():
            raise Unresolved("%s@%s has no %s" % (name, version, subpath))
        return Source("npm:%s@%s/%s" % (name, version, subpath), path.read_bytes(),
                      dict(kind="npm", package=name, version=version, path=subpath),
                      base=path.parent, package=(name, version, Path(root)))

    def _url(self, url):
        plain = _GITHUB_PLAIN.fullmatch(url)
        if plain and not _GITHUB_BLOB.fullmatch(url) and self.github is not None:
            owner, repo, path = plain.groups()      # Remix reads these from the default branch
            full = "%s/%s" % (owner, repo)
            head = self.github.head(full)           # recorded as the commit it is today
            data = head and self.github.file(full, head, path)
            if data:
                return Source("github:%s@%s/%s" % (full, head, path), data,
                              dict(kind="GitHub", repository=full, commit=head, path=path,
                                   note="default branch when fetched: the import names no version"),
                              base="gh:%s@%s:%s" % (full, head, PurePosixPath(path).parent))
        match = _GITHUB_BLOB.fullmatch(url)
        raw = ("https://raw.githubusercontent.com/%s/%s/%s/%s" % match.groups()) if match else url
        data = _fetch_url(raw)
        if data is None:
            raise Unresolved("URL import %s unavailable" % url)
        return Source("url:" + raw, data, dict(kind="url", url=raw), base="url:" + raw)


@lru_cache(maxsize=None)
def _dappscan_index(checkout):
    listing = _git(checkout, "ls-tree", "-r", "--name-only", DAPPSCAN_COMMIT) or ""
    return tuple(p for p in listing.split("\n") if p.endswith(".sol"))


def _closest(paths, suffix, near):
    """The path ending with ``/suffix`` closest to ``near`` (case-insensitive if none
    matches exactly: projects written on case-insensitive file systems)."""
    suffix = "/" + suffix.lstrip("/")
    hits = [p for p in paths if ("/" + p).endswith(suffix)]
    if not hits:
        hits = [p for p in paths if ("/" + p).lower().endswith(suffix.lower())]
    if not hits:
        return None
    return max(hits, key=lambda p: (len(_common(p, near)), -len(p), p))


def _common(a, b):
    out = []
    for x, y in zip(a.split("/"), b.split("/")):
        if x != y:
            break
        out.append(x)
    return out


def _normalize_abs(path):
    return os.path.normpath(Path(path).as_posix())


@lru_cache(maxsize=None)
def _fetch_url(url):
    try:
        return urllib.request.urlopen(url, timeout=120).read()
    except urllib.error.URLError:
        return None


class Context:
    """Where one DAppSCAN file was audited: resolvers for it, per compiler."""

    def __init__(self, dappscan_root, project, original, npm, github=None, overrides=None):
        self.dappscan_root, self.project, self.npm = Path(dappscan_root), project, npm
        self.overrides = overrides or {}
        self.original = Path(original)
        self.base = self.original.parent
        self.github = github
        self._resolvers = {}

    def for_compiler(self, compiler, strict=True):
        """A resolver for one compiler; ``strict``: every flattened file's own version
        pragma must admit it (else only the compiler's verdict counts)."""
        if (compiler, strict) not in self._resolvers:
            self._resolvers[(compiler, strict)] = Resolver(self.dappscan_root, self.project, self.npm,
                                                           compiler, self.github, self.original, strict,
                                                           self.overrides)
        return self._resolvers[(compiler, strict)]


def dappscan_checkout(label_root, projects):
    """Partial checkout of InPlusLab/DAppSCAN at DAPPSCAN_COMMIT holding ``projects``
    (``DAppSCAN-source/contracts/<project>``); returns that contracts directory."""
    directory = Path(label_root) / "DAppSCAN"
    marker = directory / ".git" / ("hcg-%s" % sha256("\n".join(sorted(projects)).encode())[:16])
    if not marker.exists():
        if not (directory / ".git").exists():
            directory.mkdir(parents=True, exist_ok=True)
            _git(directory, "init", "-q")
            _git(directory, "remote", "add", "origin", DAPPSCAN_URL)
        _git(directory, "config", "core.sparseCheckout", "true")
        escape = lambda name: re.sub(r"([\[\]*?!])", r"\\\1", name)   # gitignore-style patterns
        (directory / ".git" / "info").mkdir(parents=True, exist_ok=True)
        (directory / ".git" / "info" / "sparse-checkout").write_text(
            "".join("/DAppSCAN-source/contracts/%s/\n" % escape(p) for p in sorted(projects)))
        if _git(directory, "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", DAPPSCAN_COMMIT) is None:
            raise RuntimeError("cannot fetch %s at %s" % (DAPPSCAN_URL, DAPPSCAN_COMMIT))
        _git(directory, "checkout", "-q", "--detach", DAPPSCAN_COMMIT)
        _git(directory, "read-tree", "-mu", "HEAD")
        if _git(directory, "rev-parse", "HEAD") != DAPPSCAN_COMMIT:
            raise RuntimeError("DAppSCAN checkout is not at %s" % DAPPSCAN_COMMIT)
        marker.write_text(DAPPSCAN_COMMIT)
    return directory / "DAppSCAN-source" / "contracts"
