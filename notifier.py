import requests
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def notify_discord(webhook_url: str, store_name: str, product_name: str, price: str, url: str):
    if not webhook_url:
        return

    price_str = f" — **{price}**" if price else ""
    content = (
        f"🚨 **IN STOCK!** 🚨\n"
        f"**{product_name}**{price_str}\n"
        f"📍 Store: **{store_name}**\n"
        f"🔗 {url}"
    )

    try:
        resp = requests.post(webhook_url, json={"content": content}, timeout=10)
        resp.raise_for_status()
        logger.info(f"Discord notification sent for {store_name}")
    except requests.RequestException as e:
        logger.warning(f"Discord notification failed: {e}")


def send_alerts(result: dict, product_name: str, webhook_url: str):
    notify_discord(webhook_url, result["store_name"], product_name, result.get("price", ""), result["url"])


def send_heartbeat(webhook_url: str, last_results: list):
    """Send a 30-minute heartbeat summary to Discord."""
    if not webhook_url:
        return

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    in_stock = [r for r in last_results if r["in_stock"]]
    sold_out = [r for r in last_results if not r["in_stock"]]

    lines = [f"🤖 **Heartbeat** — {now}"]

    if in_stock:
        lines.append("\n**In Stock:**")
        for r in in_stock:
            price = f" {r['price']}" if r.get("price") else ""
            lines.append(f"✅ {r['product_name']} @ {r['store_name']}{price}\n🔗 {r['url']}")
    else:
        lines.append("\nAll items sold out — still watching...")

    try:
        resp = requests.post(webhook_url, json={"content": "\n".join(lines)}, timeout=10)
        resp.raise_for_status()
        logger.info("Heartbeat sent.")
    except requests.RequestException as e:
        logger.warning(f"Heartbeat failed: {e}")
