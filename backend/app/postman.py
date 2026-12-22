"""Makes the Postman collection and the API list in docs/. Run: python -m app.cli postman

The requests are in an order that works from top to bottom: each one saves what a later one needs.
A test checks that every address of the API is here.
"""

import json
from typing import NamedTuple

from app.core.config import BACKEND_DIR

DOCS = BACKEND_DIR.parent / "docs"
PICTURE = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
SAVE = "pm.collectionVariables.set"
TOKEN = SAVE + "('{0}_token', r.access_token)"
DAYS = '"days": [{"name": "Day A", "items": [{"name": "Squat", "sets": 3, "reps": "10", "rest": 60}]}]'


class Call(NamedTuple):
    name: str
    method: str
    path: str  # with {{variables}} where the API has {id}
    who: str  # who may use it, for the API list
    body: str = ""
    save: str = ""  # JavaScript; r is the answer
    token: str = "owner"
    before: str = ""
    headers: dict[str, str] = {}


def _login(who: str, name: str, password: str) -> str:
    return f'{{"login": "{{{{{name}}}}}", "password": "{{{{{password}}}}}"}}'


FOLDERS: list[tuple[str, str, list[Call]]] = [
    (
        "Quick check",
        "Only reads, so it is safe on the live system. Run this folder to see if everything answers, and how fast.",
        [
            Call("Is it running?", "GET", "/api/health", "Everyone", token=""),
            Call(
                "Website: gym, branches and prices",
                "GET",
                "/api/v1/site",
                "Everyone",
                token="",
                save=f"{SAVE}('plan_id', r.plans[0].id); {SAVE}('plan_name', r.plans[0].name); "
                f"{SAVE}('branch_id', r.branches[0].id)",
            ),
            Call(
                "Log in as owner",
                "POST",
                "/api/v1/auth/login",
                "Everyone",
                _login("owner", "owner_email", "owner_password"),
                TOKEN.format("owner"),
                token="",
            ),
            Call("Who am I?", "GET", "/api/v1/auth/me", "Everyone logged in"),
            Call("Overview", "GET", "/api/v1/overview?months=6&week=0&period=30d", "Owner, reception"),
            Call("Waiting for you", "GET", "/api/v1/todo", "Owner, reception"),
            Call("Members", "GET", "/api/v1/members?status=all&page=1&size=50", "Owner, reception: Members"),
            Call("Invoices", "GET", "/api/v1/invoices?status=all&page=1&size=50", "Owner, reception: Payments"),
            Call("Attendance today", "GET", "/api/v1/attendance", "Owner, reception: Attendance"),
            Call("Reports", "GET", "/api/v1/reports?months=6", "Owner, reception: Reports"),
        ],
    ),
    (
        "Login",
        "The access token works for 15 minutes. The refresh cookie gets a new one; Postman keeps the cookie by itself.",
        [
            Call(
                "Register a new member",
                "POST",
                "/api/v1/auth/register",
                "Everyone",
                '{"name": "Postman Member", "phone": "{{member_phone}}", "password": "{{member_password}}", '
                '"plan_id": {{plan_id}}, "branch_id": {{branch_id}}}',
                TOKEN.format("member"),
                token="",
                before=f"{SAVE}('member_phone', '079' + String(Date.now()).slice(-7))",
            ),
            Call(
                "Log in as member",
                "POST",
                "/api/v1/auth/login",
                "Everyone",
                _login("member", "member_phone", "member_password"),
                TOKEN.format("member"),
                token="",
            ),
            Call(
                "Change my password",
                "POST",
                "/api/v1/auth/password",
                "Everyone logged in",
                '{"current": "{{member_password}}", "new": "{{member_password}}"}',
                TOKEN.format("member"),
                token="member",
            ),
            Call(
                "Log in as reception",
                "POST",
                "/api/v1/auth/login",
                "Everyone",
                _login("reception", "reception_email", "reception_password"),
                TOKEN.format("reception"),
                token="",
            ),
            Call(
                "New access token",
                "POST",
                "/api/v1/auth/refresh",
                "The refresh cookie",
                save=TOKEN.format("reception"),
                token="",
            ),
        ],
    ),
    (
        "Settings",
        "Only the owner. The switches decide what reception and members can use.",
        [
            Call(
                "Read settings",
                "GET",
                "/api/v1/settings",
                "Owner",
                save="const {branches, features, log, ...own} = r; "
                f"{SAVE}('settings', JSON.stringify(own)); {SAVE}('branch', JSON.stringify("
                "{name: branches[0].name, address: branches[0].address}))",
            ),
            Call("Save gym details", "PUT", "/api/v1/settings", "Owner", "{{settings}}"),
            Call(
                "Turn a switch on or off",
                "PUT",
                "/api/v1/settings/features",
                "Owner",
                '{"portal": "member", "key": "tickets", "on": true}',
            ),
            Call("Save a branch", "PUT", "/api/v1/settings/branches/{{branch_id}}", "Owner", "{{branch}}"),
            Call(
                "New door key (the old key stops working)",
                "POST",
                "/api/v1/settings/branches/{{branch_id}}/device-key",
                "Owner",
                save=f"{SAVE}('device_key', r.device_key)",
            ),
        ],
    ),
    (
        "Membership plans",
        "",
        [
            Call(
                "Add a plan",
                "POST",
                "/api/v1/plans",
                "Owner, reception: Change membership plans",
                '{"name": "Postman plan", "months": 1, "price": 1000, "people": 4, "note": "Test", '
                '"public": false, "active": true}',
            ),
            Call(
                "List plans",
                "GET",
                "/api/v1/plans",
                "Owner, reception",
                save=f"{SAVE}('test_plan_id', r.filter(p => p.name === 'Postman plan' && p.active).at(-1).id)",
            ),
        ],
    ),
    (
        "Members",
        "",
        [
            Call(
                "Add a member",
                "POST",
                "/api/v1/members",
                "Owner, reception: Members",
                '{"name": "Postman Payer", "phone": "{{payer_phone}}", "plan_id": {{test_plan_id}}, '
                '"branch_id": {{branch_id}}}',
                f"{SAVE}('member_id', r.id)",
                before=f"{SAVE}('payer_phone', '078' + String(Date.now()).slice(-7))",
            ),
            Call(
                "Add a second member",
                "POST",
                "/api/v1/members",
                "Owner, reception: Members",
                '{"name": "Postman Friend", "phone": "{{friend_phone}}", "plan_id": {{test_plan_id}}}',
                f"{SAVE}('friend_id', r.id)",
                before=f"{SAVE}('friend_phone', '076' + String(Date.now()).slice(-7))",
            ),
            Call(
                "Find a member",
                "GET",
                "/api/v1/members?q={{member_phone}}",
                "Owner, reception: Members",
                save=f"{SAVE}('portal_member_id', r.items[0].id)",
            ),
            Call("Read a member", "GET", "/api/v1/members/{{member_id}}", "Owner, reception: Members"),
            Call(
                "Change a member",
                "PUT",
                "/api/v1/members/{{member_id}}",
                "Owner, reception: Members",
                '{"name": "Postman Payer", "phone": "{{payer_phone}}", "branch_id": {{branch_id}}}',
            ),
            Call(
                "One pays for another",
                "POST",
                "/api/v1/members/{{member_id}}/group",
                "Owner, reception: Members",
                '{"member_id": {{friend_id}}}',
            ),
            Call("Take out of the group", "DELETE", "/api/v1/members/{{friend_id}}/group", "Owner, reception: Members"),
            Call(
                "Set a portal password",
                "POST",
                "/api/v1/members/{{member_id}}/password",
                "Owner, reception: Members",
                '{"password": "{{member_password}}"}',
            ),
            Call(
                "Give a fingerprint number",
                "POST",
                "/api/v1/members/{{member_id}}/finger",
                "Owner, reception: Members",
                save=f"{SAVE}('finger_no', r.finger_no)",
            ),
            Call(
                "Import from Excel (CSV)",
                "POST",
                "/api/v1/members/import",
                "Owner",
                '{"csv": "name,phone,plan,months,paid_until\\nPostman Import,{{import_phone}},{{plan_name}},1,"}',
                before=f"{SAVE}('import_phone', '075' + String(Date.now()).slice(-7))",
            ),
        ],
    ),
    (
        "Payments",
        "",
        [
            Call(
                "Find an invoice",
                "GET",
                "/api/v1/invoices?q=Postman Payer&status=open",
                "Owner, reception: Payments",
                save=f"{SAVE}('invoice_id', r.items[0].id)",
            ),
            Call(
                "Change an invoice",
                "PUT",
                "/api/v1/invoices/{{invoice_id}}",
                "Owner, reception: Correct payments",
                '{"amount": 900, "due_on": "{{today}}", "note": "Discount"}',
            ),
            Call(
                "Take a payment",
                "POST",
                "/api/v1/payments",
                "Owner, reception: Payments",
                '{"member_id": {{member_id}}, "plan_id": {{test_plan_id}}, "method": "cash", "amount": 900, '
                '"request_id": "{{$guid}}"}',
                f"{SAVE}('payment_id', r.id)",
            ),
            Call("List payments", "GET", "/api/v1/payments?page=1&size=50", "Owner, reception: Payments"),
            Call("Totals today", "GET", "/api/v1/invoices/totals", "Owner, reception: Payments"),
            Call("Export invoices (CSV)", "GET", "/api/v1/invoices/export?status=all", "Owner, reception: Payments"),
            Call(
                "Find an imported member's invoice",
                "GET",
                "/api/v1/invoices?q=Postman Import&status=open",
                "Owner, reception: Payments",
                save=f"{SAVE}('old_invoice_id', r.items[0].id)",
            ),
            Call(
                "Cancel an invoice",
                "POST",
                "/api/v1/invoices/{{old_invoice_id}}/cancel",
                "Owner, reception: Correct payments",
                '{"reason": "Postman test"}',
            ),
        ],
    ),
    (
        "Door and attendance",
        "The scanner at the door uses its own key (X-Device-Key), not a login.",
        [
            Call(
                "Check in at the desk",
                "POST",
                "/api/v1/door/check-in",
                "Owner, reception: QR access",
                '{"method": "desk", "code": "{{member_id}}", "direction": "in"}',
            ),
            Call(
                "Scan from the device at the door",
                "POST",
                "/api/v1/door/scan",
                "The door device",
                '{"method": "finger", "code": "{{finger_no}}", "direction": "out"}',
                token="",
                headers={"X-Device-Key": "{{device_key}}"},
            ),
            Call(
                "Last tries at the door",
                "GET",
                "/api/v1/door/events?limit=30",
                "Owner, reception: QR access or Attendance",
            ),
            Call("Visits of each member", "GET", "/api/v1/attendance/members?page=1", "Owner, reception: Attendance"),
        ],
    ),
    (
        "Block and unblock",
        "",
        [
            Call(
                "Block a member",
                "POST",
                "/api/v1/members/{{member_id}}/state",
                "Owner, reception: Members",
                '{"action": "block"}',
            ),
            Call(
                "Unblock a member",
                "POST",
                "/api/v1/members/{{member_id}}/state",
                "Owner, reception: Members",
                '{"action": "unblock"}',
            ),
        ],
    ),
    (
        "Workout and meal plans",
        "Use kind=workout or kind=meal.",
        [
            Call(
                "Ready-made plans",
                "GET",
                "/api/v1/programs/ready?kind=workout",
                "Owner, reception: Workout or Meal plans",
            ),
            Call(
                "Make a plan",
                "POST",
                "/api/v1/programs",
                "Owner, reception: Workout or Meal plans",
                f'{{"kind": "workout", "name": "Postman workout", "note": "", {DAYS}}}',
                f"{SAVE}('program_id', r.id)",
            ),
            Call(
                "List plans made here",
                "GET",
                "/api/v1/programs?kind=workout",
                "Owner, reception: Workout or Meal plans",
            ),
            Call(
                "Change a workout plan",
                "PUT",
                "/api/v1/programs/{{program_id}}",
                "Owner, reception: Workout or Meal plans",
                f'{{"kind": "workout", "name": "Postman workout", "note": "Changed", {DAYS}}}',
            ),
            Call(
                "Give it to a member",
                "POST",
                "/api/v1/programs/{{program_id}}/members",
                "Owner, reception: Workout or Meal plans",
                '{"member_id": {{portal_member_id}}}',
            ),
            Call("Read a plan", "GET", "/api/v1/programs/{{program_id}}", "Owner, reception: Workout or Meal plans"),
        ],
    ),
    (
        "Member portal",
        "These use the member's own token.",
        [
            Call("My membership and QR code", "GET", "/api/v1/portal", "Member", token="member"),
            Call(
                "My workout and meals",
                "GET",
                "/api/v1/portal/programs",
                "Member: Workout or Meal plan",
                save=f"{SAVE}('assignment_id', r[0].assignment_id); {SAVE}('item_id', r[0].days[0].items[0].id)",
                token="member",
            ),
            Call(
                "Tick an exercise",
                "POST",
                "/api/v1/portal/ticks",
                "Member: Workout or Meal plan",
                '{"assignment_id": {{assignment_id}}, "item_id": "{{item_id}}", "done": true}',
                token="member",
            ),
            Call(
                "Send a bank slip",
                "POST",
                "/api/v1/portal/slips",
                "Member: Renew online",
                f'{{"amount": 100, "note": "REF 1", "file": "{PICTURE}"}}',
                f"{SAVE}('slip_id', r.id)",
                token="member",
            ),
            Call(
                "Ask to renew",
                "POST",
                "/api/v1/portal/renewals",
                "Member: Renew online",
                '{"plan_id": {{plan_id}}}',
                f"{SAVE}('renewal_id', r.id)",
                token="member",
            ),
            Call(
                "Ask the gym a question",
                "POST",
                "/api/v1/portal/tickets",
                "Member: Help",
                '{"subject": "Postman question", "category": "Other", "text": "Hello"}',
                f"{SAVE}('ticket_id', r.id)",
                token="member",
            ),
            Call("My questions", "GET", "/api/v1/portal/tickets", "Member: Help", token="member"),
            Call("Read my question", "GET", "/api/v1/portal/tickets/{{ticket_id}}", "Member: Help", token="member"),
            Call(
                "Write more",
                "POST",
                "/api/v1/portal/tickets/{{ticket_id}}/reply",
                "Member: Help",
                '{"text": "One more thing"}',
                token="member",
            ),
        ],
    ),
    (
        "Renewals and slips",
        "",
        [
            Call("Slips waiting", "GET", "/api/v1/slips?status=waiting", "Owner, reception: Renewals and slips"),
            Call(
                "See the photo of a slip",
                "GET",
                "/api/v1/slips/{{slip_id}}/file",
                "Owner, reception: Renewals and slips",
            ),
            Call(
                "Answer a slip",
                "POST",
                "/api/v1/slips/{{slip_id}}/answer",
                "Owner, reception: Renewals and slips",
                '{"approve": false, "reason": "Postman test"}',
            ),
            Call("Renewals waiting", "GET", "/api/v1/renewals?status=waiting", "Owner, reception: Renewals and slips"),
            Call(
                "Answer a renewal",
                "POST",
                "/api/v1/renewals/{{renewal_id}}/answer",
                "Owner, reception: Renewals and slips",
                '{"approve": true}',
            ),
        ],
    ),
    (
        "Tickets",
        "",
        [
            Call("List tickets", "GET", "/api/v1/tickets?status=open", "Owner, reception: Tickets", token="reception"),
            Call(
                "Read a ticket", "GET", "/api/v1/tickets/{{ticket_id}}", "Owner, reception: Tickets", token="reception"
            ),
            Call(
                "Answer a ticket",
                "POST",
                "/api/v1/tickets/{{ticket_id}}/reply",
                "Owner, reception: Tickets",
                '{"text": "Hello from the desk"}',
                token="reception",
            ),
            Call(
                "Close a ticket",
                "POST",
                "/api/v1/tickets/{{ticket_id}}/state",
                "Owner, reception: Tickets",
                '{"open": false}',
                token="reception",
            ),
            Call(
                "Write a ticket for the team",
                "POST",
                "/api/v1/tickets",
                "Owner, reception: Tickets",
                '{"subject": "Postman note", "category": "Equipment", "text": "Bench needs repair"}',
                f"{SAVE}('note_id', r.id)",
                token="reception",
            ),
            Call(
                "Close the team ticket",
                "POST",
                "/api/v1/tickets/{{note_id}}/state",
                "Owner, reception: Tickets",
                '{"open": false}',
                token="reception",
            ),
        ],
    ),
    (
        "Staff",
        "Only the owner.",
        [
            Call(
                "Add staff",
                "POST",
                "/api/v1/staff",
                "Owner",
                '{"name": "Postman Trainer", "position": "Trainer", "department": "Fitness", "salary": 50000, '
                '"branch_id": {{branch_id}}}',
            ),
            Call(
                "List staff",
                "GET",
                "/api/v1/staff",
                "Owner",
                save=f"{SAVE}('staff_id', r.filter(p => p.name === 'Postman Trainer').at(-1).id)",
            ),
            Call("Read one person", "GET", "/api/v1/staff/{{staff_id}}", "Owner"),
            Call(
                "Change staff details",
                "PUT",
                "/api/v1/staff/{{staff_id}}",
                "Owner",
                '{"name": "Postman Trainer", "position": "Head trainer", "salary": 60000}',
            ),
            Call(
                "Give a login",
                "POST",
                "/api/v1/staff/{{staff_id}}/login",
                "Owner",
                '{"email": "postman{{$timestamp}}@example.com", "password": "{{member_password}}", "role": "reception"}',
            ),
            Call(
                "Set a new password",
                "POST",
                "/api/v1/staff/{{staff_id}}/password",
                "Owner",
                '{"password": "{{member_password}}"}',
            ),
            Call("Take the login away", "DELETE", "/api/v1/staff/{{staff_id}}/login", "Owner"),
            Call("Give staff a fingerprint number", "POST", "/api/v1/staff/{{staff_id}}/finger", "Owner"),
            Call(
                "Pay a salary",
                "POST",
                "/api/v1/staff/{{staff_id}}/salary",
                "Owner",
                '{"amount": 100, "spent_on": "{{today}}", "note": "Postman test"}',
            ),
            Call("Bring back someone who left", "POST", "/api/v1/staff/{{staff_id}}/return", "Owner"),
        ],
    ),
    (
        "Expenses",
        "",
        [
            Call(
                "Add an expense",
                "POST",
                "/api/v1/expenses",
                "Owner, reception: Expenses",
                '{"label": "Postman expense", "category": "Other", "amount": 100, "spent_on": "{{today}}"}',
            ),
            Call(
                "List expenses",
                "GET",
                "/api/v1/expenses",
                "Owner, reception: Expenses",
                save=f"{SAVE}('expense_id', r.find(e => e.label === 'Postman expense').id)",
            ),
        ],
    ),
    (
        "Notifications",
        "A phone that turned notifications on. Postman cannot be a real phone, so the address here is made up.",
        [
            Call("Key for the browser", "GET", "/api/v1/push/key", "Everyone", token=""),
            Call(
                "Turn on for a phone",
                "POST",
                "/api/v1/push/subscribe",
                "Everyone logged in",
                '{"endpoint": "https://push.example.com/postman", "keys": {"p256dh": "postman", "auth": "postman"}}',
                token="member",
            ),
            Call("Send me a test", "POST", "/api/v1/push/test", "Everyone logged in", token="member"),
            Call(
                "Turn off for a phone",
                "POST",
                "/api/v1/push/unsubscribe",
                "Everyone",
                '{"endpoint": "https://push.example.com/postman"}',
                token="",
            ),
        ],
    ),
    (
        "Clean up",
        "Takes back what the requests above made, as far as the system allows. Payments and members always stay on record.",
        [
            Call("Delete the expense", "DELETE", "/api/v1/expenses/{{expense_id}}", "Owner, reception: Expenses"),
            Call(
                "Cancel the payment",
                "POST",
                "/api/v1/payments/{{payment_id}}/cancel",
                "Owner, reception: Correct payments",
                '{"reason": "Postman test"}',
            ),
            Call(
                "Take the workout away",
                "DELETE",
                "/api/v1/assignments/{{assignment_id}}",
                "Owner, reception: Workout or Meal plans",
            ),
            Call(
                "Delete the workout plan",
                "DELETE",
                "/api/v1/programs/{{program_id}}",
                "Owner, reception: Workout or Meal plans",
            ),
            Call(
                "Stop selling the plan",
                "PUT",
                "/api/v1/plans/{{test_plan_id}}",
                "Owner, reception: Change membership plans",
                '{"name": "Postman plan", "months": 1, "price": 1000, "people": 4, "note": "Test", '
                '"public": false, "active": false}',
            ),
            Call("Remove the staff member", "DELETE", "/api/v1/staff/{{staff_id}}", "Owner"),
            Call("Log out", "POST", "/api/v1/auth/logout", "Everyone logged in", token=""),
        ],
    ),
]

