import argparse
import base64
import ipaddress
import json
import math
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

VIEWPORTS = ((1440, 900), (768, 900), (390, 844))
JPEG_QUALITY = 70
MAX_FULL_PAGE_HEIGHT = 4000
MAX_SLICE_HEIGHT = 1200
MAX_IMAGE_ANALYSIS_PER_TURN = 6
SECRET_PATTERNS = tuple(
    re.compile(pattern)
    for pattern in (
        r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
        r"(?i)\b(?:api[_-]?key|token|access[_-]?token|auth[_-]?token|client[_-]?secret|password|passwd|secret)\b\s*[:=]\s*['\"][^'\"\r\n]{8,}['\"]",
        r"\bgh[pousr]_[A-Za-z0-9]{20,}\b",
        r"\bgithub_pat_[A-Za-z0-9_]{20,}\b",
    )
)

DOM_METRICS_SCRIPT = r"""() => {
  const describe = (el) => {
    const rect = el.getBoundingClientRect();
    const text = (el.getAttribute('aria-label') || el.getAttribute('alt') || el.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 160);
    return {
      tag: el.tagName.toLowerCase(),
      id: (el.id || '').slice(0, 80),
      class: typeof el.className === 'string' ? el.className.slice(0, 120) : '',
      role: el.getAttribute('role') || '',
      name: text,
      rect: {x: Math.round(rect.x), y: Math.round(rect.y), width: Math.round(rect.width), height: Math.round(rect.height)}
    };
  };
  const visible = (el) => {
    const style = getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    return style.display !== 'none' && style.visibility !== 'hidden' && Number(style.opacity) !== 0 && rect.width > 0 && rect.height > 0;
  };
  const safeUrl = (value) => {
    try {
      const url = new URL(value, location.href);
      url.username = '';
      url.password = '';
      url.search = '';
      url.hash = '';
      return url.href;
    } catch { return ''; }
  };
  const elements = [...document.querySelectorAll('body *')].filter(visible).slice(0, 500);
  const overflow = elements.filter((el) => {
    const rect = el.getBoundingClientRect();
    return rect.right > innerWidth + 1 || rect.left < -1 || el.scrollWidth > el.clientWidth + 1;
  }).slice(0, 50).map(describe);
  const clickable = [...document.querySelectorAll('a,button,input,select,textarea,[role="button"]')].filter(visible).slice(0, 200);
  const overlaps = [];
  for (let i = 0; i < clickable.length && overlaps.length < 20; i += 1) {
    const a = clickable[i].getBoundingClientRect();
    for (let j = i + 1; j < clickable.length && overlaps.length < 20; j += 1) {
      const b = clickable[j].getBoundingClientRect();
      const width = Math.min(a.right, b.right) - Math.max(a.left, b.left);
      const height = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      if (width > 2 && height > 2 && !clickable[i].contains(clickable[j]) && !clickable[j].contains(clickable[i])) {
        overlaps.push({a: describe(clickable[i]), b: describe(clickable[j]), intersection: {width: Math.round(width), height: Math.round(height)}});
      }
    }
  }
  const parseColor = (value) => {
    const match = value.match(/rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:\s*[,/]\s*([\d.]+))?\s*\)/);
    return match ? {rgb: [Number(match[1]), Number(match[2]), Number(match[3])], alpha: match[4] === undefined ? 1 : Number(match[4])} : null;
  };
  const luminance = (rgb) => {
    const values = rgb.map((value) => {
      const channel = value / 255;
      return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
    });
    return values[0] * 0.2126 + values[1] * 0.7152 + values[2] * 0.0722;
  };
  const background = (el) => {
    let current = el;
    while (current) {
      const color = parseColor(getComputedStyle(current).backgroundColor);
      if (color && color.alpha >= 0.95) return color.rgb;
      current = current.parentElement;
    }
    return [255, 255, 255];
  };
  const contrastSamples = elements.filter((el) => [...el.childNodes].some((node) => node.nodeType === Node.TEXT_NODE && node.textContent.trim())).slice(0, 80).map((el) => {
    const style = getComputedStyle(el);
    const foreground = parseColor(style.color);
    if (!foreground || foreground.alpha < 0.95) return {element: describe(el), inconclusive: true};
    const back = background(el);
    const first = luminance(foreground.rgb);
    const second = luminance(back);
    const ratio = (Math.max(first, second) + 0.05) / (Math.min(first, second) + 0.05);
    const size = parseFloat(style.fontSize);
    const weight = Number(style.fontWeight) || 400;
    const large = size >= 24 || (size >= 18.66 && weight >= 700);
    const required = large ? 3 : 4.5;
    return {element: describe(el), ratio: Math.round(ratio * 100) / 100, required, pass: ratio >= required, fontSize: size, fontWeight: weight, inconclusive: false};
  });
  const meta = (selector, attribute) => document.querySelector(selector)?.getAttribute(attribute) || '';
  return {
    viewport: {width: innerWidth, height: innerHeight, devicePixelRatio},
    document: {scrollWidth: document.documentElement.scrollWidth, clientWidth: document.documentElement.clientWidth, scrollHeight: document.documentElement.scrollHeight},
    metadata: {
      lang: document.documentElement.lang,
      title: document.title.slice(0, 300),
      description: meta('meta[name="description"]', 'content').slice(0, 500),
      openGraphTitle: meta('meta[property="og:title"]', 'content').slice(0, 300),
      openGraphDescription: meta('meta[property="og:description"]', 'content').slice(0, 500),
      openGraphImage: safeUrl(meta('meta[property="og:image"]', 'content')),
      canonical: safeUrl(meta('link[rel="canonical"]', 'href')),
      h1Count: document.querySelectorAll('h1').length
    },
    overflow,
    overlaps,
    contrastSamples,
    images: [...document.images].slice(0, 100).map((image) => ({src: safeUrl(image.currentSrc || image.src), alt: image.alt.slice(0, 300), complete: image.complete, naturalWidth: image.naturalWidth, loading: image.loading})),
    links: [...document.querySelectorAll('a[href]')].slice(0, 150).map((link) => ({href: safeUrl(link.href), name: (link.innerText || link.getAttribute('aria-label') || '').trim().slice(0, 160), emptyName: !(link.innerText || link.getAttribute('aria-label') || '').trim(), blankWithoutNoopener: link.target === '_blank' && !link.rel.includes('noopener')})),
    lineHeight: (() => {
      const paragraphs = [...document.querySelectorAll('p,li')].filter(visible).slice(0, 50);
      return paragraphs.map((el) => {
        const style = getComputedStyle(el);
        const size = parseFloat(style.fontSize);
        const height = parseFloat(style.lineHeight);
        return {element: describe(el), fontSize: size, lineHeight: style.lineHeight, ratio: Number.isFinite(height) && size ? Math.round((height / size) * 100) / 100 : null};
      });
    })()
  };
}"""

