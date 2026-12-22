# API list

Made by `python -m app.cli postman`. Do not edit by hand.

Every address starts with the website's address, like `https://musclebeastgym.lk`. Send the access token as
`Authorization: Bearer <token>`. “Reception: Members” means reception needs that switch in Settings.
The owner can also send `X-Branch-Id` to see one branch.

## Quick check

| What | Method | Address | Who |
|---|---|---|---|
| Is it running? | GET | `/api/health` | Everyone |
| Website: gym, branches and prices | GET | `/api/v1/site` | Everyone |
| Log in as owner | POST | `/api/v1/auth/login` | Everyone |
| Who am I? | GET | `/api/v1/auth/me` | Everyone logged in |
| Overview | GET | `/api/v1/overview` | Owner, reception |
| Waiting for you | GET | `/api/v1/todo` | Owner, reception |
| Members | GET | `/api/v1/members` | Owner, reception: Members |
| Invoices | GET | `/api/v1/invoices` | Owner, reception: Payments |
| Attendance today | GET | `/api/v1/attendance` | Owner, reception: Attendance |
| Reports | GET | `/api/v1/reports` | Owner, reception: Reports |

## Login

| What | Method | Address | Who |
|---|---|---|---|
| Register a new member | POST | `/api/v1/auth/register` | Everyone |
| Log in as member | POST | `/api/v1/auth/login` | Everyone |
| Change my password | POST | `/api/v1/auth/password` | Everyone logged in |
| Log in as reception | POST | `/api/v1/auth/login` | Everyone |
| New access token | POST | `/api/v1/auth/refresh` | The refresh cookie |

## Settings

| What | Method | Address | Who |
|---|---|---|---|
| Read settings | GET | `/api/v1/settings` | Owner |
| Save gym details | PUT | `/api/v1/settings` | Owner |
| Turn a switch on or off | PUT | `/api/v1/settings/features` | Owner |
| Save a branch | PUT | `/api/v1/settings/branches/{branch_id}` | Owner |
| New door key (the old key stops working) | POST | `/api/v1/settings/branches/{branch_id}/device-key` | Owner |

## Membership plans

| What | Method | Address | Who |
|---|---|---|---|
| Add a plan | POST | `/api/v1/plans` | Owner, reception: Change membership plans |
| List plans | GET | `/api/v1/plans` | Owner, reception |

## Members

| What | Method | Address | Who |
|---|---|---|---|
| Add a member | POST | `/api/v1/members` | Owner, reception: Members |
| Add a second member | POST | `/api/v1/members` | Owner, reception: Members |
| Find a member | GET | `/api/v1/members` | Owner, reception: Members |
| Read a member | GET | `/api/v1/members/{member_id}` | Owner, reception: Members |
| Change a member | PUT | `/api/v1/members/{member_id}` | Owner, reception: Members |
| One pays for another | POST | `/api/v1/members/{member_id}/group` | Owner, reception: Members |
| Take out of the group | DELETE | `/api/v1/members/{friend_id}/group` | Owner, reception: Members |
| Set a portal password | POST | `/api/v1/members/{member_id}/password` | Owner, reception: Members |
| Give a fingerprint number | POST | `/api/v1/members/{member_id}/finger` | Owner, reception: Members |
| Import from Excel (CSV) | POST | `/api/v1/members/import` | Owner |

## Payments

| What | Method | Address | Who |
|---|---|---|---|
| Find an invoice | GET | `/api/v1/invoices` | Owner, reception: Payments |
| Change an invoice | PUT | `/api/v1/invoices/{invoice_id}` | Owner, reception: Correct payments |
| Take a payment | POST | `/api/v1/payments` | Owner, reception: Payments |
| List payments | GET | `/api/v1/payments` | Owner, reception: Payments |
| Totals today | GET | `/api/v1/invoices/totals` | Owner, reception: Payments |
| Export invoices (CSV) | GET | `/api/v1/invoices/export` | Owner, reception: Payments |
| Find an imported member's invoice | GET | `/api/v1/invoices` | Owner, reception: Payments |
| Cancel an invoice | POST | `/api/v1/invoices/{old_invoice_id}/cancel` | Owner, reception: Correct payments |

## Door and attendance

| What | Method | Address | Who |
|---|---|---|---|
| Check in at the desk | POST | `/api/v1/door/check-in` | Owner, reception: QR access |
| Scan from the device at the door | POST | `/api/v1/door/scan` | The door device |
| Last tries at the door | GET | `/api/v1/door/events` | Owner, reception: QR access or Attendance |
| Visits of each member | GET | `/api/v1/attendance/members` | Owner, reception: Attendance |

## Block and unblock

| What | Method | Address | Who |
|---|---|---|---|
| Block a member | POST | `/api/v1/members/{member_id}/state` | Owner, reception: Members |
| Unblock a member | POST | `/api/v1/members/{member_id}/state` | Owner, reception: Members |

## Workout and meal plans

