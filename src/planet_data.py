"""Read the NASA TRAPPIST-1 CSV downloaded from Kaggle."""

import csv
import math

PLANET_IDS = tuple("bcdefgh")
PERIOD_COLUMN = "Orbital Period (days)"


def read_planets(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        required = {"Host Name", "Letter", PERIOD_COLUMN}
        if not required.issubset(rows.fieldnames or ()):
            raise ValueError("Expected the TRAPPIST-1 CSV with planet letters and orbital periods.")
        planets = {}
        for row in rows:
            if row["Host Name"] != "TRAPPIST-1":
                continue
            letter = row["Letter"]
            if letter not in PLANET_IDS or letter in planets:
                raise ValueError(f"Unexpected or duplicate planet ID: {letter}")
            period = float(row[PERIOD_COLUMN] or "nan")
            if not math.isfinite(period) or period <= 0:
                raise ValueError(f"Invalid orbital period for planet {letter}.")
            planets[letter] = period

    if set(planets) != set(PLANET_IDS):
        raise ValueError("The dataset must include all seven planets, b through h.")
    return planets
