"""Tests for the published site: tools/build_site.sh output, the landing page and the Pages workflow."""

import importlib.util
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build", ROOT / "t1-explorer" / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def assemble(tmp_path):
    out = tmp_path / "site"
    subprocess.run(["sh", str(ROOT / "tools" / "build_site.sh"), str(out)], check=True, capture_output=True)
    return out


def test_site_layout(tmp_path):
    out = assemble(tmp_path)
    assert sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()) == [
        ".nojekyll", "arena/index.html", "corrections/index.html", "index.html", "lie-detector/index.html",
        "t1-explorer/index.html"]
    assert (out / "t1-explorer" / "index.html").read_bytes() == (ROOT / "t1-explorer" / "index.html").read_bytes()
    assert (out / "lie-detector" / "index.html").read_bytes() == (ROOT / "site" / "lie-detector" / "index.html").read_bytes()


def test_landing_page_is_self_contained_and_links_resolve(tmp_path):
    out = assemble(tmp_path)
    html = (out / "index.html").read_text(encoding="utf-8")
    assert build.external_requests(html) == [] and build.plain_http(html) == []
    links = re.findall(r'href="([^"]+)"', html)
    local = [h for h in links if not h.startswith(("https://", "data:"))]
    assert sorted(set(local)) == ["arena/", "corrections/", "lie-detector/", "t1-explorer/"]
    assert all((out / h / "index.html").is_file() for h in local)
    assert any(h == "https://github.com/PTL26/paper-trail-lab/tree/main/skills/pre-registration" for h in links)
    assert (ROOT / "skills" / "pre-registration" / "SKILL.md").is_file()
    assert "Not investment advice." in html and "CC BY 4.0" in html and "MIT" in html


def test_landing_page_content():
    html = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    assert "<title>Paper Trail Lab</title>" in html
    assert "/plugin marketplace add PTL26/paper-trail-lab" in html
    assert "/plugin install pre-registration@paper-trail-lab" in html
    assert ("Honest Arena — a pre-registered forward test of popular open-source AI trading agents — "
            "starts soon.") in html
    assert "PLACEHOLDER" not in html and "substack.com/embed" not in html
    assert "prefers-color-scheme: dark" in html and 'name="viewport"' in html


def test_lie_detector_page():
    html = (ROOT / "site" / "lie-detector" / "index.html").read_text(encoding="utf-8")
    assert '<div class="eyebrow">Paper Trail Lab / free tool</div>' in html
    assert "<title>Backtest Lie Detector</title>" in html
    assert build.plain_http(html) == []


def test_workflow_pins_actions_and_publishes_the_assembled_site():
    wf = (ROOT / ".github" / "workflows" / "pages.yml").read_text()
    uses = re.findall(r"uses:\s*(\S+)", wf)
    assert uses and all(re.fullmatch(r"actions/[\w-]+@[0-9a-f]{40}", u) for u in uses)
    assert "sh tools/build_site.sh _site" in wf and "path: _site" in wf
    assert "site/**" in wf and "t1-explorer/index.html" in wf
    assert "pages: write" in wf and "id-token: write" in wf


def test_no_page_loads_anything_from_a_third_party_host(tmp_path):
    out = assemble(tmp_path)
    pages = sorted(out.rglob("*.html"))
    assert len(pages) == 5
    for page in pages:
        html = page.read_text(encoding="utf-8")
        assert build.external_requests(html) == [], page.relative_to(out)
        assert "fonts.googleapis.com" not in html and "fonts.gstatic.com" not in html


SUBSCRIBE = "https://papertraillab.substack.com/subscribe"


def test_every_page_links_to_email_sign_up(tmp_path):
    out = assemble(tmp_path)
    for rel in ("index.html", "t1-explorer/index.html", "lie-detector/index.html", "arena/index.html",
                "corrections/index.html"):
        html = (out / rel).read_text(encoding="utf-8")
        assert f'href="{SUBSCRIBE}"' in html, rel
        assert "Get updates by email — free" in html, rel
        assert "<iframe" not in html, rel


def test_arena_page(tmp_path):
    out = assemble(tmp_path)
    html = (out / "arena" / "index.html").read_text(encoding="utf-8")
    assert "<title>Honest Arena</title>" in html and "Not investment advice" in html
    assert "Freeze date: 22 November 2026" in html
    assert "No reports yet" not in html
    assert 'href="https://github.com/PTL26/paper-trail-lab/tree/main/arena-data/public/weekly"' in html
    for text in ("16–20 November 2026", "22 November 2026", "24 November 2026 to 22 February 2027",
                 "By 1 March 2027", "c1a9e5cecfdd6ed556601192e7c1d2b7c9c9cd357bf44826d9e503b2dd8e9529", "Weekly reports"):
        assert text in html, text
    for p in ("<th>A</th>", "<th>C</th>", "<th>D</th>"):
        assert p in html
    assert "published at freeze" not in html and "/blob/main/docs/HONEST_ARENA_PREREG" not in html
    m = re.search(r'href="https://github.com/PTL26/paper-trail-lab/blob/([0-9a-f]{40})/docs/HONEST_ARENA_PREREG.md"', html)
    assert m, "the rules link must point at the frozen commit, not main"
    assert re.search(r'href="https://github.com/PTL26/paper-trail-lab/raw/[0-9a-f]{40}/docs/HONEST_ARENA_PREREG.md.ots"', html)
    import hashlib, subprocess
    frozen = subprocess.run(["git", "-C", str(ROOT), "show", f"{m.group(1)}:docs/HONEST_ARENA_PREREG.md"],
                            capture_output=True, check=True).stdout
    assert hashlib.sha256(frozen).hexdigest() in html
    assert (ROOT / "docs" / "HONEST_ARENA_PREREG.md.ots").is_file()
    for h in re.findall(r'href="(\.\./[^"]*)"', html):
        assert (out / "arena" / h / "index.html").resolve().is_file(), h
    assert "prefers-color-scheme: dark" in html and 'name="viewport"' in html


def test_corrections_page(tmp_path):
    out = assemble(tmp_path)
    html = (out / "corrections" / "index.html").read_text(encoding="utf-8")
    assert "<h1>Corrections</h1>" in html and "No corrections yet." not in html
    assert "2026-11-30 — Day 1 failure and pilot billing tier" in html
    assert "2026-12-16 — Day 15 Dec not run (delayed schedule)" in html
    assert html.index('id="2026-12-16"') < html.index('id="2026-11-30"')
    assert "Update, 30 Nov: until this date, the public run logs" in html
    assert "past committed decisions are never edited" in html
    for h in re.findall(r'href="(\.\./[^"]*)"', html):
        assert (out / "corrections" / h / "index.html").resolve().is_file(), h


def test_landing_footer_links_the_new_pages():
    html = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    footer = html[html.index("<footer>"):]
    assert 'href="arena/"' in footer and 'href="corrections/"' in footer


def test_arena_page_has_the_disclosure(tmp_path):
    from arena.publish import DISCLOSURE
    import re as _re
    html = (assemble(tmp_path) / "arena" / "index.html").read_text(encoding="utf-8")
    text = _re.sub(r"\s+", " ", html)
    assert DISCLOSURE in text


def test_arena_page_links_the_post_hoc_file_once(tmp_path):
    html = (assemble(tmp_path) / "arena" / "index.html").read_text(encoding="utf-8")
    assert html.count("https://github.com/PTL26/paper-trail-lab/blob/main/docs/HONEST_ARENA_POSTHOC.md") == 1
    assert "never decides the verdict" in html
    assert (ROOT / "docs" / "HONEST_ARENA_POSTHOC.md").is_file()
