# Production and provider setup

## What is ready in this repository
The owner-facing web app, login, owner-only manual lead entry, public consent-based lead intake form, project records, buyer scoring, project matching, in-app hot-lead notifications, API authentication, CSRF checks, SQLite persistence for a single running instance, and provider webhook handlers are implemented.

The automated suite covers the current owner app, lead scoring, project matching, form consent, Google webhook validation and deduplication, Meta webhook challenge handling, and manual lead entry. The current commit is being re-tested by GitHub Actions.

## Facebook Lead Ads
The Meta webhook handler now supports the official verification challenge, validates X-Hub-Signature-256 with the Meta App Secret, and retrieves each leadgen event through the Graph API. It is not connected until the owner has:
- A Meta developer app and a Facebook Page that owns the Lead Ads forms.
- The necessary Page and Lead Ads permissions approved for the app.
- A publicly reachable HTTPS webhook and Meta webhook verification/subscription configured.
- The Page access token and app secret stored in the server's secret environment.
- A tested official Graph API lead retrieval and Meta signature verification adapter using X-Hub-Signature-256.

Do not paste Meta secrets into chat or commit them to GitHub. Store them only as private deployment environment variables.

## Google Lead Forms
The Google Ads Lead Form handler now validates google_key, maps the documented user_column_data fields, acknowledges test events, and deduplicates using lead_id. It is not connected until the owner has:
- Access to the Google Ads account containing the lead form assets.
- Required Google Ads API access and authorization.
- A publicly reachable HTTPS webhook configured in the lead form asset.
- The account-specific webhook key and a tested payload validation adapter stored as server secrets.

## Public website sources
No crawler is enabled. Each website/feed must be individually approved and checked against its terms, robots policy, and applicable privacy rules. Do not scrape private profiles/groups, bypass authentication or CAPTCHA, or harvest unrelated people's personal contact details. A safe monitor can collect public listing metadata and source links, but should not infer consent to contact.

## Notifications
Hot leads create in-app notifications in the database. Browser push / Android push delivery is not yet configured. It requires a deployed HTTPS origin and a push provider or VAPID/Firebase credentials.

## Android installation and APK
The current front end is a responsive installable web app (PWA). It is not a signed Android APK. PWA installation requires a deployed HTTPS address. A standalone APK also needs a tested Android wrapper and a stable backend URL. Do not install an APK from an unverified build artifact.

## Hosting and data durability
The local SQLite database is persistent only on a durable filesystem. Many free hosting instances use ephemeral storage or sleep, so they are not suitable for dependable continuous collection or durable production lead storage without an appropriate persistent database/volume. Do not deploy real customer leads to an ephemeral filesystem.

## Secrets
Set unique values for APP_SECRET_KEY, ADMIN_USERNAME, ADMIN_PASSWORD, ADMIN_API_TOKEN, and WEBHOOK_SECRET in the deployment environment. Never commit .env or send credentials in chat.
