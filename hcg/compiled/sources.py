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

    def pick(self, name, subpaths, compiler, ranges=()):
        """(version, root) of the newest release that every range in ``ranges`` admits
        (stable releases before pre-releases), in which every one of ``subpaths``
        exists and its closure admits ``compiler``; None if none."""
        for candidate, tarball in self.versions(name):
            core = re.match(r"\d+\.\d+\.\d+", candidate).group(0)
            if not all(_admits(core, r) for r in ranges):
                continue
            root = self.root(name, candidate, tarball)
            if all(self.closure_admits(root, sub, compiler) for sub in subpaths):
                return candidate, root
        return None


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
        """"owner/repo" holding ``commit`` whose name is ``repo_name`` (None if none)."""
        path = self.cache / "locate" / ("%s.json" % commit)
        if not path.exists():
            found = self.api("search/commits?q=hash:%s" % commit) or {}
            names = sorted({i["repository"]["full_name"] for i in found.get("items", [])})
            same = [n for n in names if n.split("/")[1].lower() == repo_name.lower()]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps((same or names or [None])[0]))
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
            spec = ref if re.fullmatch(r"[0-9a-f]{40}", ref) else "refs/tags/%s:refs/tags/%s" % (ref, ref)
            if _git(directory, "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", spec) is None:
                return None
            marker.write_text(ref)
        return directory

    def tree(self, repo, commit):
        directory = self._checkout(repo, commit)
        listing = directory and _git(directory, "ls-tree", "-r", "--name-only", commit)
        return listing.split("\n") if listing else []

    def submodules(self, repo, commit):
        """{path: (owner/repo, commit)} of the GitHub submodules pinned at ``commit``."""
        directory = self._checkout(repo, commit)
        listing = directory and _git(directory, "ls-tree", "-r", commit)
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
        result = subprocess.run(["git", "-C", str(directory), "show", "%s:%s" % (commit, path)],
                                capture_output=True, timeout=300)
        return result.stdout if result.returncode == 0 else None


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

    def __init__(self, dappscan_root, project, npm, compiler, github=None, target=None, strict=True):
        self.dappscan_root = Path(dappscan_root)
        self.project_root = self.dappscan_root / project
        self.project = project
        self.npm, self.compiler, self.github = npm, compiler, github
        self.strict = strict                 # npm releases must admit the compiler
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
        """The audited commit's copy of a file the snapshot lacks (None if not there)."""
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
        """Source for ``spec`` imported by ``importer`` (a Source, or the target's base)."""
        base = importer.base if isinstance(importer, Source) else Path(importer)
        package = importer.package if isinstance(importer, Source) else None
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
            hit = self._closest(_normalize(spec), base)
            if hit is not None:
                return self._dappscan(hit)
            if "node_modules/" in spec:          # a relative path into the npm tree
                return self.resolve(spec.split("node_modules/", 1)[1], importer)
            found = self._repository(spec, base)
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
        return self._package(spec)

    def _package(self, spec):
        name, subpath, alias = split_package(spec)
        if not subpath:
            raise Unresolved("package import %s names no file" % spec)
        key = (name, alias)
        needs = self.needs.setdefault(key, set())
        if subpath not in needs:
            needs.add(subpath)
            declared = self.manifest_range(name)
            picked = None
            compiler = self.compiler if self.strict else None
            for ranges in ([r for r in (alias, declared) if r], [alias] if alias else []):
                picked = self.npm.pick(name, sorted(needs), compiler, ranges)
                if picked is not None:
                    break
            if picked is None:
                needs.discard(subpath)
                # the package's own layout differs from the import path by a top folder
                variants = ([subpath[len("contracts/"):]] if subpath.startswith("contracts/") else []) + \
                    ["contracts/" + subpath, "src/" + subpath]
                for variant in variants:
                    if variant not in needs and self.npm.pick(name, sorted(needs | {variant}), compiler, [alias] if alias else []):
                        return self._package("%s/%s" % (spec[:len(spec) - len(subpath) - 1], variant))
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
        match = _GITHUB_BLOB.fullmatch(url)
        raw = ("https://raw.githubusercontent.com/%s/%s/%s/%s" % match.groups()) if match else url
        data = _fetch_url(raw)
        if data is None:
            raise Unresolved("URL import %s unavailable" % url)
        return Source("url:" + raw, data, dict(kind="url", url=raw), base="url:" + raw)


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

    def __init__(self, dappscan_root, project, original, npm, github=None):
        self.dappscan_root, self.project, self.npm = Path(dappscan_root), project, npm
        self.original = Path(original)
        self.base = self.original.parent
        self.github = github
        self._resolvers = {}

    def for_compiler(self, compiler, strict=True):
        """A resolver for one compiler; ``strict``: every flattened file's own version
        pragma must admit it (else only the compiler's verdict counts)."""
        if (compiler, strict) not in self._resolvers:
            self._resolvers[(compiler, strict)] = Resolver(self.dappscan_root, self.project, self.npm,
                                                           compiler, self.github, self.original, strict)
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
