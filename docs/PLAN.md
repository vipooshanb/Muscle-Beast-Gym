# Muscle Beast Gym: how it is built

## Decisions

| Topic | Decision |
|---|---|
| Scope | One gym, Muscle Beast in Matale, with two branches. (The version for many gyms is kept in `.local/backups/before-one-gym`) |
| Portals | Three: admin for the owner, reception, members. One login page opens the right one |
| Who sees what | The owner can do everything. Switches in Settings decide what reception and members can use |
| Look | Black and gold. Light opens first; each person can choose dark |
| Address on the website | 129/1/1 Main Street, Matale |
| Prices | The gym's new monthly prices: Silver 3,000, Gold 4,500, Platinum 6,000, Family 12,000 |

## The portals

| Page | Owner | Reception | Switch |
|---|---|---|---|
| Overview | Yes | Yes, money only with Payments or Reports | |
| Members | Yes | On at first | Members |
| Membership Plans | Yes | Off at first | Change membership plans |
| Payments: invoices, receipts | Yes | On at first | Payments |
| Payments: renewals, bank slips | Yes | On at first | Renewals and slips |
| Cancel payments, change invoices | Yes | Off at first | Correct payments |
| Attendance, QR Access | Yes | On at first | Attendance, QR access |
| Workout Plans, Meal Plans, Tickets | Yes | On at first | One switch each |
| Reports, Expenses | Yes | Off at first | One switch each |
| Staff, Settings | Yes | Never | |

Members see: QR pass, payments, renew online, visits, workout plan, meal plan, help. Each has a switch.

## The money and door rules

- Registering makes an invoice. The door opens after it is paid in full. Parts are allowed.
- **The QR code changes at every payment.** Old codes stop working.
- A new invoice comes 7 days before a plan ends. Nobody gets two at once.
- One pass opens the door once in 5 minutes, so a code cannot be passed back.
- Payments are never deleted. A wrong one is cancelled, with a reason, and everything goes back to how it was.

## Security

- **Access token (JWT):** 15 minutes, in the browser's memory only. It names the login session, so logging out, a new password
  or removing a login stops it at once.
- **Refresh token:** 14 days, in a cookie that scripts cannot read, sent only to `/api/v1/auth`. It changes at every use.
  Using an old one again ends the login, because then somebody has a copy. The database keeps only its hash.
- **CORS:** only websites named in `CORS_ORIGINS` may call the API from a browser. `*` is refused. Our own website is on the same
  address, so it needs no entry.
- Passwords are stored with scrypt. Too many wrong passwords or registrations have to wait.
- The server checks every switch and role on every request.

## Tables

`gym` (one row), `branches`, `feature_switches`, `users`, `login_sessions`, `attempts`, `employees`, `members`, `plans`, `invoices`,
`payments`, `payment_covers`, `renewal_requests`, `payment_slips`, `access_events`, `programs`, `assignments`, `ticks`, `tickets`,
`ticket_messages`, `expenses`, `audit_log`.
