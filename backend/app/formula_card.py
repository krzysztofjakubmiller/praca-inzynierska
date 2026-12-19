# Karta „Wybrane wzory matematyczne na egzamin maturalny z matematyki” (CKE, 34 strony):
# https://bip.cke.gov.pl/attachments/download/9944
# Miejsca spisane ręcznie z karty, bo model sam z siebie zmyśla numery stron. Klucz to kod tematu.
FORMULA_CARD = {
    "logarytmy": r"""Dział „3. Logarytmy” zaczyna się na stronie 5, trochę poniżej środka, i kończy na górze strony 6. Wzory są w fioletowych ramkach.
- Definicja: $\log_a b = c$ wtedy i tylko wtedy, gdy $a^c = b$. Strona 5, pierwsza ramka pod tytułem działu.
- $a^{\log_a b} = b$. Strona 5, mała ramka pod definicją.
- Logarytm iloczynu: $\log_a (x \cdot y) = \log_a x + \log_a y$. Strona 5, ostatnia ramka na dole strony, pierwszy wiersz, wzór po lewej.
- Logarytm potęgi: $\log_a x^r = r \cdot \log_a x$. Strona 5, ostatnia ramka na dole strony, pierwszy wiersz, wzór po prawej.
- Logarytm ilorazu: $\log_a \left(\frac{x}{y}\right) = \log_a x - \log_a y$. Strona 5, ostatnia ramka na dole strony, drugi wiersz.
- Zamiana podstawy: $\log_b c = \frac{\log_a c}{\log_a b}$. Strona 6, pierwsza ramka na górze.
- $\log_a b = \frac{1}{\log_b a}$. Strona 6, druga ramka od góry.
- Zapis $\log x$ bez podstawy oznacza $\log_{10} x$. Strona 6, jedno zdanie pod drugą ramką.
Wzory na potęgi, też z ułamkowym i ujemnym wykładnikiem, są na stronie 5 nad działem o logarytmach.""",
}

CARD_INSTRUCTIONS = """Karta „Wybrane wzory matematyczne”, którą uczeń ma na maturze. Gdy w podpowiedzi potrzebny jest wzór z tej listy, powiedz, na której stronie i w którym miejscu strony go znaleźć, i zachęć ucznia, żeby go tam odszukał, zamiast od razu go przepisywać. Gdy uczeń nie może znaleźć wzoru albo o niego prosi, podaj go. O tym samym miejscu nie przypominaj w każdej odpowiedzi. Podawaj tylko strony i miejsca z tej listy; gdy wzoru na niej nie ma, odeślij ucznia do spisu treści na stronie 3. Nie wspominaj o samej liście."""


def formula_card(topic: str) -> str:
    if topic not in FORMULA_CARD:
        return ""
    return f"\n\n{CARD_INSTRUCTIONS}\n{FORMULA_CARD[topic]}"
