# Filtry zadań w tematach i przypisane do nich zadania, każde sprawdzone ręcznie po treści.
# Zadania trafiają na produkcję z tym samym id co w bazie lokalnej, więc id działają w obu.
# Filtr ma obejmować mniej więcej co najmniej 10% zadań tematu, mniejsze łączy się z innymi.
# Zadanie może należeć do kilku filtrów. Kolejność filtrów w słowniku to kolejność przycisków.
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
        "trojkaty-i-czworokaty": {
            "podobienstwo": (
                "Podobieństwo i stosunek pól",
                [880, 892, 909, 978, 1051, 1113, 1114, 1142, 1143, 1155, 1170],
            ),
            "sinusy": ("Twierdzenie sinusów i cosinusów", [880, 1037, 1051, 1154, 1213]),
            "dowody": ("Dowody", [879, 892, 909, 978, 1008, 1051, 1081, 1113, 1143, 1155, 1170]),
        },
        "okregi": {
            "okrag-opisany": (
                "Okrąg opisany i kąty w okręgu",
                [924, 951, 979, 1009, 1067, 1096, 1127, 1128, 1171, 1196, 1197, 1225],
            ),
            "okrag-wpisany": (
                "Okrąg wpisany i styczne",
                [893, 923, 950, 1038, 1052, 1082, 1168, 1171, 1212, 1225],
            ),
            "sinusy": (
                "Twierdzenie sinusów i cosinusów",
                [893, 951, 979, 1067, 1082, 1128, 1171, 1197, 1225],
            ),
            "podobienstwo": ("Podobieństwo i stosunek pól", [924, 1038, 1067, 1127, 1168]),
            "dowody": ("Dowody", [923, 950, 1038, 1067, 1127, 1168, 1196, 1212, 1225]),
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
    "e8": {
        "katy-i-symetria": {
            "trojkat": (
                "Kąty w trójkącie",
                [1240, 1241, 1257, 1324, 1341, 1360, 1416, 1439, 1457, 1539, 1557, 1576, 1591,
                 1602, 1752],
            ),
            "czworokat": ("Kąty w czworokącie", [1306, 1401, 1481, 1515, 1538, 1616, 1640]),
            "rownoramienny": (
                "Trójkąt równoramienny i równoboczny",
                [1240, 1241, 1257, 1306, 1360, 1401, 1457, 1539, 1576, 1591, 1616],
            ),
            "proste": ("Proste równoległe i prostopadłe", [1257, 1360, 1575, 1615]),
            "przystawanie": ("Przystawanie i symetria", [1240, 1359, 1400, 1576]),
        },
        "dlugosci-i-obwody": {
            "trojkat": (
                "Boki i obwód trójkąta",
                [1237, 1238, 1256, 1273, 1399, 1415, 1537, 1574, 1629, 1759],
            ),
            "czworokat": (
                "Boki i obwód czworokąta",
                [1239, 1255, 1273, 1291, 1323, 1358, 1397, 1398, 1399, 1456, 1499, 1556, 1590,
                 1614, 1635, 1647],
            ),
            "pitagoras": (
                "Twierdzenie Pitagorasa",
                [1237, 1358, 1398, 1399, 1456, 1537, 1614, 1635, 1647],
            ),
            "katy-szczegolne": (
                "Trójkąty o kątach 30°, 45° i 60°",
                [1255, 1256, 1291, 1415, 1624, 1635, 1647],
            ),
            "z-czesci": (
                "Figury dzielone i układane z części",
                [1238, 1239, 1273, 1323, 1397, 1399, 1499, 1556, 1590, 1647],
            ),
        },
        "os-liczbowa": {
            "podzialka": (
                "Odcinek podzielony na równe części",
                [1344, 1418, 1459, 1501, 1592],
            ),
            "ujemne": ("Liczby ujemne", [1326, 1327, 1381, 1578]),
        },
        "pierwiastki": {
            "obliczanie": (
                "Obliczanie pierwiastków",
                [1275, 1363, 1372, 1383, 1471, 1503, 1517, 1559, 1744],
            ),
            "szacowanie": (
                "Szacowanie i porównywanie",
                [1244, 1293, 1382, 1403, 1441, 1460, 1579, 1636],
            ),
            "dzialania": ("Działania na pierwiastkach", [1419, 1606, 1636, 1744]),
            "szescienny": ("Pierwiastek sześcienny", [1363, 1382, 1383, 1559]),
        },
        "pola": {
            "prostokat": (
                "Prostokąt i kwadrat",
                [1245, 1276, 1294, 1309, 1329, 1345, 1404, 1422, 1442, 1485, 1519, 1527, 1561,
                 1580, 1607, 1618, 1641, 1642, 1754, 1755, 1756],
            ),
            "trojkat": (
                "Trójkąt",
                [1245, 1258, 1276, 1277, 1309, 1346, 1421, 1442, 1461, 1484, 1485, 1504, 1518,
                 1519, 1541, 1542, 1560, 1619, 1642, 1753, 1755, 1756],
            ),
            "rownoleglobok": (
                "Równoległobok i romb",
                [1277, 1308, 1345, 1420, 1560, 1562, 1581, 1637],
            ),
            "trapez": ("Trapez", [1258, 1294, 1364, 1387, 1461, 1485, 1542, 1607, 1630, 1648]),
            "pitagoras": (
                "Z twierdzeniem Pitagorasa",
                [1277, 1346, 1387, 1442, 1461, 1485, 1504, 1562, 1630, 1637],
            ),
            "tresc": ("Zadania z treścią", [1294, 1329, 1404, 1422, 1527, 1641, 1648]),
        },
        "wyrazenia": {
            "upraszczanie": (
                "Upraszczanie i mnożenie",
                [1249, 1284, 1379, 1410, 1494, 1584, 1597, 1746],
            ),
            "zapis": ("Zapisywanie wyrażeń", [1316, 1317, 1352, 1385, 1509, 1598, 1622]),
            "wartosc": ("Wartość wyrażenia", [1377, 1379, 1469, 1475]),
            "rysunek": ("Wyrażenia na rysunkach", [1250, 1268, 1431, 1550]),
        },
        "bryly": {
            "szescian": (
                "Sześcian",
                [1232, 1251, 1318, 1334, 1335, 1353, 1390, 1411, 1477, 1510, 1551, 1626, 1645],
            ),
            "prostopadloscian": (
                "Prostopadłościan",
                [1231, 1252, 1302, 1335, 1432, 1495, 1510, 1524, 1530, 1551, 1585, 1586, 1611,
                 1623, 1626],
            ),
            "graniastoslup": (
                "Graniastosłup",
                [1270, 1286, 1319, 1354, 1380, 1451, 1570, 1610, 1625, 1627, 1633, 1760, 1761],
            ),
            "ostroslup": (
                "Ostrosłup",
                [1269, 1285, 1318, 1336, 1391, 1412, 1433, 1476, 1477, 1610, 1625, 1639, 1645],
            ),
            "siatki": ("Siatki", [1231, 1251, 1270, 1302, 1353, 1391, 1411, 1412, 1451, 1627]),
            "objetosc": (
                "Objętość",
                [1302, 1319, 1334, 1335, 1336, 1354, 1412, 1432, 1451, 1477, 1530, 1570, 1585,
                 1611, 1623, 1633, 1645, 1760, 1761],
            ),
            "pole": (
                "Pole powierzchni",
                [1232, 1252, 1270, 1334, 1353, 1380, 1433, 1476, 1495, 1510, 1551, 1586, 1625,
                 1627, 1633, 1760],
            ),
        },
        "rownania-i-zadania-tekstowe": {
            "rownanie": (
                "Zapis i rozwiązanie równania",
                [1280, 1297, 1298, 1349, 1367, 1466, 1548, 1608, 1747],
            ),
            "porownywanie": (
                "O ile i ile razy więcej",
                [1248, 1264, 1281, 1314, 1331, 1368, 1378, 1408, 1426, 1522, 1547, 1548, 1565,
                 1566, 1609, 1621, 1632, 1638, 1643, 1650, 1747, 1748],
            ),
            "pieniadze": (
                "Ceny i pieniądze",
                [1247, 1248, 1264, 1299, 1313, 1408, 1445, 1467, 1548, 1549, 1565, 1621, 1632,
                 1747, 1749],
            ),
            "czesc-calosci": (
                "Część całości",
                [1248, 1281, 1409, 1426, 1466, 1490, 1565, 1608, 1609],
            ),
            "krok-po-kroku": ("Rachunki krok po kroku", [1313, 1374, 1427, 1467, 1474, 1595]),
        },
        "potegi": {
            "ta-sama-podstawa": (
                "Potęgi o tej samej podstawie",
                [1310, 1347, 1373, 1405, 1423, 1463, 1486, 1520, 1582],
            ),
            "zamiana-podstawy": (
                "Zamiana na wspólną podstawę",
                [1295, 1347, 1365, 1376, 1423, 1486, 1505, 1620, 1745],
            ),
            "ten-sam-wykladnik": (
                "Potęga iloczynu i ilorazu",
                [1310, 1330, 1405, 1443, 1563, 1582, 1620],
            ),
            "liczba-10": ("Potęgi liczby 10", [1405, 1443, 1463, 1594, 1620]),
            "obliczanie": ("Obliczanie wartości", [1330, 1462, 1543, 1544, 1582, 1593]),
        },
        "ulamki": {
            "dzialania": (
                "Działania na ułamkach",
                [1265, 1282, 1283, 1300, 1332, 1342, 1369, 1429, 1446, 1447, 1492, 1507, 1567, 1568,
                 1596, 1644],
            ),
            "ujemne": (
                "Liczby ujemne",
                [1266, 1283, 1300, 1332, 1369, 1429, 1446, 1447, 1492, 1507, 1596],
            ),
            "porownywanie": (
                "Porównywanie liczb",
                [1265, 1266, 1282, 1300, 1446, 1447, 1491, 1492, 1567],
            ),
            "tresc": ("Zadania z treścią", [1315, 1333, 1350, 1351, 1370, 1428, 1448, 1468]),
        },
        "podzielnosc": {
            "podzielnosc": (
                "Cechy podzielności",
                [1288, 1320, 1337, 1355, 1375, 1434, 1453, 1512, 1531, 1552],
            ),
            "nww-nwd": ("Wspólne dzielniki i wielokrotności", [1435, 1470, 1511, 1525, 1628]),
            "reszta": ("Dzielenie z resztą", [1287, 1393, 1496, 1751]),
        },
        "czas-predkosc-skala": {
            "predkosc": (
                "Prędkość i droga",
                [1234, 1253, 1271, 1304, 1339, 1356, 1395, 1413, 1436, 1454, 1497, 1526, 1532,
                 1534, 1554, 1571, 1600, 1613, 1634, 1646, 1757],
            ),
            "czas": (
                "Godziny i kalendarz",
                [1234, 1253, 1289, 1338, 1339, 1356, 1394, 1436, 1454, 1478, 1532, 1533, 1553,
                 1600],
            ),
        },
        "procenty-i-ceny": {
            "z-liczby": (
                "Procent danej liczby",
                [1246, 1260, 1311, 1384, 1444, 1487, 1528, 1631, 1750],
            ),
            "jaki-procent": ("Jaki to procent", [1262, 1384, 1406, 1506, 1564, 1649]),
            "z-procentu": ("Liczba z jej procentu", [1261, 1296, 1407, 1464, 1472, 1564]),
            "obnizki": (
                "Obniżki i podwyżki",
                [1260, 1262, 1278, 1296, 1348, 1366, 1424, 1521, 1564],
            ),
            "ceny": (
                "Ceny i zakupy",
                [1246, 1259, 1260, 1278, 1296, 1348, 1366, 1424, 1487, 1521, 1545, 1564],
            ),
        },
        "prawdopodobienstwo": {
            "kule-i-losy": (
                "Kule, losy i karty",
                [1274, 1386, 1440, 1458, 1482, 1500, 1558, 1577, 1617],
            ),
            "liczby": ("Losowanie liczby", [1307, 1388, 1500, 1603, 1762]),
            "zmiana-zawartosci": (
                "Losowanie po dołożeniu lub wyjęciu",
                [1274, 1440, 1458, 1482, 1558],
            ),
        },
        "proporcje": {
            "stosunek": ("Podział w stosunku", [1263, 1312, 1389, 1425, 1489, 1546]),
            "proporcjonalne": (
                "Wielkości proporcjonalne",
                [1263, 1279, 1371, 1465, 1473, 1488, 1529, 1583],
            ),
            "skala": ("Skala i jednostki", [1303, 1321, 1587, 1612, 1758]),
        },
        "diagramy-i-tabele": {
            "slupkowy": (
                "Diagram słupkowy",
                [1235, 1236, 1254, 1290, 1305, 1357, 1414, 1437, 1479, 1588, 1742],
            ),
            "kolowy": ("Diagram kołowy", [1235, 1236, 1272, 1455, 1513, 1535, 1555, 1572]),
            "srednia": ("Średnia z diagramu", [1357, 1414, 1437]),
        },
        "uklad-wspolrzednych": {
            "srodek": ("Środek odcinka", [1243, 1402, 1605]),
            "figury": ("Figury w układzie współrzędnych", [1328, 1343, 1502, 1540]),
            "dlugosci": ("Długości odcinków", [1343, 1362, 1516]),
        },
        "wzory": {
            "przeksztalcanie": ("Przekształcanie wzorów", [1267, 1301, 1430, 1493, 1508, 1523]),
            "wartosc": ("Obliczanie ze wzoru", [1449, 1450, 1523, 1569]),
        },
        "srednia": {
            "szukana-liczba": (
                "Szukanie liczby ze średniej",
                [1340, 1438, 1480, 1514, 1536, 1601],
            ),
            "zmiana": (
                "Średnia po zmianie danych",
                [1322, 1396, 1480, 1536, 1573, 1589, 1743],
            ),
        },
        "liczenie": {
            "zaokraglanie": ("Zaokrąglanie", [1233, 1392, 1599]),
            "suma-cyfr": ("Suma cyfr", [1292, 1361, 1452]),
            "zliczanie": ("Zliczanie", [1242, 1292, 1361, 1392, 1417, 1604]),
        },
    },
}
