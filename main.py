#!/usr/bin/env python3
"""
Micro Center Stock Alert
Monitors RTX 5090 inventory across selected stores and notifies via
Discord webhook when an item comes in stock.
"""

import logging
import random
import time
import yaml
from datetime import datetime
from checker import check_store, close_driver, init_chrome_version
from notifier import send_alerts, send_heartbeat

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

HEARTBEAT_INTERVAL = 1800  # 30 minutes


def load_config(path: str = "config.yaml") -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def run_cycle(config: dict, notified: set, last_results: dict) -> None:
    """Check all products × stores. Updates last_results in place."""
    products = config["products"]
    stores = config["stores"]
    webhook = config["notifications"]["discord_webhook_url"]

    shuffled_stores = stores[:]
    random.shuffle(shuffled_stores)

    for product in products:
        logger.info(f"-- {product['name']} --")
        for store in shuffled_stores:
            result = check_store(product["url"], store["id"], store["name"])
            icon = "✅" if result["in_stock"] else "❌"
            price_str = f"  {result['price']}" if result.get("price") else ""
            logger.info(f"  {icon} {result['store_name']:<25} {result['status_text']}{price_str}")

            # Track latest result for heartbeat
            key = (product["url"], store["id"])
            last_results[key] = {**result, "product_name": product["name"]}

            if result["in_stock"] and key not in notified:
                logger.info(f"  *** IN STOCK — sending alert ***")
                send_alerts(result, product["name"], webhook)
                notified.add(key)
            elif not result["in_stock"] and key in notified:
                notified.discard(key)

            time.sleep(random.uniform(3, 7))


def main():
    config = load_config()
    interval_min = config["scheduler"]["interval_min"]
    interval_max = config["scheduler"]["interval_max"]
    webhook = config["notifications"]["discord_webhook_url"]

    chrome_version = config.get("browser", {}).get("chrome_version") or None
    init_chrome_version(chrome_version)

    logger.info(f"Starting Micro Center Stock Alert")
    logger.info(f"Monitoring {len(config['products'])} products × {len(config['stores'])} stores | Interval: {interval_min}-{interval_max}s")
    logger.info("-" * 60)

    notified: set = set()
    last_results: dict = {}
    last_heartbeat = time.time()

    while True:
        logger.info(f"=== Check cycle @ {datetime.now().strftime('%H:%M:%S')} ===")
        try:
            run_cycle(config, notified, last_results)
        except Exception as e:
            logger.error(f"Cycle failed: {e}")

        if time.time() - last_heartbeat >= HEARTBEAT_INTERVAL:
            send_heartbeat(webhook, list(last_results.values()))
            last_heartbeat = time.time()

        wait = random.uniform(interval_min, interval_max)
        logger.info(f"Next check in {wait:.0f}s\n")
        time.sleep(wait)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Stopped by user.")
    finally:
        close_driver()
