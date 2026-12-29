"""Build the CamBold Pages site from release tags, or run a loopback preview."""
import argparse
import hashlib
import io
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
TAG = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-doc\.([1-9][0-9]*))?")
MARKER = '<script id="wiki-releases" type="application/json">{}</script>'
PAGES = ("README.md", "_sidebar.md", "_navbar.md", "404.md",
         "chapter-1.md", "chapter-2.md", "chapter-3.md")
CONTENT = [lang + page for lang in ("", "en/") for page in PAGES]
LINK = re.compile(r'!?\[[^\]\n]*\]\(([^)\s]+)|(?:src|href)=["\']([^"\']+)', re.I)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def catalogue(tags):
    releases = {}
    for tag in tags:
        match = TAG.fullmatch(tag)
        if not match:
            continue
        major, minor, edit = map(int, match.groups("0"))
        releases.setdefault((major, minor), {})[edit] = tag
    result = {}
    for major, minor in sorted(releases, reverse=True):
        variants = releases[major, minor]
        if 0 not in variants:
            raise ValueError(f"Missing base tag v{major}.{minor} for documentation correction")
        result[f"v{major}.{minor}"] = variants[max(variants)]
    return result


def snapshot(destination, ref):
    """Export Markdown and images only. The shared UI always comes from main."""
    if ref is None:
        for name in CONTENT:
            target = destination / name
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ROOT / name, target)
        shutil.copytree(ROOT / "assets/images", destination / "assets/images")
        digest = hashlib.sha256()
        for name in CONTENT:
            digest.update((destination / name).read_bytes())
        return "draft-" + digest.hexdigest()[:16]
    commit = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
    raw = git("archive", "--format=tar", commit, "--", *CONTENT, "assets/images")
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        for item in archive:
            if item.isdir():
                continue
            path = (destination / item.name).resolve()
            if not item.isfile() or destination not in path.parents or "\\" in item.name:
                raise ValueError(f"Invalid file in {ref}: {item.name}")
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("wb") as out:
                shutil.copyfileobj(archive.extractfile(item), out)
    return commit


def validate(folder):
    for name in CONTENT + ["index.html"]:
        file = folder / name
        body = file.read_text(encoding="utf-8-sig")
        if not body.strip():
            raise ValueError(f"Empty document: {file}")
        body = re.sub(r"^ *(```|~~~).*?^ *\1", "", body, flags=re.M | re.S)
        for link in LINK.finditer(body):
            url = urlsplit(link[1] or link[2])
            if url.scheme or url.netloc:
                continue
            if not url.path and url.fragment.startswith("/"):
                target = unquote(url.fragment.split("?", 1)[0])
                if not target.endswith(("/", ".md")):
                    target += ".md"
            elif url.path:
                target = unquote(url.path)
            else:
                continue
            base = folder if target.startswith("/") else file.parent
            path = (base / target.lstrip("/")).resolve()
            if path.is_dir():
                path = path / "README.md"
            if folder not in path.parents or not path.is_file():
                raise ValueError(f"{folder.name}/{name}: missing link {target}")
    vendor = folder / "assets/vendor"
    for entry in json.loads((vendor / "manifest.json").read_bytes())["files"]:
        if hashlib.sha256((vendor / entry["path"]).read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError("Vendor checksum mismatch: " + entry["path"])


def build(out, releases, preview=False):
    if not releases:
        raise ValueError("No release tags. Push a tag such as v1.0 or use --preview v1.0.")
    out = Path(out).resolve()
    out.mkdir(parents=True)
    template = (ROOT / "index.html").read_text(encoding="utf-8")
    if template.count(MARKER) != 1:
        raise ValueError("Missing release catalogue placeholder")
    versions = list(releases)
    latest = versions[0]
    revisions = {}
    for version, ref in releases.items():
        site = out / version
        site.mkdir()
        revisions[version] = snapshot(site, ref)
        for file in ("site.js", "version.js", "site.css"):
            shutil.copyfile(ROOT / "assets" / file, site / "assets" / file)
        shutil.copytree(ROOT / "assets/vendor", site / "assets/vendor")
        # The shared chrome uses the current favicon even for older SVG-era pages.
        favicon = site / "assets/images/mark.webp"
        if not favicon.exists():
            shutil.copyfile(ROOT / "assets/images/mark.webp", favicon)
        print(version, ref or "working tree", revisions[version][:12])

    # Keep direct Markdown, image and hash links at the original site root valid.
    shutil.copytree(out / latest, out, dirs_exist_ok=True)
    manifest = {"latest": latest, "versions": versions, "revisions": revisions, "preview": preview}
    (out / "versions.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (out / ".nojekyll").touch()
    for version, folder in [(latest, out)] + [(v, out / v) for v in versions]:
        data = {"current": version, "versions": versions, "revision": revisions[version],
                "preview": preview, "root": "./" if folder == out else "../"}
        html = template.replace(MARKER, MARKER.replace("{}", json.dumps(data)))
        (folder / "index.html").write_text(html, encoding="utf-8")
        validate(folder)
    print(f"Checked {len(versions)} version(s). Default: {latest}")


class Preview(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="New target directory, e.g. _site")
    parser.add_argument("--preview", metavar="vX.Y", help="Use working tree for this preview version")
    parser.add_argument("--history", action="append", default=[], metavar="vX.Y=COMMIT",
                        help="Additional preview snapshot, never used by Pages")
    parser.add_argument("--serve", type=int, metavar="PORT", help="Serve locally at /docs/")
    args = parser.parse_args()
    if not args.output and not args.serve:
        parser.error("Specify --output or --serve")
    if args.output and args.output.exists():
        parser.error(f"Choose a new directory for --output: {args.output}")
    if args.history and not args.preview:
        parser.error("--history requires --preview")
    tags = git("tag", "--list", "v*").decode().splitlines()
    refs = {v: "refs/tags/" + tag for v, tag in catalogue(tags).items()}
    if args.preview:
        for spec in args.history:
            name, sep, commit = spec.partition("=")
            if not sep or not re.fullmatch("[a-fA-F0-9]{7,40}", commit):
                parser.error("Use --history vX.Y=COMMIT with a commit hash")
            refs[name] = commit
        refs[args.preview] = None
        if any(not TAG.fullmatch(v) or "-doc." in v for v in refs):
            parser.error("Use vX.Y, for example v1.0")
        refs = {v: refs[v] for v in catalogue(refs)}
    with tempfile.TemporaryDirectory(prefix="cambold-pages-") as temp:
        site = Path(temp) / "docs"
        build(site, refs, bool(args.preview))
        if args.output:
            shutil.copytree(site, args.output)
        if args.serve:
            handler = partial(Preview, directory=temp)
            with ThreadingHTTPServer(("127.0.0.1", args.serve), handler) as server:
                print(f"http://127.0.0.1:{server.server_port}/docs/", flush=True)
                try:
                    server.serve_forever()
                except KeyboardInterrupt:
                    pass


if __name__ == "__main__":
    main()
