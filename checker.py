import re
import time
import logging
import undetected_chromedriver as uc
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

CHROME_VERSION = None  # Overridden by init_chrome_version() at startup

_driver = None


def init_chrome_version(version):
    global CHROME_VERSION
    CHROME_VERSION = version


def get_driver():
    """Lazily create and reuse a single Chrome instance."""
    global _driver
    if _driver is None:
        options = uc.ChromeOptions()
        options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1280,800")
        kwargs = {"options": options, "use_subprocess": True}
        if CHROME_VERSION:
            kwargs["version_main"] = CHROME_VERSION
        _driver = uc.Chrome(**kwargs)
        _driver.set_page_load_timeout(25)
        logger.info("Chrome started.")
    return _driver


def close_driver():
    global _driver
    if _driver:
        _driver.quit()
        _driver = None


def restart_driver():
    global _driver
    logger.warning("Restarting Chrome...")
    try:
        if _driver:
            _driver.quit()
    except Exception:
        pass
    _driver = None
    return get_driver()


def _parse_datalayer(html: str) -> dict:
    """Extract inStock and productPrice from the dataLayer JS object."""
    data = {}
    in_stock = re.search(r"'inStock'\s*:\s*'(\w+)'", html)
    price = re.search(r"'productPrice'\s*:\s*'([\d.]+)'", html)
    if in_stock:
        data["in_stock"] = in_stock.group(1).lower() == "true"
    if price:
        data["price"] = f"${price.group(1)}"
    return data


def check_store(product_url: str, store_id: str, store_name: str) -> dict:
    """
    Check stock for a single store.
    Returns a dict with keys: store_id, store_name, in_stock, status_text, price, url
    """
    url = f"{product_url}?storeid={store_id}"
    result = {
        "store_id": store_id,
        "store_name": store_name,
        "in_stock": False,
        "status_text": "Unknown",
        "price": None,
        "url": url,
    }

    for attempt in range(2):
        try:
            driver = get_driver()
            driver.get(url)
            time.sleep(4)
            html = driver.page_source
            break
        except Exception as e:
            if attempt == 0 and ("invalid session" in str(e).lower() or "disconnected" in str(e).lower()):
                restart_driver()
                continue
            logger.warning(f"Browser error for {store_name}: {e}")
            result["status_text"] = "Browser error"
            return result

    soup = BeautifulSoup(html, "html.parser")

    title = soup.title.string if soup.title else ""
    if "just a moment" in title.lower():
        logger.warning(f"Still blocked for {store_name} (Cloudflare challenge not solved)")
        result["status_text"] = "Blocked / Challenge"
        return result

    # --- Primary: parse dataLayer JS (most reliable) ---
    dl = _parse_datalayer(html)
    if "in_stock" in dl:
        result["in_stock"] = dl["in_stock"]
        result["price"] = dl.get("price")
        result["status_text"] = "In Stock" if dl["in_stock"] else "Sold Out"
        logger.debug(f"{store_name}: dataLayer inStock={dl['in_stock']}")
        return result

    # --- Fallback: check inventory div text ---
    inv_section = soup.find(id="pnlInventory")
    if inv_section:
        text = inv_section.get_text(separator=" ", strip=True).upper()
        if "SOLD OUT" in text:
            result["status_text"] = "Sold Out"
        elif "IN STOCK" in text or "ADD TO CART" in text.replace("-", " "):
            result["in_stock"] = True
            result["status_text"] = "In Stock"
        else:
            result["status_text"] = text[:80]

    return result
