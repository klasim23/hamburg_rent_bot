
# Hamburg Rent Bot (ready-to-deploy)

This Telegram bot checks Immowelt, WG-Gesucht and eBay Kleinanzeigen for new listings in Hamburg with price <= 600€ and sends them to your Telegram chat.

## Setup (quick)
1. Create a Telegram bot via @BotFather and copy the bot token.
2. Get your chat id (you can use https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates after messaging the bot, or use @userinfobot).
3. Prepare a project repo with these files and set environment variables in your hosting service:
   - TELEGRAM_TOKEN = your bot token
   - CHAT_ID = your chat id (numeric)
   - CHECK_INTERVAL = optional, seconds between checks (default 60)

## Deploy on Railway / Render (free plan)
- Railway: create a new project -> deploy from GitHub -> add repo -> set env vars -> deploy (Railway will build Dockerfile)
- Render: create a Web Service -> connect repo -> set Docker build -> set env vars -> deploy

## Files included
- main.py : main bot & parsers
- Dockerfile : docker image
- requirements.txt : python dependencies
- README.md : this file
- .gitignore : common ignores
- seen.json : file to store already-seen URLs (initially empty)

## Notes & tips
- This bot uses simple HTML scraping. Websites may change structure; if listings are missed, parsers need adjustment.
- Respect website terms of service. The bot uses gentle rate-limiting by default (CHECK_INTERVAL).
- If you need, I can deploy it for you to Railway and set env vars (you must provide TELEGRAM_TOKEN and CHAT_ID in Railway).
