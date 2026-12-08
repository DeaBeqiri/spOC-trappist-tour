from pathlib import Path

from planet_data import PLANET_IDS, print_planets

if __name__ == "__main__":
    choice = input("Zgjidh b, c, d, e, f, g, h ose all: ").strip().lower()
    if choice in (*PLANET_IDS, "all"):
        dataset = Path(__file__).resolve().parents[1] / "data" / "dataset.csv"
        try:
            print_planets(dataset, choice)
        except (OSError, ValueError) as error:
            print(error)
    else:
        print("Zgjedhje e pavlefshme. Provo një shkronjë nga b deri te h ose all.")