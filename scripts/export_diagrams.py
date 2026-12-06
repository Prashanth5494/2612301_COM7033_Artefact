# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Export the draw.io diagram sources in docs/diagrams/ to PNG and SVG.

The diagrams were drawn and checked in draw.io (app.diagrams.net). This script
uses draw.io's own embed API (https://www.drawio.com/doc/faq/embed-mode) in a
headless browser, so the images are rendered by draw.io itself:
  1. open embed.diagrams.net and wait for its "init" message
  2. send {"action": "load", "xml": ...}
  3. send {"action": "export", "format": "png" | "svg"} and save the result

Usage:  python scripts/export_diagrams.py
"""

import base64
from pathlib import Path

from playwright.sync_api import sync_playwright

DIAGRAMS = Path(__file__).resolve().parent.parent / "docs" / "diagrams"
EMBED_URL = "https://embed.diagrams.net/?embed=1&proto=json&spin=0&noSaveBtn=1&noExitBtn=1"
# The draw.io CDN refuses the default "HeadlessChrome" user agent, so a normal
# desktop browser user agent is sent instead.
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36")

# The host page records every message from draw.io from the very start, so the
# early "init" message is never missed.
HOST_PAGE = f"""<html><body style="margin:0">
<script>
  window.__events = [];
  window.addEventListener('message', (e) => {{
    try {{ window.__events.push(JSON.parse(e.data)); }} catch (err) {{}}
  }});
</script>
<iframe id="drawio" src="{EMBED_URL}" style="width:1600px;height:1200px;border:0"></iframe>
</body></html>"""

EXPORT_JS = """
async ([xml, format]) => {
  const target = document.getElementById('drawio').contentWindow;
  const waitFor = async (name, fromIndex) => {
    for (let i = 0; i < 600; i++) {
      const hit = window.__events.slice(fromIndex).find((m) => m.event === name);
      if (hit) return hit;
      await new Promise((r) => setTimeout(r, 100));
    }
    throw new Error('timed out waiting for ' + name);
  };
  await waitFor('init', 0);
  let mark = window.__events.length;
  target.postMessage(JSON.stringify({action: 'load', xml: xml, autosave: 0}), '*');
  await waitFor('load', mark);
  mark = window.__events.length;
  const options = {action: 'export', format: format, background: '#ffffff', border: 16};
  if (format === 'png') { options.scale = 2; }
  target.postMessage(JSON.stringify(options), '*');
  return (await waitFor('export', mark)).data;
}
"""


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 1600, "height": 1200}, user_agent=USER_AGENT)
        page = context.new_page()
        page.set_content(HOST_PAGE)
        for src in sorted(DIAGRAMS.glob("*.drawio")):
            xml = src.read_text(encoding="utf-8")
            for fmt in ("png", "svg"):
                data = page.evaluate(EXPORT_JS, [xml, fmt])
                header, payload = data.split(",", 1)
                raw = base64.b64decode(payload) if ";base64" in header else payload.encode("utf-8")
                out = src.with_suffix(f".{fmt}")
                out.write_bytes(raw)
                print(f"{out.name}: {len(raw):,} bytes")
        browser.close()


if __name__ == "__main__":
    main()
