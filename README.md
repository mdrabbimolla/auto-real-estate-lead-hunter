# Auto Real Estate Lead Hunter

Android-first lead intake and buyer-intent monitoring for Dhaka real estate.

## Current status
Initial project scaffold. This repository does not yet contain live source integrations or a production APK.

## Planned capabilities
- Multi-project catalog and project-to-lead matching
- Lead intake from owner-controlled forms and authorized provider webhooks
- Public-web monitoring only for sources whose terms and robots policies permit it
- Lead deduplication, source attribution, buyer category and transparent 0-100 rules-based scoring
- Hot-lead notifications and daily summaries
- Android-friendly interface and APK build workflow

## Privacy and compliance
The system must not scrape private profiles/groups, bypass logins or CAPTCHAs, harvest personal phone numbers from unrelated public pages, or send unsolicited messages. Contact details are stored only when supplied directly by the person or through a provider flow with the required consent and permissions. Source adapters remain disabled until credentials and permissions are configured.

## Development
See `docs/architecture.md` and `.env.example`. Never commit API keys, access tokens, passwords, or real customer data.
