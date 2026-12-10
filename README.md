# Villappally Gaming Lounge — Booking MVP

## Included features
- Customer booking page with availability for Pool, PS4 and PS5.
- Business hours 2 PM–12 AM; one-hour slots.
- Multiple games and hours in one booking reference.
- Rates: Pool ₹160/hr, PS4 ₹140/hr, PS5 ₹160/hr.
- 25% advance and 75% remaining balance calculation.
- Owner login/dashboard, daily booking view, cancellation, slot block/reopen.
- CSRF protection, password-hash support, login/booking rate limits, secure cookie settings, security headers, server-side price calculation and database unique constraint to prevent double booking.

## Payment warning
**Demo checkout only. No money is collected and no UPI/payment gateway is connected.** Before public launch, integrate a provider such as Razorpay or Cashfree, verify signed server-side webhooks, and only confirm reservations after successful verification.

## Run in VS Code (Windows)
1. Install Python 3.12+ and VS Code. In VS Code choose File → Open Folder and select this project.
2. Open Terminal → New Terminal (PowerShell), then run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If activation is blocked for this terminal only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

3. Install packages and create local settings:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

4. Edit `.env`. Change `SECRET_KEY` and `OWNER_PASSWORD`. Do not share or commit `.env`.
5. Start the site:

```powershell
python app.py
```

6. Visit http://127.0.0.1:5000. Owner login: http://127.0.0.1:5000/admin/login. Use the credentials from `.env`.
7. Stop the server with Ctrl+C. For later runs, reopen the folder, activate `.venv`, and run `python app.py`.

Recommended VS Code extensions: Python (Microsoft) and Pylance (Microsoft).

## Production configuration
Use PostgreSQL with persistent storage, a long random `SECRET_KEY`, `OWNER_USERNAME`, and preferably `OWNER_PASSWORD_HASH` as environment secrets. Generate a hash:

```powershell
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('YOUR_LONG_PASSWORD'))"
```

Set `COOKIE_SECURE=1` behind HTTPS. Use Redis-backed rate limiting, database backups, monitoring and a documented privacy/retention policy before public launch. OpenShift steps are in `openshift/README.md`.

## Limitations / security
This is a functional starter MVP, not a certified or independently penetration-tested production system. Cancellation releases the slots; refunds are manual. Add verified payment webhooks, persistent storage, logging/monitoring and a qualified security review before accepting real customers. No app can be guaranteed unhackable. Test only systems you own or are authorized to assess.