BEFORE_ALL = """
// The "Live" environment has read_only = true, so a click there cannot change real data by mistake.
const isLogin = pm.request.url.getPath().startsWith('/api/v1/auth/login')
if (pm.environment.get('read_only') === 'true' && pm.request.method !== 'GET' && !isLogin) {
  console.warn('Skipped: this environment only reads. Set read_only to false to allow changes.')
  pm.execution.skipRequest()
}
pm.variables.set('today', new Date(Date.now() + 330 * 60000).toISOString().slice(0, 10)) // Sri Lanka
"""
AFTER_ALL = """
const limit = Number(pm.environment.get('max_ms') || 1000)
pm.test('Works', () => pm.expect(pm.response.code, pm.response.text().slice(0, 300)).to.be.oneOf([200, 201]))
pm.test(`Answers in less than ${limit} ms`, () => pm.expect(pm.response.responseTime).to.be.below(limit))
"""


def _script(when: str, code: str) -> dict:
    return {"listen": when, "script": {"type": "text/javascript", "exec": code.strip().split("\n")}}


def _request(c: Call) -> dict:
    path, _, query = c.path.partition("?")
    headers = [{"key": k, "value": v} for k, v in c.headers.items()]
    request = {
        "method": c.method,
        "header": headers,
        "description": f"Who can use it: {c.who}",
        "url": {
            "raw": "{{base_url}}" + c.path,
            "host": ["{{base_url}}"],
            "path": path.strip("/").split("/"),
            "query": [dict(zip(("key", "value"), q.split("="), strict=True)) for q in query.split("&") if q],
        },
        "auth": {"type": "bearer", "bearer": [{"key": "token", "value": f"{{{{{c.token}_token}}}}", "type": "string"}]}
        if c.token
        else {"type": "noauth"},
    }
    if c.body:
        request["header"] = [*headers, {"key": "Content-Type", "value": "application/json"}]
        request["body"] = {"mode": "raw", "raw": c.body, "options": {"raw": {"language": "json"}}}
    events = [_script("prerequest", c.before)] if c.before else []
    if c.save:
        events.append(
            _script("test", f"if (pm.response.code < 300) {{\n  const r = pm.response.json()\n  {c.save}\n}}")
        )
    return {"name": c.name, "event": events, "request": request, "response": []}


