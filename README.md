# Auto Real Estate Lead Hunter

Android-first lead intake and buyer-intent management for Dhaka real estate.

## Implemented in the current foundation
- Owner login using environment-configured credentials and secure session-cookie settings.
- Mobile-first dashboard, lead list, project manager, authenticated provider connection centre (`/connections`) and public consent-based lead form.
- SQLite storage for projects, leads, project matches and notifications.
- Transparent 0-100 buyer-intent scoring with hot, warm and cold priorities.
- Automatic project matching using area, property type and budget overlap.
- Protected JSON API using a bearer token.
- Google Ads Lead Form webhook with Google key validation, payload mapping, test-event acknowledgement and lead-ID deduplication.
- Meta Page webhook verification challenge, SHA-256 App Secret signature validation, and Lead Ads Graph API retrieval using a Page access token.
- Duplicate protection for provider event IDs while allowing multiple manual leads without an external ID.
- GitHub Actions test workflow.

## Not yet live
This repository is not yet a production deployment or an APK. Meta and Google webhook handlers are implemented, but neither provider is connected until you configure the official app/page permissions, HTTPS callback URL, provider-side webhook and private credentials. Meta lead retrieval requires a valid Page access token and App Secret. Google requires a Lead Form webhook URL and matching key. No public website crawler, background scheduler, Android push notification service or 24/7 collector is enabled yet.

The authenticated `/connections` page displays provider callback URLs, readiness indicators and setup links without exposing secrets. Provider connections still require the owner's official app/page permissions, provider-side configuration and secrets stored in deployment environment variables. Never paste secrets into chat or commit them to GitHub.

## Local setup
1. Install Python 3.11 or newer.
2. Install dependencies: `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and replace every example secret with unique random values.
4. Set `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `APP_SECRET_KEY`, `ADMIN_API_TOKEN`, and `WEBHOOK_SECRET`.
5. Run: `python -m src.app`.
6. Open `http://127.0.0.1:5000` and sign in.
7. Share `/lead-form` only from a deployed HTTPS address.

## Security and privacy
The system must not scrape private profiles/groups, bypass logins or CAPTCHAs, harvest personal phone numbers from unrelated public pages, or send unsolicited messages. Contact details are collected through the owner's own form only when the person actively submits the form and agrees to contact. Provider data may be accepted only after the appropriate provider permissions and consent requirements are satisfied. Public-site monitoring must be limited to explicitly approved sources whose terms and robots policies permit it.

## Android direction
The current interface is responsive and installable as a web app when hosted on HTTPS. An Android WebView shell and a GitHub Actions debug-APK build workflow are now included. The APK requires the owner to enter a deployed HTTPS backend URL on first launch. It is not a self-contained offline app, and the debug APK is not a signed production release. Real-device testing and a stable backend are still required. A free hosting tier may sleep and cannot guarantee continuous 24/7 collection.

## Tests
Run `pytest -q`. The GitHub Actions workflow runs tests on pushes and pull requests to `main`.
