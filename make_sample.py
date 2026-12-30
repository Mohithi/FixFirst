"""Creates sample.csv: 100 made-up reviews for testing."""
import csv
import random
from datetime import date, timedelta

TEXTS = {
    1: ["Money deducted but order failed", "Cannot log in, OTP never arrives",
        "Refund not received after two weeks", "App crashes on checkout"],
    2: ["Delivery was very late", "App is slow to load", "Please add dark mode"],
    5: ["Works great", "Quick delivery, happy with it"],
}

random.seed(1)  # same data every run
with open("sample.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["review_text", "rating", "date", "app_version"])
    for _ in range(100):
        rating = random.choice([1, 1, 2, 5])
        day = date(2026, 10, 1) + timedelta(days=random.randrange(60))
        version = "2.0" if day < date(2026, 11, 1) else "2.1"
        writer.writerow([random.choice(TEXTS[rating]), rating, day, version])
