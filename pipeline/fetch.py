"""Download every Queensland Health quarterly ED file from the open-data portal.

Uses the portal's CKAN API to list the dataset's resources, downloads each data
file into data/raw/, and writes data/raw/manifest.json (resource id, source URL,
size, SHA-256). Prints whether anything changed since the last manifest, and
writes `changed=true|false` to $GITHUB_OUTPUT when run in GitHub Actions.

Usage: python pipeline/fetch.py [raw_dir]
"""
import hashlib, json, os, re, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gha import report_errors, notice  # noqa: E402

PORTAL = "https://www.data.qld.gov.au"
DATASET = "emergency-departments-quarterly-data"
DATA_FORMATS = {"csv", "xls", "xlsx"}
# Documentation resources that sometimes sit beside the data files.
NOT_DATA = re.compile(r"dictionar|metadata|definition|description|readme|notes", re.I)
UA = {"User-Agent": "qld-ed-pipeline/1.0 (+https://github.com/ZachStreet/qld-ed-performance)"}


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                body = r.read()
                if not body:
                    raise IOError(f"empty response: HTTP {r.status} from {r.geturl()}; "
                                  f"headers {dict(r.headers)}")
                return body
        except Exception as e:  # network blips: back off and retry
            if i == tries - 1:
                raise
            print(f"retry {url}: {e}", file=sys.stderr)
            time.sleep(2 ** (i + 1))


def resources():
    meta = json.loads(get(f"{PORTAL}/api/3/action/package_show?id={DATASET}"))
    if not meta.get("success"):
        sys.exit(f"CKAN package_show failed: {meta.get('error')}")
    pkg = meta["result"]
    out = []
    for r in pkg["resources"]:
        url = r.get("url") or ""
        ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lstrip(".").lower()
        fmt = (r.get("format") or ext).lower()
        if fmt not in DATA_FORMATS and ext not in DATA_FORMATS:
            continue
        if NOT_DATA.search(r.get("name") or "") or NOT_DATA.search(url):
            continue
        out.append(r)
    return pkg, out


def filename(r):
    # Same convention as the original analysis: first 8 chars of the resource id + the file's own name.
    base = os.path.basename(urllib.parse.urlparse(r["url"]).path)
    return f"{r['id'][:8]}-{urllib.parse.unquote(base)}"


@report_errors("Fetch")
def main(raw="data/raw"):
    os.makedirs(raw, exist_ok=True)
    mpath = os.path.join(raw, "manifest.json")
    old = json.load(open(mpath)) if os.path.exists(mpath) else {"files": []}
    old_hash = {f["file"]: f["sha256"] for f in old["files"]}

    pkg, res = resources()
    if not res:
        sys.exit("No data resources found: has the dataset moved?")
    files = []
    for r in res:
        name = filename(r)
        body = get(r["url"])
        sha = hashlib.sha256(body).hexdigest()
        if old_hash.get(name) != sha:
            with open(os.path.join(raw, name), "wb") as f:
                f.write(body)
        files.append({"file": name, "resource_id": r["id"], "name": r.get("name"), "url": r["url"],
                      "last_modified": r.get("last_modified") or r.get("created"),
                      "bytes": len(body), "sha256": sha})
    files.sort(key=lambda f: f["file"])

    # Files that disappeared from the portal are removed, so raw/ mirrors the source.
    gone = sorted(set(old_hash) - {f["file"] for f in files})
    for g in gone:
        p = os.path.join(raw, g)
        if os.path.exists(p):
            os.remove(p)
    new = sorted(f["file"] for f in files if f["file"] not in old_hash)
    revised = sorted(f["file"] for f in files if f["file"] in old_hash and old_hash[f["file"]] != f["sha256"])
    changed = bool(new or revised or gone)

    json.dump({"dataset": f"{PORTAL}/dataset/{DATASET}", "licence": pkg.get("license_title"),
               "files": files},
              open(mpath, "w"), indent=2)
    notice("Fetch", [f"{len(files)} data files from the portal; new: {new or 'none'}; revised: {revised or 'none'}; "
                     f"removed: {gone or 'none'}"] + [f"{f['file']} ({f['bytes']:,} bytes)" for f in files])
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"changed={'true' if changed else 'false'}\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
