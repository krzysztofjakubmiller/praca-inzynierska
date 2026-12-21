# Filtry zadań w tematach i przypisane do nich zadania, każde sprawdzone ręcznie po treści.
# Zadania trafiają na produkcję z tym samym id co w bazie lokalnej, więc id działają w obu.
# Filtr ma obejmować mniej więcej co najmniej 10% zadań tematu, mniejsze łączy się z innymi.
# Kolejność filtrów w słowniku to kolejność przycisków.
#
# Bez filtrów zostają tematy z kilkoma zadaniami (podstawa: procenty, wielomiany, wartość
# bezwzględna, inne funkcje; rozszerzenie: funkcja wykładnicza, kombinatoryka, ciągi).
FILTERS: dict[str, dict[str, dict[str, tuple[str, list[int]]]]] = {
    "matura-podstawowa": {
        "statystyka": {
            "diagram": (
                "Dane z diagramu lub tabeli",
                [757, 758, 759, 761, 762, 763, 765, 767, 768, 770, 771, 774],
            ),
            "srednia": ("Średnia z podanych liczb", [760, 764, 766, 769, 772, 773]),
        },
        "potegi": {
            "potegi": ("Potęgi", [30, 31, 36, 39, 42, 46, 49, 51]),
            "pierwiastki": (
                "Pierwiastki i wykładniki wymierne",
                [32, 33, 34, 37, 40, 43, 45, 47, 48, 50],
            ),
            "wzory": ("Wzory skróconego mnożenia", [35, 38, 41, 75]),
        },
        "logarytmy": {
            "suma-roznica": ("Suma i różnica logarytmów", [52, 53, 55, 58, 60, 62]),
            "jedna-liczba": ("Logarytm jednej liczby", [54, 61, 63, 262]),
            "przeksztalcanie": ("Przekształcanie wyrażeń", [56, 57, 59, 1710]),
        },
        "dowody-algebra": {
            "litery": (
                "Wyrażenie z literą",
                [579, 581, 582, 585, 587, 588, 589, 590, 591, 1737],
            ),
            "potegi": ("Potęgi i duże liczby", [580, 583, 584, 586]),
        },
        "kombinatoryka": {
            "liczby": (
                "Liczby",
                [592, 594, 595, 596, 599, 600, 601, 602, 603, 604, 606, 607, 1733],
            ),
            "inne": ("Inne", [597, 598, 605]),
        },
        "rachunek-prawdopodobienstwa": {
            "kostka": ("Rzut kostką", [634, 637, 639]),
            "dwa-zbiory": ("Losowanie z dwóch zbiorów", [635, 636, 638, 641]),
            "jeden-zbior": ("Dwa losowania z jednego zbioru", [629, 630, 631, 632, 642]),
            "jedno-losowanie": ("Jedno losowanie", [633, 640]),
        },
        "algebra": {
            "wzory": ("Wzory skróconego mnożenia", [64, 67, 71, 73, 76]),
            "wymierne": ("Wyrażenia wymierne", [65, 68, 70, 72, 74]),
        },
        "rownania-nierownosci": {
            "nierownosci-liniowe": ("Nierówności liniowe", [432, 440, 441, 443, 445, 446, 448]),
            "nierownosci-kwadratowe": (
                "Nierówności kwadratowe",
                [424, 427, 428, 431, 434, 437, 439, 444],
            ),
            "rownania-wymierne": ("Równania wymierne", [426, 429, 433, 442]),
            "rownania-iloczyn": ("Równania w postaci iloczynu", [425, 430, 435, 436, 438, 447]),
        },
        "wykresy": {
            "kilka-wzorow": (
                "Funkcja opisana kilkoma wzorami",
                [261, 263, 264, 265, 266, 267, 268, 269, 271, 272, 273, 274],
            ),
            "odczyt": ("Odczytywanie z wykresu", [245, 246, 247, 248, 249, 253, 254, 256, 257]),
            "tabela-wzor": ("Funkcja w tabeli lub wzorem", [252, 258, 259, 260]),
            "wykladnicza": ("Zastosowania funkcji wykładniczej", [250, 251, 255]),
        },
        "funkcja-liniowa": {
            "rownolegle": (
                "Proste równoległe i prostopadłe",
                [80, 84, 87, 88, 89, 90, 91, 92, 115, 116],
            ),
            "parametr": ("Miejsce zerowe i parametr", [115, 117, 118, 119, 124, 125, 126, 128, 129]),
            "wykres": ("Wykres i współczynniki", [81, 114, 120, 124, 127, 130, 131, 132]),
            "uklad": ("Układ równań na wykresie", [78, 82, 85, 159]),
            "tresc": ("Zadania z treścią", [121, 122, 123]),
        },
        "uklad-rownan": {
            "tresc": ("Zadania z treścią", [154, 155, 157, 161, 162, 163, 165, 166]),
            "rozwiazywanie": ("Rozwiązywanie układu", [156, 158, 160, 164]),
        },
        "geometria-analityczna": {
            "okrag": ("Okrąg", [608, 613, 614, 617, 619, 620, 621, 622, 624, 625, 628]),
            "wielokaty": (
                "Trójkąty i czworokąty",
                [609, 611, 612, 615, 616, 618, 622, 623, 624, 626, 627],
            ),
            "symetria": ("Symetrie", [614, 620, 622]),
        },
        "ciagi": {
            "arytmetyczny": (
                "Ciąg arytmetyczny",
                [346, 348, 353, 356, 357, 361, 364, 365, 368, 369, 370, 373, 375, 376, 377, 379,
                 380, 382, 383, 384],
            ),
            "geometryczny": (
                "Ciąg geometryczny",
                [345, 349, 352, 355, 357, 359, 360, 362, 364, 366, 371, 374, 375, 378, 379, 381,
                 385],
            ),
            "wzor": (
                "Ciąg określony wzorem",
                [344, 347, 350, 351, 354, 355, 358, 360, 363, 364, 367, 368, 372, 376, 377, 379,
                 382, 383],
            ),
            "rekurencyjne": ("Ciągi rekurencyjne", [363, 364, 377, 382, 383]),
        },
        "trygonometria": {
            "trojkat": ("Trójkąt prostokątny", [396, 397, 398, 401, 402, 404, 408, 409, 411]),
            "wartosci": ("Jedna funkcja z drugiej", [391, 395, 399, 400, 405, 407, 410, 412]),
            "wyrazenia": ("Upraszczanie wyrażeń", [387, 388, 393, 394, 403, 406]),
            "rozwarty": ("Kąt rozwarty i układ współrzędnych", [386, 389, 392, 399, 407, 412]),
        },
        "funkcja-kwadratowa": {
            "wzor": ("Wyznaczanie wzoru", [178, 181, 188, 191, 194, 198, 200, 201, 207, 210]),
            "miejsca-zerowe": (
                "Miejsca zerowe i nierówności",
                [167, 169, 177, 183, 192, 196, 204, 210],
            ),
            "wierzcholek": (
                "Wierzchołek i wartość największa",
                [174, 179, 185, 186, 187, 190, 195, 205, 206, 208, 211],
            ),
            "przesuniecie": ("Przesunięcie wykresu", [192, 196, 202, 207, 212, 214]),
            "wykres": (
                "Odczytywanie z wykresu",
                [172, 177, 178, 179, 182, 186, 187, 188, 194, 195, 196, 214],
            ),
            "tresc": ("Zadania z treścią", [170, 185, 208]),
        },
        "planimetria": {
            "katy-okrag": (
                "Kąty w okręgu",
                [813, 822, 827, 834, 836, 839, 842, 843, 848, 850, 851, 856, 858, 861],
            ),
            "okrag": (
                "Okrąg i koło",
                [814, 825, 832, 846, 847, 855, 857, 860, 863, 864, 865, 867],
            ),
            "podobienstwo": (
                "Podobieństwo i twierdzenie Talesa",
                [815, 820, 823, 826, 828, 830, 840, 844, 849, 854, 859, 862, 867],
            ),
            "trygonometria": (
                "Trygonometria w figurach",
                [812, 817, 821, 824, 829, 831, 833, 835, 838, 845, 852, 853],
            ),
            "czworokaty": (
                "Czworokąty",
                [820, 821, 826, 829, 830, 831, 833, 835, 837, 840, 841, 849, 854, 868],
            ),
            "foremne": ("Wielokąty foremne", [818, 819, 848, 857, 860]),
            "dowody": ("Dowody", [863, 864, 865, 867, 868, 869, 870]),
        },
        "optymalizacja": {
            "figury": ("Figury i bryły", [168, 173, 176, 180, 193, 197, 213]),
            "zastosowania": ("Zysk, przychód i inne zastosowania", [171, 175, 184, 199, 203, 209]),
        },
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
        "trygonometria": {
            "rownania": (
                "Równania trygonometryczne",
                [882, 898, 913, 927, 956, 984, 1013, 1041, 1056, 1072, 1087, 1102, 1118, 1131,
                 1146, 1174, 1200, 1216, 1229],
            ),
            "wartosci": ("Wartości i wyrażenia", [1028, 1054, 1071, 1158]),
            "trojkat": ("Trygonometria w trójkącie", [912, 940, 969]),
        },
        "wartosc-bezwzgledna": {
            "rownania": (
                "Równania i nierówności",
                [1057, 1073, 1088, 1132, 1147, 1175, 1190, 1217],
            ),
            "parametr": ("Parametr i wykres", [997, 1042, 1133, 1201, 1202]),
        },
        "wzory-vieta": {
            "parametr": (
                "Równania z parametrem",
                [885, 900, 915, 928, 957, 985, 1014, 1045, 1060, 1075, 1089, 1119, 1148, 1176,
                 1204, 1218, 1230],
            ),
            "wielomiany": (
                "Wielomiany",
                [884, 899, 900, 915, 942, 998, 1043, 1058, 1074, 1104, 1134, 1161, 1230],
            ),
        },
        "logarytmy": {
            "obliczenia": (
                "Obliczanie wartości",
                [876, 906, 920, 932, 960, 1004, 1019, 1064, 1181, 1194, 1222],
            ),
            "dowody": ("Dowody", [889, 975, 1048, 1079, 1111, 1209]),
        },
        "dowody-algebra": {
            "nierownosci": (
                "Nierówności i równości",
                [901, 917, 944, 1002, 1032, 1062, 1076, 1136, 1165, 1192],
            ),
            "podzielnosc": ("Podzielność", [872, 1219]),
        },
        "rachunek-prawdopodobienstwa": {
            "bernoulli": ("Schemat Bernoulliego", [926, 981, 1085, 1116, 1198, 1227]),
            "calkowite": (
                "Prawdopodobieństwo całkowite",
                [939, 994, 1011, 1039, 1069, 1100, 1214],
            ),
            "warunkowe": ("Prawdopodobieństwo warunkowe", [910, 953, 1053, 1144, 1214]),
            "zliczanie": ("Zliczanie zdarzeń", [895, 953, 1130, 1144, 1172]),
        },
        "nieskonczonosc-w-ciagach": {
            "szereg": (
                "Szereg geometryczny",
                [877, 907, 921, 948, 976, 1005, 1020, 1080, 1139, 1182, 1223],
            ),
            "granica": ("Granica ciągu", [890, 933, 961, 1035, 1049, 1065, 1167, 1210]),
        },
        "granice": {
            "nieskonczonosc": ("Granica w nieskończoności", [874, 988, 1123]),
            "punkt": ("Granica w punkcie", [904, 947, 1017, 1092, 1109, 1151]),
        },
        "geometria-analityczna": {
            "okregi": (
                "Okręgi",
                [903, 918, 931, 973, 1033, 1046, 1078, 1108, 1138, 1207, 1221],
            ),
            "proste": (
                "Proste, trójkąty i czworokąty",
                [873, 888, 946, 1006, 1047, 1063, 1121, 1166, 1193, 1208],
            ),
            "wektory": ("Wektory", [887, 902, 1091]),
        },
        "pochodna": {
            "styczna": ("Styczna do wykresu", [894, 925, 952, 966, 980, 1083, 1115, 1186, 1226]),
            "pochodna": ("Pochodna i ekstrema", [881, 1010, 1024, 1068, 1084]),
        },
        "optymalizacja": {
            "bryly": ("Bryły", [878, 922, 949, 977, 1050, 1112, 1141]),
            "figury": ("Figury płaskie", [891, 908, 963, 1036, 1066, 1169]),
            "uklad": ("W układzie współrzędnych", [1007, 1095, 1211, 1224]),
        },
        "planimetria": {
            "dowody": (
                "Dowody",
                [879, 892, 909, 923, 950, 978, 1008, 1038, 1051, 1067, 1081, 1113, 1127, 1143,
                 1155, 1168, 1170, 1196, 1212, 1225],
            ),
            "obliczenia": (
                "Zadania obliczeniowe",
                [880, 893, 924, 951, 979, 1009, 1037, 1052, 1082, 1096, 1114, 1128, 1142, 1154,
                 1171, 1197, 1213],
            ),
            "okrag": (
                "Okrąg wpisany lub opisany",
                [893, 923, 924, 950, 951, 979, 1009, 1038, 1052, 1067, 1082, 1096, 1127, 1128,
                 1171, 1196, 1197, 1212, 1225],
            ),
            "sinusy": (
                "Twierdzenie sinusów i cosinusów",
                [893, 951, 1037, 1067, 1082, 1128, 1154, 1197],
            ),
        },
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