PERFORMANCE_SCRIPT = r"""() => {
  const navigation = performance.getEntriesByType('navigation')[0];
  const resources = performance.getEntriesByType('resource');
  return {
    domContentLoadedMs: navigation ? Math.round(navigation.domContentLoadedEventEnd) : null,
    loadMs: navigation ? Math.round(navigation.loadEventEnd) : null,
    resourceCount: resources.length,
    transferBytes: resources.reduce((total, resource) => total + (resource.transferSize || 0), 0),
    slowestResourceMs: resources.length ? Math.round(Math.max(...resources.map((resource) => resource.duration))) : 0
  };
}"""

REDUCED_MOTION_SCRIPT = r"""() => {
  const moving = [...document.querySelectorAll('body *')].filter((el) => {
    const style = getComputedStyle(el);
    const animation = style.animationName !== 'none' && parseFloat(style.animationDuration) > 0;
    const transition = style.transitionProperty !== 'none' && style.transitionDuration.split(',').some((value) => parseFloat(value) > 0);
    return animation || transition;
  }).slice(0, 50);
  return {matchesReduce: matchMedia('(prefers-reduced-motion: reduce)').matches, elementsWithMotion: moving.length, samples: moving.map((el) => ({tag: el.tagName.toLowerCase(), id: el.id, animation: getComputedStyle(el).animationName, animationDuration: getComputedStyle(el).animationDuration, transitionDuration: getComputedStyle(el).transitionDuration}))};
}"""


