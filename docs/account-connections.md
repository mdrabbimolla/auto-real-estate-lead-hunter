# Account connections and permission flow

The authenticated `/connections` page is the owner-facing connection centre. It shows callback URLs and readiness flags without displaying secrets.

## Meta
- Create/configure the Meta developer app and Page-side Lead Ads permissions.
- Configure the HTTPS callback `/api/webhooks/meta` and verification token.
- Subscribe the Page to leadgen webhook events.
- Store `META_VERIFY_TOKEN`, `META_APP_SECRET`, and `META_PAGE_ACCESS_TOKEN` only in private deployment environment variables.
- Optional `META_APP_ID` is for app identity/documentation and is not a substitute for provider approval.

## Google Ads
- Configure the Lead Form asset webhook URL `/api/webhooks/google` and its account-specific key.
- Store that key as `GOOGLE_LEAD_WEBHOOK_SECRET` in private deployment environment variables.
- The app acknowledges provider test events and deduplicates real leads by provider lead ID.

## Important
The page is a setup guide and status view, not a way to grant provider permissions from inside this app. Provider authorization and review must happen in the provider's own account. HTTPS hosting and stable persistent storage are prerequisites for live use.