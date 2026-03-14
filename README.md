# Micro Center Stock Alert

Get notified on Discord the moment any Micro Center product comes back in stock — across multiple stores simultaneously.

## Features

- Track any number of products and stores
- Randomizes store check order each cycle to avoid detection
- Auto-restarts Chrome on session failure
- 30-minute heartbeat to Discord so you know the script is still alive
- Runs with lid closed on macOS (when plugged in)

## Requirements

- macOS (uses `caffeinate` to prevent sleep)
- Python 3.8+
- Google Chrome installed

## Setup

**1. Clone and create virtual environment**
```bash
git clone <repo-url>
cd micro_center_proj
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**2. Configure `config.yaml`**

```yaml
products:
  - url: "https://www.microcenter.com/product/..."
    name: "Product Name"

stores:
  - id: "105"
    name: "NY - Yonkers"

scheduler:
  interval_min: 180   # seconds between cycles
  interval_max: 300

browser:
  chrome_version: 145  # Your Chrome major version: Help > About Google Chrome

notifications:
  discord_webhook_url: "https://discord.com/api/webhooks/..."
```

To get a webhook URL: Discord → channel settings → Integrations → Webhooks → New Webhook → Copy URL

> ⚠️ Never commit your webhook URL. Keep it in `config.yaml` only.

## Store IDs

| Store | ID |
|-------|----|
| NY - Yonkers | 105 |
| NY - Brooklyn | 115 |
| NY - Flushing | 145 |
| NY - Westbury | 171 |
| NJ - North Jersey | 075 |
| MA - Cambridge (Boston) | 121 |
| IL - Chicago | 151 |
| VA - Fairfax | 081 |
| MD - Rockville | 085 |
| TX - Houston | 155 |
| TX - Dallas | 131 |
| CA - Santa Clara | 195 |

Full store list available at [microcenter.com](https://www.microcenter.com).

## Running

```bash
source venv/bin/activate
caffeinate -s python main.py
```

`caffeinate -s` prevents macOS from sleeping — the script keeps running with the lid closed as long as the machine is plugged in.

## Stopping

`Ctrl+C`, then:
```bash
deactivate
```

## Disclaimer

This tool is intended for personal use only. Use responsibly and keep check intervals reasonable to avoid putting unnecessary load on Micro Center's servers. The authors are not responsible for any misuse or violations of Micro Center's Terms of Service.

## Project Structure

```
├── config.yaml      # Products, stores, notifications, and intervals
├── checker.py       # Page scraping and stock parsing
├── notifier.py      # Discord alerts and heartbeat
├── main.py          # Main loop
└── requirements.txt
```