def contains_secret(text: str) -> bool:
    return any(pattern.search(text) for pattern in SECRET_PATTERNS)


def validate_url(url: str) -> None:
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username or parts.password or parts.query or parts.fragment:
        raise ValueError("URL HTTP(S) loopback sans identifiant, requête ou fragment requise.")
    hostname = parts.hostname.casefold()
    if hostname != "localhost" and not ipaddress.ip_address(hostname).is_loopback:
        raise ValueError("URL limitée à la boucle locale.")


def safe_error(error: BaseException) -> str:
    text = str(error).replace("\n", " ")
    return "[sortie masquée : secret possible]" if contains_secret(text) else text[:1500]


def keyboard_metrics(page: object) -> list[dict[str, object]]:
    samples = []
    for _ in range(15):
        page.keyboard.press("Tab")
        samples.append(
            page.evaluate(
                r"""() => {
                  const el = document.activeElement;
                  if (!el) return null;
                  const style = getComputedStyle(el);
                  return {tag: el.tagName.toLowerCase(), id: el.id, name: (el.getAttribute('aria-label') || el.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 160), outline: `${style.outlineStyle} ${style.outlineWidth} ${style.outlineColor}`, boxShadow: style.boxShadow};
                }"""
            )
        )
    return samples


def accessibility_metrics(context: object, page: object) -> dict[str, object]:
    session = context.new_cdp_session(page)
    tree = session.send("Accessibility.getFullAXTree")
    nodes = [
        {"role": node.get("role", {}).get("value", ""), "name": node.get("name", {}).get("value", "")[:160]}
        for node in tree.get("nodes", [])
        if not node.get("ignored", False)
    ][:300]
    return {"nodeCount": len(nodes), "nodes": nodes}


def full_page_captures(cdp: object, output: Path, width: int) -> list[str]:
    layout = cdp.send("Page.getLayoutMetrics")
    content_height = math.ceil(layout["cssContentSize"]["height"])
    height = min(content_height, MAX_FULL_PAGE_HEIGHT)
    captures = []
    for offset in range(0, height, MAX_SLICE_HEIGHT):
        slice_height = min(MAX_SLICE_HEIGHT, height - offset)
        result = cdp.send(
            "Page.captureScreenshot",
            {
                "format": "jpeg",
                "quality": JPEG_QUALITY,
                "clip": {"x": 0, "y": offset, "width": width, "height": slice_height, "scale": 1},
                "captureBeyondViewport": True,
            },
        )
        path = output / f"full-{width}-{offset}.jpg"
        path.write_bytes(base64.b64decode(result["data"]))
        captures.append(str(path))
    return captures


