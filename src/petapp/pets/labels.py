"""What is printed on the boxes. Ink sets are paper, print and the shape behind the pet."""
INK = {"teal": ("#2F6F73", "#FBF1DC", "#E9B93F"), "tealr": ("#2F6F73", "#FBF1DC", "#CF3A2B"),
       "gold": ("#E9B93F", "#23202B", "#CF3A2B"), "goldt": ("#E9B93F", "#23202B", "#2F6F73"),
       "sand": ("#F0DBA9", "#23202B", "#CF3A2B"), "red": ("#CF3A2B", "#FBF1DC", "#F3D9A0"),
       "redb": ("#CF3A2B", "#FBF1DC", "#9FC3CF"), "cream": ("#FBF1DC", "#A32A1E", "#E9B93F"),
       "creamg": ("#FBF1DC", "#23202B", "#7D9B52"), "navy": ("#263A5E", "#FBF1DC", "#CF3A2B"),
       "navyg": ("#263A5E", "#FBF1DC", "#E9B93F"), "pink": ("#E88F84", "#23202B", "#FBF1DC"),
       "green": ("#7D9B52", "#23202B", "#FBF1DC")}
SHAPES = ("circle", "arch", "circle", "square")
CHOICES = {"teal": "Teal", "gold": "Gold", "red": "Red", "cream": "Cream", "navyg": "Navy", "pink": "Pink"}

# Our own pets, by number
INKS = ("", "teal", "gold", "sand", "red", "cream", "navy", "tealr", "pink", "goldt", "creamg", "redb", "navyg", "gold", "red",
        "navyg", "pink", "creamg", "teal", "sand", "green", "tealr", "cream", "navyg", "redb", "cream", "navyg", "tealr", "goldt",
        "red", "teal")
KINDS = {"Animals": (1, 2, 10, 11, 12, 16), "Anime": (5, 7, 8, 9, 15, 21), "Games": (4, 6, 13, 14, 19, 20, 24),
         "Stories": (3, 17, 18, 22, 23), "Famous": (25, 26, 27, 28, 29, 30)}


def look(number: int, ink: str, shape: str) -> tuple[str, str]:
    """A pet's ink set and shape. Our own go by number, others say which."""
    if 0 < number < len(INKS):
        return INKS[number], SHAPES[number % 4]
    return ink if ink in INK else "teal", shape if shape in SHAPES else "circle"


def kind(number: int) -> str:
    return next((k for k, numbers in KINDS.items() if number in numbers), "")

# Where the famous ones come from
ORIGINS = {25: "Chinese legend, 1500s", 26: "Alice in Wonderland, 1865", 27: "Dracula, 1897", 28: "Detective stories from 1887",
           29: "Winsor McCay film, 1914", 30: "Rust community mascot, by Karen Rustad Tölva"}