| What | Method | Address | Who |
|---|---|---|---|
| Ready-made plans | GET | `/api/v1/programs/ready` | Owner, reception: Workout or Meal plans |
| Make a plan | POST | `/api/v1/programs` | Owner, reception: Workout or Meal plans |
| List plans made here | GET | `/api/v1/programs` | Owner, reception: Workout or Meal plans |
| Change a workout plan | PUT | `/api/v1/programs/{program_id}` | Owner, reception: Workout or Meal plans |
| Give it to a member | POST | `/api/v1/programs/{program_id}/members` | Owner, reception: Workout or Meal plans |
| Read a plan | GET | `/api/v1/programs/{program_id}` | Owner, reception: Workout or Meal plans |

## Member portal

| What | Method | Address | Who |
|---|---|---|---|
| My membership and QR code | GET | `/api/v1/portal` | Member |
| My workout and meals | GET | `/api/v1/portal/programs` | Member: Workout or Meal plan |
| Tick an exercise | POST | `/api/v1/portal/ticks` | Member: Workout or Meal plan |
| Send a bank slip | POST | `/api/v1/portal/slips` | Member: Renew online |
| Ask to renew | POST | `/api/v1/portal/renewals` | Member: Renew online |
| Ask the gym a question | POST | `/api/v1/portal/tickets` | Member: Help |
| My questions | GET | `/api/v1/portal/tickets` | Member: Help |
| Read my question | GET | `/api/v1/portal/tickets/{ticket_id}` | Member: Help |
| Write more | POST | `/api/v1/portal/tickets/{ticket_id}/reply` | Member: Help |

## Renewals and slips

| What | Method | Address | Who |
|---|---|---|---|
| Slips waiting | GET | `/api/v1/slips` | Owner, reception: Renewals and slips |
| See the photo of a slip | GET | `/api/v1/slips/{slip_id}/file` | Owner, reception: Renewals and slips |
| Answer a slip | POST | `/api/v1/slips/{slip_id}/answer` | Owner, reception: Renewals and slips |
| Renewals waiting | GET | `/api/v1/renewals` | Owner, reception: Renewals and slips |
| Answer a renewal | POST | `/api/v1/renewals/{renewal_id}/answer` | Owner, reception: Renewals and slips |

## Tickets

| What | Method | Address | Who |
|---|---|---|---|
| List tickets | GET | `/api/v1/tickets` | Owner, reception: Tickets |
| Read a ticket | GET | `/api/v1/tickets/{ticket_id}` | Owner, reception: Tickets |
| Answer a ticket | POST | `/api/v1/tickets/{ticket_id}/reply` | Owner, reception: Tickets |
| Close a ticket | POST | `/api/v1/tickets/{ticket_id}/state` | Owner, reception: Tickets |
| Write a ticket for the team | POST | `/api/v1/tickets` | Owner, reception: Tickets |
| Close the team ticket | POST | `/api/v1/tickets/{note_id}/state` | Owner, reception: Tickets |

## Staff

| What | Method | Address | Who |
|---|---|---|---|
| Add staff | POST | `/api/v1/staff` | Owner |
| List staff | GET | `/api/v1/staff` | Owner |
| Read one person | GET | `/api/v1/staff/{staff_id}` | Owner |
| Change staff details | PUT | `/api/v1/staff/{staff_id}` | Owner |
| Give a login | POST | `/api/v1/staff/{staff_id}/login` | Owner |
| Set a new password | POST | `/api/v1/staff/{staff_id}/password` | Owner |
| Take the login away | DELETE | `/api/v1/staff/{staff_id}/login` | Owner |
| Give staff a fingerprint number | POST | `/api/v1/staff/{staff_id}/finger` | Owner |
| Pay a salary | POST | `/api/v1/staff/{staff_id}/salary` | Owner |
| Bring back someone who left | POST | `/api/v1/staff/{staff_id}/return` | Owner |

## Expenses

| What | Method | Address | Who |
|---|---|---|---|
| Add an expense | POST | `/api/v1/expenses` | Owner, reception: Expenses |
| List expenses | GET | `/api/v1/expenses` | Owner, reception: Expenses |

## Notifications

| What | Method | Address | Who |
|---|---|---|---|
| Key for the browser | GET | `/api/v1/push/key` | Everyone |
| Turn on for a phone | POST | `/api/v1/push/subscribe` | Everyone logged in |
| Send me a test | POST | `/api/v1/push/test` | Everyone logged in |
| Turn off for a phone | POST | `/api/v1/push/unsubscribe` | Everyone |

## Clean up

| What | Method | Address | Who |
|---|---|---|---|
| Delete the expense | DELETE | `/api/v1/expenses/{expense_id}` | Owner, reception: Expenses |
| Cancel the payment | POST | `/api/v1/payments/{payment_id}/cancel` | Owner, reception: Correct payments |
| Take the workout away | DELETE | `/api/v1/assignments/{assignment_id}` | Owner, reception: Workout or Meal plans |
| Delete the workout plan | DELETE | `/api/v1/programs/{program_id}` | Owner, reception: Workout or Meal plans |
| Stop selling the plan | PUT | `/api/v1/plans/{test_plan_id}` | Owner, reception: Change membership plans |
| Remove the staff member | DELETE | `/api/v1/staff/{staff_id}` | Owner |
| Log out | POST | `/api/v1/auth/logout` | Everyone logged in |