def run(args: argparse.Namespace, playwright: object) -> dict[str, object]:
    validate_url(args.url)
    root = Path.cwd().resolve()
    qa_root = (root / ".web-studio" / "qa").resolve()
    output = (root / args.output).resolve()
    output.relative_to(qa_root)
    output.mkdir(parents=True, exist_ok=True)
    manifest = {
        "status": "completed",
        "url": args.url,
        "limits": {
            "viewports": [{"width": width, "height": height} for width, height in VIEWPORTS],
            "deviceScaleFactor": 1,
            "jpegQuality": JPEG_QUALITY,
            "maxFullPageHeight": MAX_FULL_PAGE_HEIGHT,
            "maxSliceHeight": MAX_SLICE_HEIGHT,
            "maxImagesAnalyzedPerTurn": MAX_IMAGE_ANALYSIS_PER_TURN,
        },
        "captures": [],
        "results": [],
        "tests_not_executed": ["Validation HTTP des liens externes non exécutée : la QA cible uniquement la boucle locale."],
    }
    with playwright.sync_api.sync_playwright() as sync_playwright:
        browser = sync_playwright.chromium.launch(headless=True)
        try:
            for width, height in VIEWPORTS:
                context = browser.new_context(
                    viewport={"width": width, "height": height},
                    device_scale_factor=1,
                    locale="fr-FR",
                )
                page = context.new_page()
                console = []
                page_errors = []
                request_failures = []
                page.on("console", lambda message: console.append({"type": message.type, "text": message.text[:500]}) if message.type in {"error", "warning"} else None)
                page.on("pageerror", lambda error: page_errors.append(str(error)[:500]))
                page.on("requestfailed", lambda request: request_failures.append({"url": request.url.split("?")[0][:500], "failure": request.failure}))
                response = page.goto(args.url, wait_until="load", timeout=30_000)
                page.wait_for_timeout(500)
                body_text = page.locator("body").inner_text()
                if contains_secret(body_text):
                    raise RuntimeError("Inspection arrêtée : secret possible dans le texte de la page.")
                capture = output / f"viewport-{width}x{height}.jpg"
                page.screenshot(path=str(capture), type="jpeg", quality=JPEG_QUALITY, full_page=False, animations="disabled")
                captures = [str(capture)]
                metrics = page.evaluate(DOM_METRICS_SCRIPT)
                metrics["performance"] = page.evaluate(PERFORMANCE_SCRIPT)
                metrics["keyboard"] = keyboard_metrics(page)
                metrics["httpStatus"] = response.status if response else None
                metrics["console"] = console[-50:]
                metrics["pageErrors"] = page_errors[-50:]
                metrics["requestFailures"] = request_failures[-50:]
                cdp = context.new_cdp_session(page)
                try:
                    metrics["accessibility"] = accessibility_metrics(context, page)
                except Exception as error:
                    metrics["accessibility"] = {"error": safe_error(error)}
                    manifest["tests_not_executed"].append(f"Arbre d’accessibilité à {width}px : {safe_error(error)}")
                page.emulate_media(reduced_motion="reduce")
                metrics["reducedMotion"] = page.evaluate(REDUCED_MOTION_SCRIPT)
                page.emulate_media(reduced_motion="no-preference")
                if args.full_page:
                    captures.extend(full_page_captures(cdp, output, width))
                if contains_secret(json.dumps(metrics, ensure_ascii=False)):
                    raise RuntimeError("Inspection arrêtée : secret possible dans les métriques DOM.")
                manifest["captures"].extend(captures)
                manifest["results"].append({"width": width, "height": height, "captures": captures, "metrics": metrics})
                context.close()
        finally:
            browser.close()
    manifest_path = output / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "status": "completed",
        "manifest": str(manifest_path),
        "captureCount": len(manifest["captures"]),
        "testsNotExecuted": manifest["tests_not_executed"],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--full-page", action="store_true")
    args = parser.parse_args()
    try:
        from playwright import sync_api
    except ImportError:
        print(json.dumps({"status": "not_executed", "reason": "Playwright Python n’est pas installé ; aucune installation automatique n’a été tentée."}, ensure_ascii=False))
        return 78
    try:
        class PlaywrightNamespace:
            sync_api = sync_api

        summary = run(args, PlaywrightNamespace)
        print(json.dumps(summary, ensure_ascii=False))
        return 0
    except Exception as error:
        message = safe_error(error)
        browser_missing = "executable" in message.casefold() or "browser" in message.casefold() and "not installed" in message.casefold()
        print(json.dumps({"status": "not_executed" if browser_missing else "error", "reason": message}, ensure_ascii=False))
        return 78 if browser_missing else 1


if __name__ == "__main__":
    sys.exit(main())
