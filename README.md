<p align="center"><img src="assets/banner.svg" alt="Bama — webinar marketplace" width="100%"></p>

# במה (Bama) — Hebrew Webinar Marketplace

**Live:** [webinars.navonsimon.com](https://webinars.navonsimon.com) · Hebrew-first RTL · demo with fictional seed data

**Project story:** [How I built BAMA](https://simonhost.navonsimon.com/blog/building-bama-webinar-marketplace) · **More work:** [16 production projects](https://simonhost.navonsimon.com/work)

One place to discover, register for, and review webinars from multiple organizers — a real multi-sided marketplace with three roles (participant, approval-gated organizer, administrator), moderated content lifecycles, and an auditable admin workflow.

## Highlights

- **Non-trivial domain modeling** — webinar lifecycle state machine (draft → pending_approval → approved → published, plus rejected/cancelled/completed), where editing approved content automatically re-queues moderation but a meeting-URL fix does not.
- **Security-conscious API design** — `meeting_url` never appears in public responses; it's served only to confirmed registrants, the owning organizer, or admins via a dedicated endpoint. Session auth + CSRF, scoped DRF throttles on auth/form endpoints.
- **Pluggable integrations** — notifications are recorded through a swappable backend (`core/notifications.py`), so adding SMTP later touches zero call sites; payments are stubbed behind the registration flow the same way.
- **Admin as product** — Hebrew RTL Django admin doubles as the moderator dashboard: webinar/organizer approval, review moderation, notifications log, audit log.
- **Tested & seeded** — `manage.py test core` suite and an idempotent `seed` command for instant demo data.

## Architecture

```mermaid
flowchart LR
    U[User] -->|HTTPS| CF[Cloudflare Tunnel] --> N[Host nginx]
    N -->|/| F[frontend · React + Vite :8017]
    N -->|/api /admin /media| B[backend · Django + DRF :8018]
    B --> P[(Postgres 16)]
```

## Run it

```bash
cp .env.example .env             # secrets, admin credentials
docker compose up -d --build
docker compose exec backend python manage.py test core   # test suite
docker compose exec backend python manage.py seed        # idempotent demo data
```

## Business rules worth knowing

- Organizer accounts start `pending`; an admin approves them before the organizer dashboard unlocks.
- Paid webinars register as `pending_payment` — connect a provider behind the registration flow and flip `payment_status`.
- Notifications (confirmations, meeting links, cancellations, approvals, password resets) are persisted in the DB and visible in admin; `NOTIFICATION_BACKEND` in `.env` selects the delivery backend.

## Backup / restore

```bash
docker exec webinars-db-1 pg_dump -U webinars webinars > backup.sql
cat backup.sql | docker exec -i webinars-db-1 psql -U webinars webinars
```

---

Built by **Simon Navon** — [consulting.navonsimon.com](https://consulting.navonsimon.com)
