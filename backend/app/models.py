from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    SmallInteger,
    Text,
    UniqueConstraint,
    false,
    func,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map = {str: Text, datetime: DateTime(timezone=True)}


class Exam(Base):
    __tablename__ = "exam"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]


class Topic(Base):
    __tablename__ = "topic"
    __table_args__ = (
        UniqueConstraint("exam_id", "code"),
        UniqueConstraint("exam_id", "number"),
        # Potrzebne, żeby zadanie mogło wskazać parę (egzamin, temat) kluczem obcym.
        UniqueConstraint("exam_id", "id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exam.id"))
    code: Mapped[str]
    name: Mapped[str]
    # Stały numer w egzaminie, pierwsza część numeru zadania (np. 3 w „3.12”).
    number: Mapped[int] = mapped_column(SmallInteger)


# Filtr zadań w temacie, np. „Walec” w stereometrii. Uczeń wybiera kilka naraz.
class TopicFilter(Base):
    __tablename__ = "topic_filter"
    __table_args__ = (UniqueConstraint("topic_id", "code"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey("topic.id", ondelete="CASCADE"))
    code: Mapped[str]
    name: Mapped[str]
    # Kolejność przycisków w widoku.
    number: Mapped[int] = mapped_column(SmallInteger)


# Zadanie może należeć do kilku filtrów, np. porównanie stożka z walcem.
class TaskFilter(Base):
    __tablename__ = "task_filter"

    task_id: Mapped[int] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"), primary_key=True)
    filter_id: Mapped[int] = mapped_column(
        ForeignKey("topic_filter.id", ondelete="CASCADE"), primary_key=True
    )


# Karta „Wybrane wzory matematyczne” CKE, jeden wiersz na akapit. Wiersze wpisuje seed z pliku
# formula_card.json.
class FormulaCard(Base):
    __tablename__ = "formula_card"

    page: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    paragraph: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    name: Mapped[str]
    # Opis miejsca na stronie dla ucznia, bo akapity na karcie nie mają numerów.
    place: Mapped[str]
    content: Mapped[str]
    # Kody działów, w których wzór się przydaje.
    topics: Mapped[list[str]] = mapped_column(JSONB)
    # Wzór tylko z zakresu rozszerzonego.
    extended: Mapped[bool]


class SourceKind(Base):
    __tablename__ = "source_kind"
    __table_args__ = (
        UniqueConstraint("exam_id", "code"),
        UniqueConstraint("exam_id", "id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exam.id"))
    code: Mapped[str]
    name: Mapped[str]


class Task(Base):
    __tablename__ = "task"
    __table_args__ = (
        # Temat i rodzaj źródła muszą należeć do tego samego egzaminu co zadanie.
        ForeignKeyConstraint(
            ["exam_id", "topic_id"],
            ["topic.exam_id", "topic.id"],
            name="task_topic_same_exam",
        ),
        ForeignKeyConstraint(
            ["exam_id", "source_kind_id"],
            ["source_kind.exam_id", "source_kind.id"],
            name="task_source_kind_same_exam",
        ),
        # Pusty podpunkt też musi się liczyć, inaczej to samo zadanie weszłoby dwa razy.
        UniqueConstraint(
            "source_kind_id",
            "year",
            "month",
            "formula",
            "number",
            "subnumber",
            name="task_source_unique",
            postgresql_nulls_not_distinct=True,
        ),
        CheckConstraint("month between 1 and 12", name="task_month_valid"),
        CheckConstraint("formula in (2015, 2023)", name="task_formula_valid"),
        CheckConstraint("max_points > 0", name="task_max_points_positive"),
        CheckConstraint(
            "answer_format in "
            "('wielokrotny-wybor', 'prawda-falsz', 'dobieranie', 'dwa-wybory', 'otwarte')",
            name="task_answer_format_valid",
        ),
        CheckConstraint(
            "review_status in ('do-sprawdzenia', 'sprawdzone')",
            name="task_review_status_valid",
        ),
        CheckConstraint(
            "read_method in ('recznie', 'gemini', 'inne-ai')",
            name="task_read_method_valid",
        ),
        CheckConstraint(
            "review_status <> 'sprawdzone' or answer is not null",
            name="task_reviewed_has_answer",
        ),
        CheckConstraint("has_figure = (figures is not null)", name="task_has_figure_matches"),
        CheckConstraint(
            "scoring is null or answer_format = 'otwarte'", name="task_scoring_only_open"
        ),
        CheckConstraint(
            "answer_format = 'otwarte' or "
            "(solutions is null and specific_difficulties is null and dyscalculia is null)",
            name="task_cke_sections_only_open",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exam.id"))
    topic_id: Mapped[int]
    source_kind_id: Mapped[int]

    year: Mapped[int] = mapped_column(SmallInteger)
    month: Mapped[int] = mapped_column(SmallInteger)
    # Rok formuły CKE. Od 2023 w jednym terminie bywają dwa arkusze matury, formuły 2015
    # i 2023, z tymi samymi numerami zadań.
    formula: Mapped[int] = mapped_column(SmallInteger, server_default="2023")
    number: Mapped[int] = mapped_column(SmallInteger)
    subnumber: Mapped[int | None] = mapped_column(SmallInteger)

    content: Mapped[str]
    has_figure: Mapped[bool] = mapped_column(default=False)
    answer_format: Mapped[str]
    # Etykieta z arkusza i jej treść, np. {"A": "$2$", "B": "$3$"}.
    # Bez none_as_null zadanie otwarte dostałoby w bazie JSON-owe null zamiast NULL.
    choices: Mapped[dict[str, str] | None] = mapped_column(JSONB(none_as_null=True))
    # Przy dobieraniu tekst w środku tabeli, między wariantami z literami i z cyframi.
    connector: Mapped[str | None]
    # Format rysunków opisują klasy w figures.py.
    figures: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    answer: Mapped[str | None]
    max_points: Mapped[int] = mapped_column(SmallInteger)
    # Zadanie otwarte: wyniki końcowe dla programu i zasady oceniania CKE dla AI, format w
    # Scoring (import_tasks.py). Uczeń dostaje zadanie otwarte dopiero wtedy, gdy są.
    scoring: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    # Przykładowe rozwiązania CKE dla modelu, lista {"name", "content"}. Uczeń ich nie dostaje.
    solutions: Mapped[list | None] = mapped_column(JSONB(none_as_null=True))
    # Osobno od scoring, żeby do modelu trafiały tylko przy uczniu, którego dotyczą
    # (practice.grading_text).
    specific_difficulties: Mapped[str | None]
    dyscalculia: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))

    review_status: Mapped[str] = mapped_column(default="do-sprawdzenia")
    read_method: Mapped[str]
    read_model: Mapped[str | None]
    ai_content: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
    reviewed_at: Mapped[datetime | None]


# Szablon wariantów zadania: to samo zadanie z innymi liczbami. Oryginał w task zostaje bez zmian.
# Uczniowie dostają warianty tylko z szablonów sprawdzonych przez właściciela. „bez-wariantu” to
# decyzja, że zadanie zostaje w oryginale (np. dowód, w którym każdy wariant to to samo).
class TaskTemplate(Base):
    __tablename__ = "task_template"
    __table_args__ = (
        CheckConstraint(
            "review_status in ('do-sprawdzenia', 'sprawdzone', 'bez-wariantu')",
            name="task_template_review_status_valid",
        ),
        CheckConstraint(
            "read_method in ('recznie', 'gemini', 'inne-ai')", name="task_template_read_method_valid"
        ),
    )

    task_id: Mapped[int] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"), primary_key=True)
    # Format opisuje klasa Template w variants.py.
    body: Mapped[dict] = mapped_column(JSONB)
    # Nieedytowana kopia szablonu od AI, do pomiaru, ile szablonów trzeba było poprawiać.
    ai_body: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    read_method: Mapped[str]
    read_model: Mapped[str | None]
    review_status: Mapped[str] = mapped_column(default="do-sprawdzenia")
    # Wynik ostatniego sprawdzenia losowaniem: czy przeszedł, problemy, liczba wariantów.
    check_result: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
    reviewed_at: Mapped[datetime | None]


# Uwagi właściciela do szablonu z panelu. Osobna tabela, bo publikacja nadpisuje task_template
# danymi z bazy lokalnej, a komentarze wpisane na produkcji mają to przetrwać.
class TemplateComment(Base):
    __tablename__ = "template_comment"

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"), index=True)
    # Liczby wariantu, którego dotyczy uwaga; None to oryginał.
    variant: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    # Uwaga do szablonu jako całości, a nie do jednej wersji zadania.
    whole_template: Mapped[bool] = mapped_column(default=False, server_default="false")
    text: Mapped[str]
    done: Mapped[bool] = mapped_column(default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Account(Base):
    __tablename__ = "account"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Zapisywany małymi literami, więc unikalność nie zależy od wielkości liter.
    email: Mapped[str] = mapped_column(unique=True)
    # Puste w koncie założonym przez Google.
    password_hash: Mapped[str | None]
    # Stały identyfikator konta Google (sub). Adres w koncie Google może się zmienić, ten nie.
    google_id: Mapped[str | None] = mapped_column(unique=True)
    # Dowolna nazwa, którą widać w aplikacji zamiast samego adresu. Może jej nie być.
    name: Mapped[str | None]
    # Puste w kontach założonych, zanim aplikacja miała regulamin.
    terms_accepted_at: Mapped[datetime | None]
    # Role dodatkowe, niezależne od siebie. Nadaje je administrator w panelu.
    is_admin: Mapped[bool] = mapped_column(server_default=false())
    is_tutor: Mapped[bool] = mapped_column(server_default=false())
    # Korepetytor ucznia. Uczeń ma najwyżej jednego, korepetytor wielu uczniów.
    tutor_id: Mapped[int | None] = mapped_column(
        ForeignKey("account.id", ondelete="SET NULL"), index=True
    )
    # Nazwa ucznia nadana przez korepetytora, widoczna tylko u niego. Znika przy odłączeniu.
    nickname: Mapped[str | None]
    # Stały dzień zajęć w tygodniu (0 to poniedziałek), z którego liczy się termin pracy domowej.
    # Ustawia go korepetytor; znika przy odłączeniu.
    lesson_weekday: Mapped[int | None] = mapped_column(SmallInteger)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    # Tak konto widać w panelu i u korepetytora: nazwa z adresem, a bez nazwy sam adres.
    @property
    def label(self) -> str:
        return f"{self.name} ({self.email})" if self.name else self.email


class LoginSession(Base):
    __tablename__ = "login_session"

    # Skrót SHA-256 klucza z ciasteczka. Sam klucz zna tylko przeglądarka użytkownika.
    token_hash: Mapped[str] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("account.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    expires_at: Mapped[datetime]


# Rejestracja hasłem czeka tu na kliknięcie linku z maila. Konto w account powstaje dopiero
# potem, więc nikt nie założy konta na cudzy adres.
class Registration(Base):
    __tablename__ = "registration"

    email: Mapped[str] = mapped_column(primary_key=True)
    password_hash: Mapped[str]
    name: Mapped[str | None]
    token_hash: Mapped[str] = mapped_column(unique=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    expires_at: Mapped[datetime]


# Link z maila do ustawienia hasła: zapomnianego albo nowego w koncie założonym przez Google.
class PasswordLink(Base):
    __tablename__ = "password_link"

    token_hash: Mapped[str] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("account.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    expires_at: Mapped[datetime]


# Kod, który korepetytor daje uczniowi do połączenia kont. Korepetytor ma najwyżej jeden ważny
# kod, więc nowy zastępuje poprzedni. Kod działa raz i przez 24 godziny.
class TutorCode(Base):
    __tablename__ = "tutor_code"

    tutor_id: Mapped[int] = mapped_column(
        ForeignKey("account.id", ondelete="CASCADE"), primary_key=True
    )
    code_hash: Mapped[str] = mapped_column(unique=True)
    expires_at: Mapped[datetime]


# Nieudane logowania i wysłane maile, liczone do limitów prób. Każde zdarzenie ma dwa wiersze:
# z adresem e-mail i z adresem IP.
class Attempt(Base):
    __tablename__ = "attempt"
    __table_args__ = (
        CheckConstraint("kind in ('logowanie', 'mail')", name="attempt_kind_valid"),
        Index("attempt_lookup", "kind", "key", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str]
    key: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


# Ustawienia ucznia w osobnej tabeli, żeby nie mieszać ich z danymi logowania. Wiersz powstaje
# przy pierwszym zapisie, a do tego czasu API zwraca wartości domyślne.
class Profile(Base):
    __tablename__ = "profile"
    __table_args__ = (
        CheckConstraint(
            "exams <@ array['matura-podstawowa', 'matura-rozszerzona', 'e8']"
            " and (not 'e8' = any(exams) or cardinality(exams) = 1)",
            name="profile_exams_valid",
        ),
        CheckConstraint("target_percent between 1 and 100", name="profile_target_percent_valid"),
        CheckConstraint("theme in ('light', 'dark')", name="profile_theme_valid"),
        CheckConstraint("dark_shade in ('grey', 'black', 'navy')", name="profile_dark_shade_valid"),
        CheckConstraint(
            "daily_reviews in ('malo', 'srednio', 'duzo')", name="profile_daily_reviews_valid"
        ),
        CheckConstraint(
            "learning_difficulties in ('brak', 'specyficzne', 'dyskalkulia')",
            name="profile_learning_difficulties_valid",
        ),
    )

    account_id: Mapped[int] = mapped_column(
        ForeignKey("account.id", ondelete="CASCADE"), primary_key=True
    )
    # Kody egzaminów, na które uczeń ma bilet: obie matury albo jedna, albo sam E8. Puste, dopóki
    # uczeń niczego nie wybrał.
    exams: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default="{}")
    exam_year: Mapped[int] = mapped_column(SmallInteger)
    target_percent: Mapped[int | None] = mapped_column(SmallInteger)
    theme: Mapped[str]
    dark_shade: Mapped[str]
    # Ile powtórek może przyjść jednego dnia: mało, średnio albo dużo. Liczby ustala frontend.
    daily_reviews: Mapped[str]
    # Opinia poradni, według której AI ocenia rozwiązania. Rośnie narastająco: dyskalkulia
    # obejmuje też zasady dla specyficznych trudności.
    learning_difficulties: Mapped[str] = mapped_column(default="brak", server_default="brak")
    # „Byle zdać”: mapa matury podstawowej prowadzi najpierw przez najłatwiejsze tematy.
    just_pass: Mapped[bool] = mapped_column(default=False, server_default="false")
    # Tematy, które uczeń już przerabiał, według egzaminu, np. {"matura-podstawowa": ["ciagi"]}.
    # Na E8 są to numery tematów z książki, np. {"e8": ["1.3"]}, zamieniane na stacje w book_e8.py.
    # Zaznacza je korepetytor albo administrator. Dla ucznia są zrobione, a ich zadania wchodzą
    # do powtórek po jednym dziennie z tematu.
    studied_topics: Mapped[dict[str, list[str]]] = mapped_column(JSONB, server_default="{}")


# Każda próba rozwiązania zadania przez ucznia, w każdym trybie. Z tych wierszy liczy się
# postęp na mapie i wykresy w profilu.
class Solution(Base):
    __tablename__ = "solution"
    __table_args__ = (
        CheckConstraint(
            "mode in ('cwiczenie', 'losowe', 'powtorka', 'arkusz')", name="solution_mode_valid"
        ),
        CheckConstraint("seconds >= 0", name="solution_seconds_not_negative"),
        CheckConstraint("points >= 0", name="solution_points_not_negative"),
        CheckConstraint(
            "rating in ('latwy', 'sredni', 'trudny', 'bardzo-trudny')", name="solution_rating_valid"
        ),
        CheckConstraint(
            "student_rating in ('latwy', 'sredni', 'trudny', 'bardzo-trudny')",
            name="solution_student_rating_valid",
        ),
        Index("solution_by_day", "account_id", "created_at"),
        Index("solution_by_task", "account_id", "task_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("account.id", ondelete="CASCADE"))
    task_id: Mapped[int] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"))
    mode: Mapped[str]
    # Zaznaczona odpowiedź w zadaniu zamkniętym, np. "B" albo "PF". Puste przy otwartym.
    answer: Mapped[str | None]
    # Dobrze rozwiązane to pełne punkty zadania. Bez osobnej kolumny, bo korepetytor może
    # później zmienić punkty.
    points: Mapped[int] = mapped_column(SmallInteger)
    # Zadanie otwarte: wpisy ucznia i kto ocenił, np. {"answers": ["-3; 1"], "checked": "program"}.
    # Przy ocenie przez AI dochodzą model i odczyt rozwiązania. Zdjęcia się nie zapisuje.
    open_answer: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    # Liczby wariantu, który uczeń widział, np. {"k": 5, "b": 2}; puste przy oryginale.
    # Z liczb i szablonu wariant składa się od nowa (variants.py).
    variant: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    # Ocena trudności, która trafiła do FSRS; puste, dopóki uczeń jej nie wybierze. Po pomocy AI
    # może być trudniejsza niż ocena ucznia (student_rating); powód jest w ai_request
    # rodzaju ocena-trudnosci.
    rating: Mapped[str | None]
    student_rating: Mapped[str | None]
    # Arkusz, w którym uczeń rozwiązał zadanie, i ile sekund był przy nim, licząc wszystkie
    # powroty do zadania. Puste poza arkuszem.
    sheet_attempt_id: Mapped[int | None] = mapped_column(
        ForeignKey("sheet_attempt.id", ondelete="CASCADE")
    )
    seconds: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


# Arkusz sprawdzający ułożony w panelu z zadań z kilku arkuszy.
class SheetComposition(Base):
    __tablename__ = "sheet_composition"

    id: Mapped[int] = mapped_column(primary_key=True)
    exam: Mapped[str] = mapped_column(ForeignKey("exam.code"))
    title: Mapped[str]
    selection: Mapped[dict] = mapped_column(JSONB)
    editions: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    approved_at: Mapped[datetime | None]
    # Korepetytor, który ułożył arkusz tylko dla swoich uczniów; pusty przy arkuszu dla wszystkich.
    # Bez klucza obcego: po usunięciu konta korepetytora arkusz zostaje w wynikach uczniów i nie
    # może stać się widoczny dla innych.
    tutor_id: Mapped[int | None] = mapped_column(index=True)


# Arkusz CKE albo sprawdzający z liczbami wylosowanymi dla jednego ucznia. Usunięty zostaje
# w bazie, bo oddane podejście potrzebuje jego liczb do klucza.
class SheetVariant(Base):
    __tablename__ = "sheet_variant"

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(
        ForeignKey("account.id", ondelete="CASCADE"), index=True
    )
    exam: Mapped[str] = mapped_column(ForeignKey("exam.code"))
    # Klucz arkusza, z którego jest wariant, np. „maj-2026-5-2023” albo „zestaw-2-dom”.
    sheet_key: Mapped[str]
    # Liczby pod id zadania. Zadania, którego tu nie ma, uczeń dostaje w oryginale.
    params: Mapped[dict[str, dict]] = mapped_column(JSONB)
    # Nazwa nadana przez ucznia; pusta znaczy domyślną, np. „Maj 2026, wariant 1”.
    name: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    deleted_at: Mapped[datetime | None]


# Jedno rozwiązanie całego arkusza z zegarem. Arkusz to zadania z jednego źródła, więc
# podejście zapisuje źródło, a zadania i punkty są w rozwiązaniach z sheet_attempt_id.
class SheetAttempt(Base):
    __tablename__ = "sheet_attempt"
    __table_args__ = (
        CheckConstraint("paused_seconds >= 0", name="sheet_attempt_paused_not_negative"),
        Index("sheet_attempt_by_account", "account_id", "finished_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("account.id", ondelete="CASCADE"))
    exam_id: Mapped[int] = mapped_column(ForeignKey("exam.id"))
    source_kind_id: Mapped[int] = mapped_column(ForeignKey("source_kind.id"))
    year: Mapped[int] = mapped_column(SmallInteger)
    month: Mapped[int] = mapped_column(SmallInteger)
    formula: Mapped[int] = mapped_column(SmallInteger)
    # Czas egzaminu w chwili rozwiązywania, bo stała w kodzie może się kiedyś zmienić.
    minutes: Mapped[int] = mapped_column(SmallInteger)
    started_at: Mapped[datetime]
    # Puste, dopóki uczeń nie odda arkusza, w którym zadania sprawdza się po kolei.
    finished_at: Mapped[datetime | None]
    paused_seconds: Mapped[int]
    # Zadanie bez odpowiedzi nie dostaje rozwiązania, żeby nie liczyło się na mapie jako zrobione
    # i dalej wracało w ćwiczeniach. Jego czas zostaje tutaj, pod id zadania.
    skipped_seconds: Mapped[dict[str, int]] = mapped_column(JSONB, server_default="{}")
    # Ręczne oceny zadań otwartych pod id zadania, np. {"12": {"uczen": 1, "admin": 2}}. Ocena
    # programu albo konduktora zostaje w rozwiązaniu. W wyniku liczy się admin, potem uczeń,
    # potem rozwiązanie; żadna ocena nie nadpisuje innej, żeby dało się je porównać.
    manual_points: Mapped[dict[str, dict[str, int]]] = mapped_column(JSONB, server_default="{}")
    # Zadania, które po oddaniu same trafiły do powtórek jako trudne, z kartą sprzed tej zmiany, np.
    # {"12": {"at": "2026-12-25T20:00:00+00:00", "before": null}}. Z niej cofa się kartę, gdy uczeń
    # sam oceni trudność albo punkty wzrosną do pełnych. Puste w arkuszach sprzed tej funkcji.
    review_cards: Mapped[dict[str, dict] | None] = mapped_column(JSONB(none_as_null=True))
    composition_key: Mapped[str | None] = mapped_column(index=True)
    # Wariant arkusza, który uczeń rozwiązał; pusty przy oryginale.
    sheet_variant_id: Mapped[int | None] = mapped_column(
        ForeignKey("sheet_variant.id", ondelete="CASCADE")
    )
    # Odpowiedzi z arkusza w trakcie: {"saved_at", "answers": [{"task_id", "answer", "answers",
    # "seconds", "points"}]}. Uczeń może je jeszcze zmienić, więc rozwiązaniami stają się dopiero
    # po sprawdzeniu albo oddaniu. Puste points to zadanie bez odpowiedzi.
    draft: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))


# Każde zapytanie ucznia do AI z pełną odpowiedzią modelu: do dziennego limitu i do analizy
# modeli w pracy. Zdjęcia pobiera się na dysk właściciela i czyści z bazy.
class AiRequest(Base):
    __tablename__ = "ai_request"
    __table_args__ = (
        CheckConstraint(
            "kind in ('ocena', 'dopytanie', 'rozwiazanie', 'pytanie', 'ocena-trudnosci')",
            name="ai_request_kind_valid",
        ),
        CheckConstraint(
            "feedback in ('zgadzam-sie', 'nie-zgadzam-sie', 'pomoglo', 'nie-pomoglo')",
            name="ai_request_feedback_valid",
        ),
        Index("ai_request_by_day", "account_id", "created_at"),
        CheckConstraint(
            "(task_id is null) <> (exercise_key is null)", name="ai_request_task_or_exercise"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("account.id", ondelete="CASCADE"))
    # Zapytanie dotyczy zadania z arkusza albo zadania przykładowego z teorii (klucz jak
    # w TheoryAnswer), nigdy obu naraz.
    task_id: Mapped[int | None] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"))
    exercise_key: Mapped[str | None]
    # Rozwiązanie, którego dotyczy zapytanie: z punktami od AI przy ocenie, a przy pytaniach
    # i pokazanym rozwiązaniu to, przy którym uczeń ocenił trudność. Puste, dopóki go nie ma.
    solution_id: Mapped[int | None] = mapped_column(ForeignKey("solution.id", ondelete="SET NULL"))
    kind: Mapped[str]
    image: Mapped[bytes | None]
    image_type: Mapped[str | None]
    # Tekst od ucznia: rozwiązanie opisane na czacie, z pytaniami Konduktora, albo pytanie
    # w „Dopytaj się”.
    text: Mapped[str | None]
    # Odpowiedź modelu bez zmian: JSON oceny albo tekst rozwiązania czy odpowiedzi.
    reply: Mapped[str]
    model: Mapped[str]
    failed_models: Mapped[list] = mapped_column(JSONB)
    prompt_version: Mapped[int] = mapped_column(SmallInteger)
    input_tokens: Mapped[int]
    output_tokens: Mapped[int]
    cost: Mapped[float | None]
    seconds: Mapped[float]
    # Reakcja ucznia: zgoda z oceną albo czy rozwiązanie i odpowiedź pomogły.
    feedback: Mapped[str | None]
    feedback_comment: Mapped[str | None]
    # Punkty od korepetytora za to samo rozwiązanie, do porównania z oceną AI.
    tutor_points: Mapped[int | None] = mapped_column(SmallInteger)
    # Nazwa pliku na dysku właściciela, gdy zdjęcie zostało już pobrane i usunięte z bazy.
    image_file: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


# Karta powtórek FSRS: kiedy zadanie ma wrócić do ucznia. Warianty zadania to ta sama karta.
# Powstaje przy pierwszej ocenie trudności, a każda kolejna ocena, w każdym trybie, ją zmienia.
class ReviewCard(Base):
    __tablename__ = "review_card"
    __table_args__ = (
        CheckConstraint(
            "state in ('nauka', 'powtorka', 'ponowna-nauka')", name="review_card_state_valid"
        ),
        Index("review_card_due", "account_id", "due"),
    )

    account_id: Mapped[int] = mapped_column(
        ForeignKey("account.id", ondelete="CASCADE"), primary_key=True
    )
    task_id: Mapped[int] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"), primary_key=True)
    # Pola karty z biblioteki fsrs, zapisane bez zmian, żeby dało się ją odtworzyć.
    state: Mapped[str]
    step: Mapped[int | None] = mapped_column(SmallInteger)
    stability: Mapped[float | None]
    difficulty: Mapped[float | None]
    due: Mapped[datetime]
    last_review: Mapped[datetime | None]


# Ocena jednej wizytówki z ankiety. Urządzenie rozpoznajemy po losowym identyfikatorze zapisanym
# w przeglądarce: jedno urządzenie ma jedną ocenę na stronę, a kolejna ją zastępuje.
class SurveyAnswer(Base):
    __tablename__ = "survey_answer"
    __table_args__ = (
        UniqueConstraint("device_id", "page"),
        CheckConstraint("looks between 1 and 10", name="survey_answer_looks_valid"),
        CheckConstraint("quality between 1 and 5", name="survey_answer_quality_valid"),
        CheckConstraint("trust between 1 and 5", name="survey_answer_trust_valid"),
        CheckConstraint("buying between 1 and 5", name="survey_answer_buying_valid"),
        CheckConstraint(
            "device in ('telefon', 'tablet', 'komputer')", name="survey_answer_device_valid"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[str]
    # Litera wariantu wizytówki.
    page: Mapped[str]
    # Wygląd w skali 1–10. Pozostałe pytania od 1 (zdecydowanie nie) do 5 (zdecydowanie tak).
    looks: Mapped[int] = mapped_column(SmallInteger)
    # Puste w ocenach z pierwszej wersji ankiety, która miała o jedno pytanie mniej.
    quality: Mapped[int | None] = mapped_column(SmallInteger)
    trust: Mapped[int | None] = mapped_column(SmallInteger)
    buying: Mapped[int] = mapped_column(SmallInteger)
    comment: Mapped[str | None]
    # Jaką część strony oceniający przewinął, w procentach, i ile sekund na niej spędził.
    scrolled: Mapped[int] = mapped_column(SmallInteger)
    seconds: Mapped[int]
    device: Mapped[str]
    # Reszta danych z przeglądarki: model, system, ekran, kolejność oglądania.
    details: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now())


# Najlepsze wizytówki według jednego urządzenia, od pierwszego miejsca.
class SurveyPodium(Base):
    __tablename__ = "survey_podium"

    device_id: Mapped[str] = mapped_column(primary_key=True)
    pages: Mapped[list] = mapped_column(JSONB)
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now())


# Każde sprawdzenie wyniku zadania przykładowego z teorii. Zadania przykładowe leżą w plikach
# notatek (theory.py), a nie w task, więc wskazuje je klucz: egzamin/temat/notatka/numer.
# Nie trafiają do powtórek ani do postępu na mapie.
class TheoryAnswer(Base):
    __tablename__ = "theory_answer"
    __table_args__ = (Index("theory_answer_by_account", "account_id", "exercise_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("account.id", ondelete="CASCADE"))
    exercise_key: Mapped[str]
    answer: Mapped[str]
    correct: Mapped[bool]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


# Kiedy ktoś korzystał z aplikacji: jeden wiersz na każde 10 minut, w których przyszło od niego
# jakieś zapytanie. Z sąsiednich wierszy activity.py składa wizyty „od-do”.
class Visit(Base):
    __tablename__ = "visit"

    account_id: Mapped[int] = mapped_column(
        ForeignKey("account.id", ondelete="CASCADE"), primary_key=True
    )
    slot: Mapped[datetime] = mapped_column(primary_key=True)


# Praca domowa zadana przez korepetytora: jedna rzecz z aplikacji w jednym wierszu. Czy jest
# zrobiona, liczy homework.py z odpowiedzi ucznia.
class Homework(Base):
    __tablename__ = "homework"
    __table_args__ = (
        CheckConstraint(
            "kind in ('notatka', 'temat', 'zadania', 'arkusz')", name="homework_kind_valid"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(
        ForeignKey("account.id", ondelete="CASCADE"), index=True
    )
    # Kto zadał; następny korepetytor ucznia nie widzi tej pracy.
    tutor_id: Mapped[int] = mapped_column(ForeignKey("account.id", ondelete="CASCADE"))
    exam: Mapped[str] = mapped_column(ForeignKey("exam.code"))
    kind: Mapped[str]
    # Notatka: "temat/nazwa", temat i zadania: kod tematu, arkusz: klucz arkusza.
    item_key: Mapped[str]
    # Ile dowolnych zadań z tematu zrobić, tylko przy rodzaju „temat”; puste to cały temat.
    task_count: Mapped[int | None] = mapped_column(SmallInteger)
    # Id wybranych zadań, tylko przy rodzaju „zadania”.
    task_ids: Mapped[list[int]] = mapped_column(JSONB, server_default="[]")
    message: Mapped[str | None]
    # Ostatni dzień na zrobienie pracy; zaległa jest dopiero od następnego.
    due_at: Mapped[date | None]
    # Puste, dopóki uczeń nie otworzy listy prac; do tego czasu w menu świeci kropka.
    seen_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


# Notatka dla korepetytora z rozmów ucznia z Konduktorem (briefs.py). Należy do ucznia i widzi ją
# tylko jego obecny korepetytor.
class Brief(Base):
    __tablename__ = "brief"

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(
        ForeignKey("account.id", ondelete="CASCADE"), index=True
    )
    # Ostatnie pytanie ucznia objęte briefem; następny brief zaczyna się od kolejnego. Bez klucza
    # obcego, bo to tylko granica i ma zostać po usunięciu pytania.
    last_request_id: Mapped[int]
    talks: Mapped[int] = mapped_column(SmallInteger)
    # Odpowiedź modelu: can, needs_work i next_step.
    content: Mapped[dict] = mapped_column(JSONB)
    model: Mapped[str]
    cost: Mapped[float | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


# Ustawienia cotygodniowego maila (weekly.py). Wiersz powstaje dopiero przy pierwszej zmianie;
# bez niego mail przychodzi w niedzielę na adres konta.
class WeeklyMail(Base):
    __tablename__ = "weekly_mail"

    account_id: Mapped[int] = mapped_column(
        ForeignKey("account.id", ondelete="CASCADE"), primary_key=True
    )
    enabled: Mapped[bool] = mapped_column(server_default=true())
    # 0 to poniedziałek, 6 niedziela.
    weekday: Mapped[int] = mapped_column(SmallInteger, server_default="6")
    # Potwierdzony inny adres, np. rodzica; puste oznacza adres konta.
    email: Mapped[str | None]
    # Adres, który czeka na potwierdzenie linkiem z maila. Do tego czasu nic się nie zmienia.
    new_email: Mapped[str | None]
    confirm_hash: Mapped[str | None] = mapped_column(unique=True)
    confirm_expires_at: Mapped[datetime | None]


# Podsumowanie siedmiu dni nauki. Stronę otwiera klucz z maila, w bazie leży tylko jego skrót.
class WeeklyReport(Base):
    __tablename__ = "weekly_report"
    # Dwa serwery działające naraz podczas wdrożenia nie wyślą tego samego tygodnia dwa razy.
    __table_args__ = (
        Index(
            "weekly_report_one_per_week",
            "account_id",
            "last_day",
            unique=True,
            postgresql_where=text("NOT trial"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("account.id", ondelete="CASCADE"))
    last_day: Mapped[date]
    # Próba wysłana z panelu do administratora. Nie liczy się jako wysłany tydzień.
    trial: Mapped[bool] = mapped_column(server_default=false())
    key_hash: Mapped[str] = mapped_column(unique=True)
    # Liczby z tego tygodnia (collect w weekly.py), zapisane na stałe, żeby stary link nie
    # pokazywał nowszych danych.
    numbers: Mapped[dict] = mapped_column(JSONB)
    # Opis dla rodzica: summary i tip.
    description: Mapped[dict] = mapped_column(JSONB)
    # Puste, gdy opis powstał bez modelu.
    model: Mapped[str | None]
    cost: Mapped[float | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    @property
    def view(self) -> dict:
        return {
            "last_day": self.last_day.isoformat(),
            "trial": self.trial,
            **self.numbers,
            **self.description,
        }
