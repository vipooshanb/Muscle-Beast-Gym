"""What the owner can turn on or off for reception and for members, in Settings.

This list is the only place to add a new switch. The server checks every request against it.
"""

from typing import Literal, NamedTuple

Portal = Literal["reception", "member"]


class Feature(NamedTuple):
    key: str
    label: str
    help: str
    on: bool  # until the owner changes it


FEATURES: dict[Portal, list[Feature]] = {
    "reception": [
        Feature("members", "Members", "See, add and change members", True),
        Feature("payments", "Payments", "Take payments and see invoices", True),
        Feature("approvals", "Renewals and slips", "Approve renewal requests and bank slips", True),
        Feature("attendance", "Attendance", "See who came and who is inside", True),
        Feature("door", "QR access", "Scan members in at the desk", True),
        Feature("workouts", "Workout plans", "Make workout plans and give them to members", True),
        Feature("meals", "Meal plans", "Make meal plans and give them to members", True),
        Feature("tickets", "Tickets", "Answer questions from members", True),
        Feature("plans", "Change membership plans", "Add plans and change prices", False),
        Feature("corrections", "Correct payments", "Change invoices, and cancel payments and invoices", False),
        Feature("reports", "Reports", "See income, costs and profit", False),
        Feature("expenses", "Expenses", "See and add expenses", False),
    ],
    "member": [
        Feature("qr", "QR pass", "Show the QR code that opens the door", True),
        Feature("payments", "Payments", "See the bill and old receipts", True),
        Feature("renew", "Renew online", "Ask to renew and send a bank slip", True),
        Feature("attendance", "Visits", "See their own visits", True),
        Feature("workouts", "Workout plan", "Follow the workout plan you gave them", True),
        Feature("meals", "Meal plan", "Follow the meal plan you gave them", True),
        Feature("tickets", "Help", "Send a question to the gym", True),
    ],
}
