# UniNest MVP

Mobile-friendly student-housing service for the first pilot around SDU. Python FastAPI serves the app and JSON API; SQLite stores accounts, listings and messages. The browser UI is split across home, catalogue, listing detail, roommate search, messages, account, listing submission, viewing guide and moderation pages. RU, KZ and EN switch immediately and persist in the browser.

## Start on Windows

1. Install Python 3.10 or newer and confirm `py -3 --version` works.
2. Double-click `run.bat`. It creates an isolated environment in `%LOCALAPPDATA%\UniNest\venv`, installs the requirements, starts the server and prints your laptop's local and Wi-Fi addresses.
3. On the laptop, open `http://127.0.0.1:8000`.
4. For another device on the same private Wi-Fi, open the printed LAN address, for example `http://192.168.0.37:8000`. If Windows Firewall asks, allow Python on **Private networks only**. Keep the server window running; press Ctrl+C to stop it.

This exposes the app only on your local network. It is not a public internet deployment. School Wi-Fi may isolate devices; if a teammate cannot connect, try a trusted private hotspot or move the app to a hosted service with HTTPS. Do not set up public router port forwarding for this prototype.

Tailwind's CDN, Lucide icons, Inter font and demo photos are external, so an internet connection is needed for the complete visual design. The server and database run locally on your laptop.

## Main flows

- Anyone can create a seeker, housing-provider or combined account with an email and a password of at least 10 characters.
- Search by university/campus, maximum full monthly cost, housing type, travel minutes, move-in date, Wi-Fi, recent renovation and permission to share.
- Listing cards show rent, utilities, fees, deposit, campus commute, move-in date, self-reported availability and the scope/date of any manual check. Unknown utilities are not treated as an affordable match.
- Signed-in users can publish a room, apartment or dorm listing, optionally add a public HTTPS photo URL, save real listings, share a shortlist link, and message the owner inside UniNest.
- Roommate profiles can show budget, move-in date, stay length, payment routine, cleanliness, sleep schedule, privacy and guest expectations. A profile is hidden until the user chooses to publish it.
- Users can send private feedback, report a listing/person and block a user. The pilot dashboard tracks registrations, listings, initiated contacts, repeat visits, messages, satisfaction and reports. Feedback also asks which payment model students would consider; their housing budgets are not treated as a willingness-to-pay result.
- The anonymous student survey has its own responsive UniNest page. Once configured, answers are forwarded by the Python server to a Google Apps Script endpoint and stored in Google Sheets; no account email or chat data is included.
- Nine clearly labelled fictional sample listings cover SDU, KBTU and KazNU. Each has a distinct description, indicative price and approximate commute; they are not real rental offers and messaging is disabled for them. The catalog and detail pages share one schematic map that is explicitly marked as not to scale.

## Research boundaries reflected in the app

The supplied research prioritises affordability and commute: 16/19 recent housing seekers reported rent above budget and 13/19 reported suitable housing too far away. The UI therefore leads with full recurring cost and travel, separates deposit and one-time fees, and leaves detailed roommate preferences secondary. The underlying sample is small and self-selected; it is not presented as a market estimate.

Owner availability confirmation is labelled as an owner statement. Independent listing review is a separate moderation action with a written scope. Student status is self-reported by default; a moderator can record a narrowly described manual review. Neither label guarantees safety, enrollment, rental rights or truthful information.

The account email is not verified by email in this MVP (there is no email delivery provider). Users can message each other in the app, but there are no push/email notifications. User-written listing/profile text stays in the language submitted; the navigation, controls, help text, demo data and status labels switch between RU/KZ/EN.

Before a real public launch, add HTTPS hosting, email confirmation and notifications, a published privacy/retention process, backup/restore, abuse handling ownership, exact route/map data and user testing. The app supports the Project 2 pilot, but it does not replace the assignment's required sessions with at least five potential customers.

## Optional moderator account

To enable `/admin.html`, start `run.bat` from a PowerShell window after setting a moderator email and a unique password with at least 12 characters:

```powershell
$env:UNINEST_ADMIN_EMAIL = 'moderator@example.com'
$env:UNINEST_ADMIN_PASSWORD = 'use-a-unique-long-password'
.\run.bat
```

The app creates or promotes that account on startup. Use a real moderator address and replace the example password; do not share the moderator login with the test group. The moderator can see user email addresses for manual review, record what was checked, and view reports/feedback. The form's scope note is retained in the local database.

## Project files and data

- `app.py` — FastAPI API, session auth, password hashing, database setup and moderation routes.
- `static/app.js` — three-language UI, page rendering, filtering, messaging and forms.
- `static/app.css` — responsive styling.
- `*.html` — entry points for each section.
- `data/uninest.sqlite3` — local database; back up this file before moving the app. It includes nine fictional sample listings across SDU, KBTU and KazNU. Users create their own accounts through the app; no demo accounts are seeded.
- `archive-v1/` — the earlier static mockup sources, kept for reference.
- `requirements.txt`, `run.bat` — Python dependencies and Windows launcher.
- `survey.html`, `static/survey.js`, `static/survey.css` — localized student survey interface.
- `google-sheets/Code.gs`, `google-sheets/README.md` — Apps Script receiver and setup instructions for sending survey answers to Google Sheets.
- `.env.example` — template for local Google Sheets settings. Copy it to `.env`; `.env` is ignored by Git.



## Share UniNest over the internet

For a class demo outside your Wi-Fi, double-click `share.bat`. It starts the local FastAPI app if port 8000 is free, downloads the official Cloudflare Tunnel client to `%LOCALAPPDATA%\UniNest` when needed, verifies its SHA-256, and opens a temporary public URL. Copy the `https://…trycloudflare.com` address printed in the window and send it to classmates.

Keep the laptop online and leave the `share.bat` window open while people use the site. Press Ctrl+C to stop the tunnel. The SQLite database remains on this laptop in `data/uninest.sqlite3`; the URL changes when a new temporary tunnel starts. This is for demos and customer testing, not a permanent public launch.
