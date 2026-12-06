"""Turn an uncaught exception into a GitHub Actions error annotation, so the cause
shows on the run (and through the checks API) without opening the full log."""
import functools, os, sys, traceback


def report_errors(step):
    def wrap(fn):
        @functools.wraps(fn)
        def run(*a, **k):
            try:
                return fn(*a, **k)
            except BaseException as e:
                if isinstance(e, SystemExit) and e.code in (0, None):
                    raise
                if os.environ.get("GITHUB_ACTIONS"):
                    tb = traceback.format_exc().strip().splitlines()[-12:]
                    msg = "%0A".join(l.replace("%", "%25") for l in tb)
                    print(f"::error title={step} failed::{msg}", flush=True)
                raise
        return run
    return wrap


def notice(title, lines):
    print(f"\n== {title} ==\n" + "\n".join(lines))
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::notice title={title}::" + "%0A".join(l.replace("%", "%25") for l in lines), flush=True)
