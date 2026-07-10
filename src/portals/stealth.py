"""Browser stealth patches to improve reCAPTCHA v3 scores in headless mode.

Applied via add_init_script() so every frame (including reCAPTCHA iframes)
receives the patches before any page JS runs.
"""

from __future__ import annotations

from playwright.sync_api import Page

# Chrome launch args that remove Playwright's automation fingerprints
STEALTH_ARGS: list[str] = [
    "--disable-blink-features=AutomationControlled",
    "--no-first-run",
    "--no-service-autorun",
    "--password-store=basic",
    "--use-mock-keychain",
]

# Playwright injects --enable-automation by default — reCAPTCHA detects it
IGNORE_DEFAULT_ARGS: list[str] = ["--enable-automation"]

_STEALTH_SCRIPT = """
(function () {
    // 1. Remove the primary bot-detection flag
    Object.defineProperty(navigator, 'webdriver', {
        get: () => undefined,
        configurable: true,
    });

    // 2. Inject minimal chrome runtime — reCAPTCHA checks window.chrome exists
    if (!window.chrome) {
        window.chrome = { runtime: {} };
    }

    // 3. Realistic language list (headless defaults to single entry)
    Object.defineProperty(navigator, 'languages', {
        get: () => ['en-US', 'en'],
        configurable: true,
    });

    // 4. Non-empty plugins list (headless Chrome has 0 by default)
    if (!navigator.plugins || navigator.plugins.length === 0) {
        Object.defineProperty(navigator, 'plugins', {
            get: () => {
                const arr = [];
                arr.push({ name: 'PDF Viewer',        filename: 'internal-pdf-viewer'  });
                arr.push({ name: 'Chrome PDF Viewer', filename: 'internal-pdf-viewer'  });
                arr.push({ name: 'Native Client',     filename: 'internal-nacl-plugin' });
                Object.setPrototypeOf(arr, PluginArray.prototype);
                return arr;
            },
            configurable: true,
        });
    }

    // 5. Fix Notification permissions — headless returns 'denied', real Chrome 'prompt'
    if (navigator.permissions && navigator.permissions.query) {
        const _orig = navigator.permissions.query.bind(navigator.permissions);
        navigator.permissions.query = (params) =>
            params.name === 'notifications'
                ? Promise.resolve({ state: 'prompt', onchange: null })
                : _orig(params);
    }
})();
"""


def apply_stealth(page: Page) -> None:
    """Inject stealth patches into every frame before any script executes."""
    page.add_init_script(_STEALTH_SCRIPT)
