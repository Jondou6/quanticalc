"""Jon's rule (Dec 30): no Apple build ships with an SDK below 27, and a
queued Mac runner can't hold up or fail the Windows/Android/snap/web release."""
from pathlib import Path
import yaml

CI = yaml.safe_load((Path(__file__).resolve().parents[1] / ".github" / "workflows" / "ci.yml").read_text())
JOBS = CI["jobs"]


def test_apple_builds_use_xcode_27():
    for name in ("ios", "mac-catalyst"):
        job = JOBS[name]
        assert job["runs-on"] == "xcode-27"
        runs = "\n".join(s.get("run", "") for s in job["steps"])
        assert '[[ "$a" == *[Bb]eta* ]] && continue' in runs
        assert '[ "${SDK%%.*}" -ge 27 ]' in runs and '[ "${XV%%.*}" -ge 27 ]' in runs


def test_release_waits_on_nothing_from_apple():
    needs = JOBS["release"]["needs"]
    assert not {"ios", "mac-catalyst", "desktop-mac"} & set(needs)
    assert all(m["os"] != "macos-latest" for m in JOBS["desktop"]["strategy"]["matrix"]["include"])
    assert JOBS["desktop-mac"]["steps"] == JOBS["desktop"]["steps"]
    assert set(JOBS["release-mac"]["needs"]) == {"release", "desktop-mac"}


def test_minutes_saved():
    # Jan 1: out of GitHub minutes. App builds don't run again on the merge
    # to main, docs alone run nothing, and newer PR pushes cancel older runs.
    on = CI.get("on", CI.get(True))
    assert "**.md" in on["pull_request"]["paths-ignore"]
    assert "workflow_dispatch" in on
    assert CI["concurrency"]["cancel-in-progress"]
    for job in ("desktop", "windows-store", "snap", "android"):
        assert JOBS[job]["if"] == "inputs.only != 'mac-catalyst' && (github.event_name != 'push' || startsWith(github.ref, 'refs/tags/'))"
    # Mac minutes are billed even here (#48): Mac jobs on tags and Run workflow
    for job in ("desktop-mac", "ios", "mac-catalyst"):
        assert "startsWith(github.ref, 'refs/tags/') || github.event_name == 'workflow_dispatch'" in JOBS[job]["if"]
    assert "MAC_CATALYST_READY" in JOBS["mac-catalyst"]["if"]


def test_run_workflow_can_run_mac_catalyst_alone():
    # Jan 1: "Run workflow" with only = mac-catalyst runs the tests and the
    # Mac Catalyst job, and no other Mac job, so one run uses one Mac job.
    on = CI.get("on", CI.get(True))
    only = on["workflow_dispatch"]["inputs"]["only"]
    assert only["options"] == ["all", "mac-catalyst"] and only["default"] == "all"
    skipped = ("web", "desktop", "desktop-mac", "windows-store", "snap", "android", "ios")
    for job in skipped:
        assert JOBS[job]["if"].startswith("inputs.only != 'mac-catalyst'")
    assert "inputs.only" not in JOBS["mac-catalyst"]["if"] and "if" not in JOBS["test"]
