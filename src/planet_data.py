"""Read the NASA TRAPPIST-1 CSV downloaded from Kaggle."""

import csv
import math

PLANET_IDS = tuple("bcdefgh")
PERIOD_COLUMN = "Orbital Period (days)"
PROFILE_COLUMNS = (
    PERIOD_COLUMN,
    "Orbit Semi-Major Axis (AU)",
    "Eccentricity",
    "Inclination (deg)",
    "Planet Mass (Jupiter mass)",
    "Planet Radius (Jupiter radii)",
    "Planet Density (g/cm**3)",
    "Discovery Method",
)


def _read_planet_rows(path):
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
            planets[letter] = row

    if set(planets) != set(PLANET_IDS):
        raise ValueError("The dataset must include all seven planets, b through h.")
    return planets


def read_planets(path):
    return {
        letter: float(row[PERIOD_COLUMN])
        for letter, row in _read_planet_rows(path).items()
    }


def print_planets(path, selection):
    if not path.is_file():
        raise ValueError(f"Planet dataset missing: {path}. See the README for the Kaggle download.")
    planets = _read_planet_rows(path)
    for planet_id, letter in enumerate(PLANET_IDS):
        if selection not in ("all", letter):
            continue
        print(f"TRAPPIST-1 {letter} (ESA ID {planet_id})")
        for column in PROFILE_COLUMNS:
            value = (planets[letter].get(column) or "").strip()
            print(f"  {column}: {value or 'Not available'}")
