# Filtry zadań w tematach i przypisane do nich zadania, każde sprawdzone ręcznie po treści.
# Zadania trafiają na produkcję z tym samym id co w bazie lokalnej, więc id działają w obu.
# Filtr ma obejmować mniej więcej co najmniej 10% zadań tematu, mniejsze łączy się z innymi.
# Kolejność filtrów w słowniku to kolejność przycisków.
FILTERS: dict[str, dict[str, dict[str, tuple[str, list[int]]]]] = {
    "matura-podstawowa": {
        # Bryła tak, jak nazywa ją treść: sześcian i prostopadłościan nie są w graniastosłupach.
        "stereometria": {
            "ostroslup": (
                "Ostrosłup",
                [776, 777, 778, 779, 784, 787, 788, 791, 794, 800, 805, 807, 809],
            ),
            "graniastoslup": ("Graniastosłup", [775, 780, 781, 782, 785, 786, 790, 802]),
            "szescian": ("Sześcian", [783, 789, 798, 804]),
            "prostopadloscian": ("Prostopadłościan", [792, 793, 795, 799]),
            "walec": ("Walec", [803, 806, 808, 811]),
            "stozek": ("Stożek", [796, 797, 801, 808, 810]),
        },
    },
    "matura-rozszerzona": {
        "stereometria": {
            "ostroslup": ("Ostrosłup", [955, 982, 1012, 1040, 1145, 1173, 1199, 1228]),
            "graniastoslup": (
                "Graniastosłup, sześcian, prostopadłościan",
                [896, 911, 954, 983, 1070, 1086, 1117],
            ),
            "walec-stozek": ("Walec i stożek", [1140, 1215]),
        },
    },
}
