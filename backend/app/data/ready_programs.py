"""Ready-made workout and meal plans. A gym starts from one and changes what it likes.

The meal energy figures are rough estimates for normal home portions, not medical advice.
"""


def _workout(name: str, note: str, days: dict[str, list[tuple]]) -> dict:
    return {
        "kind": "workout",
        "name": name,
        "note": note,
        "days": [
            {"name": day, "items": [{"name": n, "sets": s, "reps": r, "rest": rest} for n, s, r, rest in items]}
            for day, items in days.items()
        ],
    }


def _meals(name: str, note: str, days: list[list[tuple[str, int]]]) -> dict:
    times = ["Breakfast", "Lunch", "Snack", "Dinner"]
    return {
        "kind": "meal",
        "name": name,
        "note": note,
        "days": [
            {
                "name": f"Day {i}",
                "items": [{"name": food, "meal": t, "kcal": kcal} for t, (food, kcal) in zip(times, d, strict=True)],
            }
            for i, d in enumerate(days, 1)
        ],
    }


READY = [
    _workout(
        "Beginner full body",
        "Three days a week with a rest day between them. Start light and learn the movements.",
        {
            "Day 1": [
                ("Goblet squat", 3, "10", 90),
                ("Push-up", 3, "8 to 12", 60),
                ("Seated row", 3, "10", 60),
                ("Plank", 3, "30 seconds", 45),
            ],
            "Day 2": [
                ("Leg press", 3, "12", 90),
                ("Lat pulldown", 3, "10", 60),
                ("Dumbbell shoulder press", 3, "10", 60),
                ("Dead bug", 3, "10 each side", 45),
            ],
            "Day 3": [
                ("Romanian deadlift", 3, "10", 90),
                ("Dumbbell bench press", 3, "10", 60),
                ("One-arm dumbbell row", 3, "10 each side", 60),
                ("Farmer walk", 3, "30 metres", 60),
            ],
        },
    ),
    _workout(
        "Push, pull, legs",
        "For people who already train. Repeat the three days, and rest when you need it.",
        {
            "Push": [
                ("Bench press", 4, "6 to 8", 120),
                ("Incline dumbbell press", 3, "10", 90),
                ("Overhead press", 3, "8", 90),
                ("Lateral raise", 3, "15", 45),
                ("Triceps pushdown", 3, "12", 45),
            ],
            "Pull": [
                ("Deadlift", 3, "5", 150),
                ("Pull-up", 3, "As many as you can", 120),
                ("Barbell row", 3, "8", 90),
                ("Face pull", 3, "15", 45),
                ("Biceps curl", 3, "12", 45),
            ],
            "Legs": [
                ("Back squat", 4, "6 to 8", 150),
                ("Leg press", 3, "12", 90),
                ("Leg curl", 3, "12", 60),
                ("Walking lunge", 3, "10 each side", 60),
                ("Standing calf raise", 4, "15", 45),
            ],
        },
    ),
    _workout(
        "Upper and lower",
        "Two different days. Do each one twice a week.",
        {
            "Upper body": [
                ("Bench press", 4, "8", 90),
                ("Barbell row", 4, "8", 90),
                ("Dumbbell shoulder press", 3, "10", 60),
                ("Lat pulldown", 3, "10", 60),
                ("Biceps curl", 3, "12", 45),
            ],
            "Lower body": [
                ("Back squat", 4, "8", 120),
                ("Romanian deadlift", 3, "10", 90),
                ("Leg extension", 3, "12", 60),
                ("Leg curl", 3, "12", 60),
                ("Hanging knee raise", 3, "12", 45),
            ],
        },
    ),
    _workout(
        "Fat-loss circuit",
        "Do all six without a long rest, then rest two minutes. That is one round; do three.",
        {
            "Circuit": [
                ("Kettlebell swing", 3, "15", 20),
                ("Squat jump", 3, "12", 20),
                ("Push-up", 3, "10", 20),
                ("Battle ropes", 3, "30 seconds", 20),
                ("Mountain climber", 3, "30 seconds", 20),
                ("Rowing machine", 3, "250 metres", 120),
            ],
        },
    ),
    _meals(
        "Weight loss",
        "About 1,600 kcal a day. Change the portions to fit the person. Ask a doctor first with diabetes, pregnancy or any illness.",
        [
            [
                ("2 boiled eggs, 2 slices of brown bread, papaya", 380),
                ("Red rice (1 cup), fish curry, gotukola sambol, beans", 560),
                ("Plain curd, half a cup, with a banana", 190),
                ("Grilled chicken, mixed vegetables, 1 roti", 470),
            ],
            [
                ("Oats with milk and an apple", 360),
                ("Red rice (1 cup), dhal, chicken curry, cabbage mallung", 580),
                ("A handful of peanuts", 170),
                ("Vegetable soup, 2 boiled eggs, 1 slice of bread", 430),
            ],
            [
                ("Green gram (1 cup) with a little coconut, tea without sugar", 370),
                ("Chickpea salad with tuna, lime and onion", 520),
                ("Guava and a glass of milk", 210),
                ("String hoppers (5), fish curry, pol sambol (1 spoon)", 490),
            ],
            [
                ("2 egg omelette with vegetables, 1 roti", 390),
                ("Red rice (1 cup), fish ambul thiyal, pumpkin, salad", 550),
                ("Plain curd, half a cup", 120),
                ("Grilled fish, sweet potato, beans", 480),
            ],
            [
                ("Oats with curd and papaya", 350),
                ("Red rice (1 cup), dhal, egg curry, mukunuwenna", 560),
                ("A boiled egg and an orange", 140),
                ("Chicken and vegetable stir fry, half a cup of rice", 500),
            ],
            [
                ("Kurakkan roti (2), dhal", 400),
                ("Red rice (1 cup), prawn curry, snake gourd, salad", 540),
                ("A handful of cashews", 160),
                ("Vegetable and lentil soup, 1 slice of bread, 1 egg", 440),
            ],
            [
                ("2 boiled eggs, string hoppers (3), kiri hodi", 390),
                ("Grilled chicken salad with chickpeas", 540),
                ("Banana and a glass of milk", 220),
                ("Red rice (half a cup), fish curry, kankun", 450),
            ],
        ],
    ),
    _meals(
        "Muscle gain",
        "About 2,600 kcal a day with protein at every meal. Change the portions to fit the person. Ask a doctor first with kidney disease or any illness.",
        [
            [
                ("4 eggs, 3 slices of brown bread, banana, milk", 720),
                ("Rice (2 cups), chicken curry (200 g), dhal, vegetables", 880),
                ("Curd (1 cup) with peanuts and honey", 360),
                ("Rice (1 cup), grilled fish (200 g), beans, salad", 640),
            ],
            [
                ("Oats (1 cup) with milk, banana and peanut butter", 650),
                ("Rice (2 cups), tuna curry, egg, gotukola sambol", 860),
                ("2 boiled eggs and a glass of milk", 300),
                ("Chicken (200 g), sweet potato, vegetables", 700),
            ],
            [
                ("Green gram (2 cups), coconut, 2 eggs", 690),
                ("Rice (2 cups), beef or soya curry, dhal, cabbage", 900),
                ("Banana milk with peanut butter", 380),
                ("Roti (3), fish curry (200 g), salad", 680),
            ],
            [
                ("4 egg omelette, 2 rotis, papaya", 700),
                ("Rice (2 cups), chicken curry (200 g), chickpeas, salad", 900),
                ("Curd (1 cup) with a banana", 290),
                ("String hoppers (10), fish curry, dhal", 690),
            ],
            [
                ("Oats with milk, dates and cashews, 2 eggs", 710),
                ("Rice (2 cups), fish curry (200 g), dhal, mukunuwenna", 850),
                ("Tuna sandwich on brown bread", 340),
                ("Chicken stir fry (200 g), rice (1 cup)", 690),
            ],
            [
                ("Kurakkan roti (3), egg curry (3 eggs)", 720),
                ("Rice (2 cups), prawns, dhal, pumpkin", 840),
                ("A handful of peanuts and a glass of milk", 340),
                ("Grilled chicken (200 g), potatoes, salad", 700),
            ],
            [
                ("Milk rice (2 pieces), 3 boiled eggs, banana", 740),
                ("Rice (2 cups), chicken curry (200 g), vegetables", 860),
                ("Curd (1 cup) with fruit", 280),
                ("Roti (3), dhal, fish (150 g), salad", 710),
            ],
        ],
    ),
    _meals(
        "Balanced vegetarian",
        "About 1,800 kcal a day, with lentils, peas, soya or milk at every meal. Change the portions to fit the person.",
        [
            [
                ("Green gram (1 cup), coconut, banana", 430),
                ("Red rice (1.5 cups), dhal, soya curry, gotukola sambol", 640),
                ("Curd with papaya", 190),
                ("Roti (2), chickpea curry, salad", 540),
            ],
            [
                ("Oats with milk, peanuts and an apple", 450),
                ("Red rice (1.5 cups), cowpea curry, pumpkin, mallung", 630),
                ("A handful of cashews", 160),
                ("String hoppers (7), dhal, kiri hodi, beans", 560),
            ],
            [
                ("Kurakkan roti (2), dhal, orange", 440),
                ("Vegetable rice with tofu and peas", 620),
                ("Glass of milk and a banana", 220),
                ("Lentil soup, 2 slices of brown bread, salad", 520),
            ],
            [
                ("Chickpeas (1 cup) with onion and coconut", 420),
                ("Red rice (1.5 cups), dhal, paneer or tofu curry, beans", 660),
                ("Guava and peanuts", 200),
                ("Dosa (2), sambar, coconut chutney", 530),
            ],
            [
                ("Oats with curd and fruit", 400),
                ("Red rice (1.5 cups), soya curry, beetroot, mukunuwenna", 640),
                ("Roasted chickpeas", 180),
                ("Roti (2), mixed vegetable and lentil curry, curd", 570),
            ],
        ],
    ),
]