def collection() -> dict:
    schema = "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
    return {
        "info": {
            "name": "Muscle Beast Gym API",
            "description": "Choose an environment first. “Quick check” is safe everywhere. "
            "Run the whole collection only on your own computer or a test server: it adds test members and payments.",
            "schema": schema,
        },
        "item": [{"name": n, "description": d, "item": [_request(c) for c in calls]} for n, d, calls in FOLDERS],
        "event": [_script("prerequest", BEFORE_ALL), _script("test", AFTER_ALL)],
    }


def environment(name: str, values: dict[str, str]) -> dict:
    return {
        "name": name,
        "values": [
            {"key": k, "value": v, "type": "secret" if "password" in k else "default", "enabled": True}
            for k, v in values.items()
        ],
        "_postman_variable_scope": "environment",
    }


def environments() -> dict[str, dict]:
    from app.db.seed import DESK, OWNER, PASSWORD

    local = {
        "base_url": "http://localhost:8000",
        "owner_email": OWNER[1],
        "owner_password": PASSWORD,
        "reception_email": DESK[1],
        "reception_password": PASSWORD,
        "member_password": PASSWORD,
        "max_ms": "1000",
        "read_only": "false",
    }
    live = {k: "" for k in local} | {"base_url": "https://musclebeastgym.lk", "max_ms": "1000", "read_only": "true"}
    return {"local": environment("Muscle Beast: my computer", local), "live": environment("Muscle Beast: live", live)}


def api_list() -> str:
    lines = [
        "# API list",
        "",
        "Made by `python -m app.cli postman`. Do not edit by hand.",
        "",
        "Every address starts with the website's address, like `https://musclebeastgym.lk`. Send the access token as",
        "`Authorization: Bearer <token>`. “Reception: Members” means reception needs that switch in Settings.",
        "The owner can also send `X-Branch-Id` to see one branch.",
    ]
    for name, _, calls in FOLDERS:
        lines += ["", f"## {name}", "", "| What | Method | Address | Who |", "|---|---|---|---|"]
        for c in calls:
            path = c.path.partition("?")[0].replace("{{", "{").replace("}}", "}")
            lines.append(f"| {c.name} | {c.method} | `{path}` | {c.who} |")
    return "\n".join(lines) + "\n"


def files() -> dict[str, str]:
    def show(data: dict) -> str:
        return json.dumps(data, indent=2, ensure_ascii=False) + "\n"

    made = {"postman/muscle-beast.postman_collection.json": show(collection()), "API.md": api_list()}
    return made | {f"postman/{k}.postman_environment.json": show(v) for k, v in environments().items()}


def write() -> None:
    for name, content in files().items():
        path = DOCS / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        print(f"Wrote docs/{name}")
