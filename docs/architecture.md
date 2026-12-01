# Technical Architecture

## Product scope
Android-first personal lead intelligence app for Dhaka, Bangladesh. It stores buyer enquiries, ranks buyer intent, matches enquiries to multiple projects, and notifies the owner. It is not an indiscriminate people-search or contact-harvesting tool.

## Data flow
1. Owner-managed project catalogue is stored in SQLite.
2. Leads arrive from the owner's own form or authenticated provider webhooks (Meta Lead Ads / Google lead forms, after required account permissions and consent configuration).
3. Public web monitors may read only explicitly configured pages that permit automated access under their terms and robots policy. They extract page-level buyer-intent signals and source URLs, not hidden/private contact details.
4. Normalization and duplicate checks run before persistence.
5. A transparent rule-based score is calculated from expressed purchase intent, budget, area, timeline, consent, and property type.
6. Leads are matched to active projects and surfaced in the Android-friendly dashboard.
7. Notifications are generated for newly qualified hot leads.

## Security
- All management API routes require a bearer token.
- Provider webhook routes require a separate shared secret until a provider-specific signature verifier is implemented.
- Secrets are read from environment variables and must never be committed.
- Do not store payment credentials or unnecessary sensitive personal data.
- Store consent status and source provenance with each lead.
- No automated unsolicited calls, SMS, WhatsApp, or social messages.

## Initial implementation
The first milestone is a tested local API and data model. Provider adapters are deliberately disabled until real credentials, app review, and permissions are available. Production deployment requires HTTPS, persistent storage, backups, rate limits, monitoring, and proper provider signature verification.
