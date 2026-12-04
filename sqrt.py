from datetime import datetime, timedelta
import csv
from functools import singledispatch
import io
import math
import os
import random
import sqlite3
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Union

try:
    from PIL import Image, ImageDraw, ImageFile, ImageTk
    ImageFile.LOAD_TRUNCATED_IMAGES = True
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import matplotlib.pyplot as plt
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False



USD_RATE = 45.59



CLIENT_AVATAR_FILES = [
    "b5df7b1a1055b68b27c4933630199bd5.jpg",
    "images.jpg",
    "images1.jpg"
]
AVATAR_CACHE = {}
COVER_CACHE = {}

GENRE_COVER_FILES = {
    "Драма": "cover_drama",
    "Повість": "cover_povist",
    "Історична повість": "cover_povist",
    "Пригоди": "cover_prigodi",
    "Роман": "cover_roman",
}

GENRE_COLORS = {
    "Роман": "#1B365D",
    "Пригоди": "#2E5A44",
    "Повість": "#5C3A21",
    "Історична повість": "#5C3A21",
    "Драма": "#6B1D2F",
    "Поезія": "#4A2E5D",
    "Фантастика": "#0F4C81",
    "Детектив": "#2C3E50",
}


def _find_local_file(base_or_full_name: str) -> str | None:
    if not base_or_full_name:
        return None
    script_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
    search_dirs = [script_dir, os.getcwd(), ""]
    extensions = ["", ".jpg", ".png", ".jpeg", ".webp"]

    for d in search_dirs:
        for ext in extensions:
            candidate = os.path.join(d, base_or_full_name + ext) if d else (base_or_full_name + ext)
            if os.path.isfile(candidate):
                return candidate
    return None


def load_avatar_image(filename: str, size=(60, 60), blob_bytes: bytes = None):
    if not HAS_PIL:
        return None

    if blob_bytes:
        try:
            stream = io.BytesIO(blob_bytes)
            img = Image.open(stream).convert("RGB")
            img = img.resize(size, Image.Resampling.LANCZOS)
            return ImageTk.PhotoImage(img)
        except Exception:
            pass

    full_path = _find_local_file(filename)
    if not full_path:
        return None

    cache_key = f"{full_path}_{size[0]}x{size[1]}"
    if cache_key in AVATAR_CACHE:
        return AVATAR_CACHE[cache_key]

    try:
        with open(full_path, "rb") as f:
            img_bytes = f.read()
        stream = io.BytesIO(img_bytes)
        img = Image.open(stream).convert("RGB")
        img = img.resize(size, Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        AVATAR_CACHE[cache_key] = photo
        return photo
    except Exception:
        return None


def get_genre_cover_image(genre: str, width=220, height=440):
    if not HAS_PIL:
        return None

    base_name = GENRE_COVER_FILES.get(genre)
    if base_name:
        found_path = _find_local_file(base_name)
        if found_path:
            cache_key = f"{found_path}_{width}x{height}"
            if cache_key in COVER_CACHE:
                return COVER_CACHE[cache_key]
            try:
                img = Image.open(found_path).convert("RGB")
                img = img.resize((width, height), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                COVER_CACHE[cache_key] = photo
                return photo
            except Exception:
                pass
    color = GENRE_COLORS.get(genre, "#154332")
    img = Image.new("RGB", (width, height), color=color)
    draw = ImageDraw.Draw(img)

    draw.rectangle([10, 10, width - 10, height - 10], outline="#E2E8F0", width=3)
    draw.rectangle([15, 15, width - 15, height - 15], outline="#E2E8F0", width=1)
    draw.text((width // 2, height // 2 - 20), "КНИЖКОВА ОБКЛАДИНКА", fill="#FFFFFF", anchor="mm")
    draw.text((width // 2, height // 2 + 10), f"Жанр: {genre}", fill="#CBD5E0", anchor="mm")
    if base_name:
        draw.text((width // 2, height - 35), f"[{base_name}.jpg]", fill="#94A3B8", anchor="mm")

    return ImageTk.PhotoImage(img)
@singledispatch
def process_library_item(data):
    raise TypeError(f"[Помилка]: Непідтримуваний тип запиту: {type(data).__name__}")


@process_library_item.register(int)
def _(data: int) -> str:
    return f"[Режим ID (int)]: Знайдено об'єкт з номенклатурним номером #{data}."


@process_library_item.register(str)
def _(data: str) -> str:
    clean_str = data.strip()
    return f"[Текстовий режим (str)]: Пошук за фільтром '{clean_str.upper()}', довжина запиту: {len(clean_str)} симв."


@process_library_item.register(list)
def _(data: list) -> str:
    if not data:
        return "[Пакетний режим (list)]: Переданий список порожній!"
    return f"[Пакетний режим (list)]: Пакетна обробка {len(data)} елементів у системі: {data}"


def calculate_library_fee(*args: Union[int, float]) -> float:
    if len(args) == 0:
        raise ValueError("Необхідно передати хоча б один параметр розрахунку!")
    for arg in args:
        if not isinstance(arg, (int, float)):
            raise TypeError(f"Параметр '{arg}' має бути числом!")
        if arg < 0:
            raise ValueError(f"Значення '{arg}' не може бути від'ємним!")

    if len(args) == 1:
        return args[0] * 100.0
    elif len(args) == 2:
        return args[0] * args[1]
    elif len(args) == 3:
        base_fine = args[0] * args[1]
        return base_fine + (base_fine * args[2])
    else:
        raise ValueError("Підтримується від 1 до 3 параметрів включно.")
def parse_user_input(text: str):
    text = text.strip()
    if "," in text:
        return [item.strip() for item in text.split(",") if item.strip()]
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        pass
    return text
class Building:
    def __init__(self, address: str, floors: int, area: float):
        self.address = address
        self.floors = floors
        self.area = area

    def get_info(self) -> str:
        return f"[Будинок] Адреса: {self.address} | Поверхів: {self.floors} | Площа: {self.area} м²"


class AcademicBuilding(Building):
    def __init__(self, address: str, floors: int, area: float, corpus_num: int, faculty: str, halls_count: int):
        super().__init__(address, floors, area)
        self.corpus_num = corpus_num
        self.faculty = faculty
        self.halls_count = halls_count

    def get_info(self) -> str:
        return (
            f"[Навчальний корпус №{self.corpus_num}] {self.address} | "
            f"Факультет: {self.faculty} | Поверхів: {self.floors} | "
            f"Площа: {self.area} м² | Читальних залів: {self.halls_count}"
        )


class DigitalDevice:
    def __init__(self, brand: str, model: str, serial_number: str):
        self.brand = brand
        self.model = model
        self.serial_number = serial_number

    def get_info(self) -> str:
        return f"[Цифровий пристрій] {self.brand} {self.model} (S/N: {self.serial_number})"


class MobilePhone(DigitalDevice):
    def __init__(self, brand: str, model: str, serial_number: str, os_name: str, phone_number: str):
        super().__init__(brand, model, serial_number)
        self.os_name = os_name
        self.phone_number = phone_number

    def get_info(self) -> str:
        return (
            f"[Мобільний телефон] {self.brand} {self.model} ({self.os_name}) | "
            f"Тел.: {self.phone_number} | S/N: {self.serial_number}"
        )
class Book:
    def __init__(self, book_id: int, title: str, author: str, year: int, genre: str = "Роман",
                 annotation: str = "", is_available: bool = True, price: int = 0, daily_fine: float = 100.0):
        self.book_id = int(book_id)
        self.title = title
        self.author = author
        self.year = int(year)
        self.genre = genre
        self.annotation = annotation or f"Видання '{title}' автора {author}."
        self.is_available = bool(is_available)
        self.price = int(price)
        self.daily_fine = float(daily_fine)


class Reader:
    def __init__(self, reader_id: int, name: str, phone: str, email: str = "",
                 is_blocked: bool = False, avatar_file: str = None,
                 birth_date: str = "01.01.2004", photo_blob: bytes = None, password: str = "1234"):
        self.reader_id = int(reader_id)
        self.name = name
        self.phone = phone
        self.email = email or f"{name.lower().replace(' ', '.')}@example.com"
        self.is_blocked = bool(is_blocked)
        self.avatar_file = avatar_file or CLIENT_AVATAR_FILES[(self.reader_id - 1) % len(CLIENT_AVATAR_FILES)]
        self.birth_date = birth_date
        self.photo_blob = photo_blob
        self.password = password or "1234"


class BorrowRecord:
    def __init__(self, record_id: int, book: Book, reader: Reader,
                 issue_date: datetime = None, due_date: datetime = None,
                 is_returned: bool = False, fine_paid: bool = False,
                 return_date: str = "", copies_count: int = 1):
        self.record_id = int(record_id)
        self.book = book
        self.reader = reader
        self.issue_date = issue_date or datetime.now()
        self.due_date = due_date or (self.issue_date + timedelta(days=14))
        self.is_returned = bool(is_returned)
        self.fine_paid = bool(fine_paid)
        self.return_date = return_date
        self.copies_count = int(copies_count)

    def get_overdue_days(self) -> int:
        now = datetime.now()
        if now > self.due_date:
            return (now - self.due_date).days
        return 0

    def calculate_fine(self) -> int:
        if self.fine_paid:
            return 0
        return int(self.get_overdue_days() * self.book.daily_fine)

class LibraryDataModule:
    def __init__(self, db_path: str = "library_system.db"):
        self.conn = sqlite3.connect(db_path)
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self._init_schema()

    def _init_schema(self):
        cur = self.conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS Books (
                book_id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                year INTEGER NOT NULL,
                genre TEXT NOT NULL,
                annotation TEXT,
                is_available INTEGER DEFAULT 1,
                price INTEGER DEFAULT 0,
                daily_fine REAL DEFAULT 100.0
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS Readers (
                reader_id INTEGER PRIMARY KEY,
                full_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                email TEXT,
                birth_date TEXT,
                is_blocked INTEGER DEFAULT 0,
                avatar_file TEXT,
                photo_blob BLOB,
                password TEXT DEFAULT '1234'
            )
        """)
        cols = [row[1] for row in cur.execute("PRAGMA table_info(Readers)").fetchall()]
        if "password" not in cols:
            cur.execute("ALTER TABLE Readers ADD COLUMN password TEXT DEFAULT '1234'")

        cur.execute("""
            CREATE TABLE IF NOT EXISTS Loans (
                loan_id INTEGER PRIMARY KEY,
                book_id INTEGER NOT NULL,
                reader_id INTEGER NOT NULL,
                issue_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                copies_count INTEGER DEFAULT 1,
                return_date TEXT DEFAULT '',
                is_returned INTEGER DEFAULT 0,
                fine_paid INTEGER DEFAULT 0,
                FOREIGN KEY (book_id) REFERENCES Books(book_id) ON DELETE CASCADE,
                FOREIGN KEY (reader_id) REFERENCES Readers(reader_id) ON DELETE CASCADE
            )
        """)
        self.conn.commit()

    def is_empty(self) -> bool:
        cur = self.conn.cursor()
        cur.execute("SELECT COUNT(*) FROM Books")
        return cur.fetchone()[0] == 0

    def save_book(self, b: Book):
        self.conn.execute("""
            INSERT OR REPLACE INTO Books
            (book_id, title, author, year, genre, annotation, is_available, price, daily_fine)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (b.book_id, b.title, b.author, b.year, b.genre, b.annotation, int(b.is_available), b.price, b.daily_fine))
        self.conn.commit()

    def delete_book(self, book_id: int):
        self.conn.execute("DELETE FROM Books WHERE book_id = ?", (int(book_id),))
        self.conn.commit()

    def save_reader(self, r: Reader):
        self.conn.execute("""
            INSERT OR REPLACE INTO Readers
            (reader_id, full_name, phone, email, birth_date, is_blocked, avatar_file, photo_blob, password)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (r.reader_id, r.name, r.phone, r.email, r.birth_date, int(r.is_blocked), r.avatar_file, r.photo_blob, r.password))
        self.conn.commit()

    def update_reader_photo_blob(self, reader_id: int, blob_bytes: bytes):
        self.conn.execute("UPDATE Readers SET photo_blob = ? WHERE reader_id = ?", (blob_bytes, int(reader_id)))
        self.conn.commit()

    def save_loan(self, rec: BorrowRecord):
        self.conn.execute("""
            INSERT OR REPLACE INTO Loans
            (loan_id, book_id, reader_id, issue_date, due_date, copies_count, return_date, is_returned, fine_paid)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            rec.record_id,
            rec.book.book_id,
            rec.reader.reader_id,
            rec.issue_date.strftime("%Y-%m-%d %H:%M:%S"),
            rec.due_date.strftime("%Y-%m-%d %H:%M:%S"),
            rec.copies_count,
            rec.return_date,
            int(rec.is_returned),
            int(rec.fine_paid),
        ))
        self.conn.commit()

    def load_books(self) -> list[Book]:
        rows = self.conn.execute(
            "SELECT book_id, title, author, year, genre, annotation, is_available, price, daily_fine FROM Books ORDER BY genre, title"
        ).fetchall()
        return [
            Book(r[0], r[1], r[2], r[3], r[4], r[5], bool(r[6]), r[7], r[8])
            for r in rows
        ]

    def load_readers(self) -> list[Reader]:
        rows = self.conn.execute(
            "SELECT reader_id, full_name, phone, email, birth_date, is_blocked, avatar_file, photo_blob, password FROM Readers ORDER BY reader_id"
        ).fetchall()
        return [
            Reader(r[0], r[1], r[2], r[3], bool(r[5]), r[6], r[4] or "01.01.2004", r[7], r[8] or "1234")
            for r in rows
        ]

    def load_loans(self, books_map: dict[int, Book], readers_map: dict[int, Reader]) -> list[BorrowRecord]:
        rows = self.conn.execute("""
            SELECT loan_id, book_id, reader_id, issue_date, due_date, copies_count, return_date, is_returned, fine_paid
            FROM Loans ORDER BY loan_id
        """).fetchall()
        records = []
        for r in rows:
            b = books_map.get(r[1])
            rd = readers_map.get(r[2])
            if b and rd:
                iss = datetime.strptime(r[3], "%Y-%m-%d %H:%M:%S")
                due = datetime.strptime(r[4], "%Y-%m-%d %H:%M:%S")
                records.append(BorrowRecord(r[0], b, rd, iss, due, bool(r[7]), bool(r[8]), r[6] or "", r[5]))
        return records

    def get_loans_lookup_rows(self) -> list[tuple]:
        query = """
            SELECT
                L.loan_id,
                B.title,
                R.full_name,
                substr(L.issue_date, 1, 10),
                substr(L.due_date, 1, 10),
                L.copies_count,
                CASE WHEN L.return_date = '' THEN '—' ELSE L.return_date END,
                CASE WHEN L.is_returned = 1 THEN 'Повернено ✅' ELSE 'На руках 📖' END
            FROM Loans L
            INNER JOIN Books B ON L.book_id = B.book_id
            INNER JOIN Readers R ON L.reader_id = R.reader_id
            ORDER BY L.loan_id DESC
        """
        return self.conn.execute(query).fetchall()

class Library:
    def __init__(self, name: str, db_module: LibraryDataModule):
        self.name = name
        self.dm = db_module
        self._books: list[Book] = []
        self._readers: list[Reader] = []
        self._records: list[BorrowRecord] = []
        self._record_counter = 1
        self.wallet_balance = 1000.0
        self.currency = "UAH"
        self.payment_history = []

        self.buildings: list[Building] = [
            Building("вул. Володимирська, 62 (Головне книгосховище)", 3, 1450.0),
            AcademicBuilding("просп. Берестейський, 37", 5, 4200.0, 1, "ФІОТ", 4),
            AcademicBuilding("вул. Політехнічна, 14", 4, 2850.0, 18, "ФПМ", 2),
        ]
        self.devices: list[DigitalDevice] = [
            DigitalDevice("Zebra", "DS2208 Barcode Scanner", "ZBR-10492"),
            MobilePhone("Samsung", "Galaxy A55", "SM-88321", "Android 15", "+380671234567"),
            MobilePhone("Apple", "iPhone 15", "APL-55019", "iOS 18", "+380509876543"),
        ]

        self.shop_catalog = [
            Book(901, "Дюна", "Френк Герберт", 1965, "Пригоди", "Масштабна науково-фантастична епопея про пустельну планету Арракіс, боротьбу великих домів за найцінніший ресурс Всесвіту — прянощі меланж — та становлення молодого Пола Атріда.", price=300),
            Book(902, "1984", "Джордж Орвелл", 1949, "Роман", "Класична антиутопія про тоталітарну державу Океанію, де кожен крок і думка громадян контролюються Старшим Братом, а головний герой Вінстон Сміт намагається зберегти право на власну пам'ять і почуття.", price=250),
            Book(903, "Шерлок Холмс", "Артур Конан Дойл", 1892, "Пригоди", "Збірка класичних детективних розслідувань геніального лондонського сищика Шерлока Холмса та його вірного друга доктора Ватсона, побудованих на дедуктивному методі.", price=200),
            Book(904, "Володар Перснів", "Дж. Р. Р. Толкін", 1954, "Пригоди", "Епічне фентезі про подорож гобіта Фродо Торбина та Братства Персня крізь Середзем'я до Вогняної гори Мордору, щоб знищити Єдиний Перстень Темного Володаря Саурона.", price=400),
            Book(905, "Маленький принц", "Антуан де Сент-Екзюпері", 1943, "Повість", "Філософська казка-повість про зустріч пілота в пустелі Сахара з хлопчиком із далекого астероїда Б-612, яка нагадує дорослим про відповідальність, дружбу та справжні життєві цінності.", price=150),
            Book(906, "Алхімік", "Пауло Коельйо", 1988, "Роман", "Притчевий роман про андалузького пастуха Сантьяго, який вирушає до єгипетських пірамід у пошуках скарбів і відкриває головний закон Всесвіту — слідувати Своєму Шляху.", price=220),
            Book(907, "Гра престолів", "Джордж Р. Р. Мартін", 1996, "Пригоди", "Перша книга циклу 'Пісня льоду й полум'я' про запеклу боротьбу за Залізний Трон Семи Королівств Вестеросу на тлі наближення суворої зими та прадавньої загрози з-за Стіни.", price=350),
            Book(908, "Убити пересмішника", "Харпер Лі", 1960, "Драма", "Глибока психологічна драма про дорослішання дітей на американському Півдні та мужність адвоката Аттікуса Фінча, який захищає невинну людину попри расові упередження суспільства.", price=280),
            Book(909, "Гаррі Поттер і філософський камінь", "Дж. К. Роулінг", 1997, "Пригоди", "Початок пригод юного чарівника Гаррі Поттера у школі магії Гоґвортс, де разом із новими друзями він розгадує таємницю філософського каменя.", price=320),
            Book(910, "Три товариші", "Еріх Марія Ремарк", 1936, "Драма", "Пронизливий роман про міцну фронтову дружбу трьох молодих чоловіків у післявоєнній Німеччині та трагічне кохання Роберта Локампа і Патріції Гольман.", price=270),
        ]

    def sync_from_db(self):
        self._books = self.dm.load_books()
        self._readers = self.dm.load_readers()
        b_map = {b.book_id: b for b in self._books}
        r_map = {r.reader_id: r for r in self._readers}
        self._records = self.dm.load_loans(b_map, r_map)
        self._record_counter = max([r.record_id for r in self._records] or [0]) + 1

    def add_book(self, book: Book):
        self._books.append(book)
        self.dm.save_book(book)

    def remove_book(self, book: Book):
        self._books.remove(book)
        self.dm.delete_book(book.book_id)

    def register_reader(self, reader: Reader):
        self._readers.append(reader)
        self.dm.save_reader(reader)

    def cycle_reader_avatar(self, reader_id: int) -> tuple[bool, str]:
        r = next((x for x in self._readers if x.reader_id == int(reader_id)), None)
        if not r:
            return False, "Читача не знайдено."

        r.photo_blob = None
        if r.avatar_file in CLIENT_AVATAR_FILES:
            next_idx = (CLIENT_AVATAR_FILES.index(r.avatar_file) + 1) % len(CLIENT_AVATAR_FILES)
        else:
            next_idx = 0

        r.avatar_file = CLIENT_AVATAR_FILES[next_idx]
        self.dm.save_reader(r)
        return True, f"Фото змінено на: {r.avatar_file}"

    def calculate_statistics(self) -> dict:
        total = len(self._books)
        avail = sum(1 for b in self._books if b.is_available)
        overdue = sum(1 for r in self._records if r.calculate_fine() > 0 and not r.is_returned)
        return {
            "total_books": total,
            "available_books": avail,
            "issued_books": total - avail,
            "overdue_books": overdue,
        }

    def get_polymorphic_infrastructure_report(self) -> str:
        lines = ["=== ФІЛІЇ ТА НАВЧАЛЬНІ КОРПУСИ БІБЛІОТЕКИ ==="]
        for b in self.buildings:
            lines.append(" • " + b.get_info())

        lines.append("\n=== ЦИФРОВІ ПРИСТРОЇ ТА МОБІЛЬНІ ТЕРМІНАЛИ ===")
        for d in self.devices:
            lines.append(" • " + d.get_info())

        return "\n".join(lines)

    def issue_book(self, book_id: int, reader_id: int, simulate_days_ago: int = 0, copies_count: int = 1) -> tuple[bool, str]:
        b = next((x for x in self._books if x.book_id == int(book_id)), None)
        r = next((x for x in self._readers if x.reader_id == int(reader_id)), None)
        checks = [
            (not b, "Книгу з таким ID не знайдено."),
            (b and not b.is_available, "Книга вже видана іншому читачу."),
            (not r, "Читача з таким ID не знайдено."),
            (r and r.is_blocked, f"Читач {getattr(r, 'name', '')} заблокований! Видача заборонена."),
        ]

        for condition, error_msg in checks:
            if condition:
                return False, error_msg

        iss = datetime.now() - timedelta(days=simulate_days_ago)
        due = iss + timedelta(days=14)
        record = BorrowRecord(self._record_counter, b, r, issue_date=iss, due_date=due, copies_count=copies_count)

        self._records.append(record)
        self._record_counter += 1
        b.is_available = False

        self.dm.save_book(b)
        self.dm.save_loan(record)
        return True, f"Книгу '{b.title}' видано читачу {r.name} на 14 днів (до {due.strftime('%d.%m.%Y')})!"

    def convert_wallet_currency(self):
        if self.currency == "UAH":
            self.wallet_balance = round(self.wallet_balance / USD_RATE, 2)
            self.currency = "USD"
            return True, f"Баланс конвертовано в USD за курсом {USD_RATE} грн/$"
        else:
            self.wallet_balance = round(self.wallet_balance * USD_RATE, 2)
            self.currency = "UAH"
            return True, f"Баланс конвертовано назад у UAH за курсом {USD_RATE} грн/$"

    def return_book(self, book_id: int) -> tuple[bool, str, int]:
        target_id = int(book_id)
        for rec in self._records:
            if rec.book.book_id == target_id and not rec.is_returned:
                fine = rec.calculate_fine()
                rec.is_returned = True
                rec.return_date = datetime.now().strftime("%d.%m.%Y")
                rec.book.is_available = True

                self.dm.save_book(rec.book)
                self.dm.save_loan(rec)

                if fine > 0 and not rec.fine_paid:
                    rec.fine_paid = True
                    self.dm.save_loan(rec)
                    add_amount = fine if self.currency == "UAH" else round(fine / USD_RATE, 2)
                    self.wallet_balance += add_amount
                    self.payment_history.append({
                        "date": datetime.now().strftime("%d.%m.%Y %H:%M"),
                        "reader": rec.reader.name,
                        "book": rec.book.title,
                        "amount": f"{add_amount} {self.currency}",
                        "type": "Штраф",
                    })
                    return True, f"Книгу '{rec.book.title}' повернуто. Штраф {fine} грн ({add_amount} {self.currency}) зараховано у гаманець!", fine
                return True, f"Книгу '{rec.book.title}' повернуто до фонду вчасно.", 0
        return False, "Активного запису видачі не знайдено.", 0

    def buy_new_book_for_library(self, shop_book_id: int) -> tuple[bool, str]:
        book_to_buy = next((b for b in self.shop_catalog if b.book_id == int(shop_book_id)), None)
        if not book_to_buy:
            return False, "Книгу не знайдено в магазині."

        price_in_curr = book_to_buy.price if self.currency == "UAH" else round(book_to_buy.price / USD_RATE, 2)
        if self.wallet_balance < price_in_curr:
            return False, f"Недостатньо коштів! Потрібно {price_in_curr} {self.currency}, а є лише {self.wallet_balance} {self.currency}."

        self.wallet_balance -= price_in_curr
        self.shop_catalog.remove(book_to_buy)

        new_id = max([b.book_id for b in self._books] or [100]) + 1
        book_to_buy.book_id = new_id
        self.add_book(book_to_buy)

        self.payment_history.append({
            "date": datetime.now().strftime("%d.%m.%Y %H:%M"),
            "reader": "Адміністратор",
            "book": f"Закупка: {book_to_buy.title}",
            "amount": f"-{price_in_curr} {self.currency}",
            "type": "Купівля",
        })
        return True, f"Книгу '{book_to_buy.title}' успішно куплено та додано до каталогу!"

    def pay_reader_fine_online(self, record_id: int) -> tuple[bool, str]:
        rec = next((r for r in self._records if r.record_id == int(record_id)), None)
        if not rec:
            return False, "Запис не знайдено."
        fine = rec.calculate_fine()
        if fine <= 0:
            return False, "Штраф відсутній або вже сплачений."

        rec.fine_paid = True
        self.dm.save_loan(rec)

        add_amount = fine if self.currency == "UAH" else round(fine / USD_RATE, 2)
        self.wallet_balance += add_amount
        self.payment_history.append({
            "date": datetime.now().strftime("%d.%m.%Y %H:%M"),
            "reader": rec.reader.name,
            "book": rec.book.title,
            "amount": f"{add_amount} {self.currency}",
            "type": "Онлайн штраф",
        })
        return True, f"Штраф у розмірі {fine} грн успішно сплачено онлайн!"

    def toggle_reader_block(self, reader_id: int) -> tuple[bool, str]:
        r = next((x for x in self._readers if x.reader_id == int(reader_id)), None)
        if not r:
            return False, "Читача не знайдено."
        r.is_blocked = not r.is_blocked
        self.dm.save_reader(r)
        status = "заблоковано ❌" if r.is_blocked else "розблоковано ✅"
        return True, f"Читача {r.name} успішно {status}."

    def get_active_borrows(self) -> list[BorrowRecord]:
        return [r for r in self._records if not r.is_returned]

    def get_user_borrows(self, reader_id: int) -> list[BorrowRecord]:
        return [r for r in self._records if r.reader.reader_id == int(reader_id) and not r.is_returned]

    def __iter__(self):
        return iter(self._books)
class AuthDialog(tk.Toplevel):
    def __init__(self, parent, library: Library):
        super().__init__(parent)
        self.lib = library
        self.title("Авторизація — ІС «Читай»")
        self.geometry("460x470")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.result_role = None
        self.result_reader_id = None

        self.configure(bg="#F9F8F6", padx=25, pady=20)

        tk.Label(self, text="📗 ІС «Читай»", font=("Segoe UI", 18, "bold"), bg="#F9F8F6", fg="#154332").pack()
        tk.Label(self, text="Вхід до бібліотечної системи", font=("Segoe UI", 9), bg="#F9F8F6", fg="#718096").pack(pady=(0, 15))

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)

        tab_reader = tk.Frame(nb, bg="#FFFFFF", padx=18, pady=15)
        nb.add(tab_reader, text="👤 Читач")

        tk.Label(tab_reader, text="Оберіть профіль читача:", font=("Segoe UI", 9, "bold"), bg="#FFFFFF").pack(anchor="w")
        readers_vals = [f"{r.reader_id}: {r.name}" for r in self.lib._readers]
        self.cb_login_reader = ttk.Combobox(tab_reader, values=readers_vals, state="readonly")
        self.cb_login_reader.pack(fill="x", pady=(4, 10))
        if readers_vals:
            self.cb_login_reader.current(0)

        tk.Label(tab_reader, text="Пароль (за замовчуванням: 1234):", font=("Segoe UI", 9, "bold"), bg="#FFFFFF").pack(anchor="w")
        self.ent_reader_pass = ttk.Entry(tab_reader, show="*")
        self.ent_reader_pass.insert(0, "1234")
        self.ent_reader_pass.pack(fill="x", pady=(4, 15))

        ttk.Button(tab_reader, text="Увійти як Читач", style="Accent.TButton", command=self._login_reader).pack(fill="x", pady=4)

        tab_reg = tk.Frame(nb, bg="#FFFFFF", padx=18, pady=12)
        nb.add(tab_reg, text="📝 Реєстрація")

        self.reg_entries = {}
        for lbl, key, default_val in [
            ("ПІБ Читача:", "name", ""),
            ("Телефон:", "phone", "+380"),
            ("Email:", "email", ""),
            ("Пароль для входу:", "pass", "1234"),
        ]:
            tk.Label(tab_reg, text=lbl, font=("Segoe UI", 8, "bold"), bg="#FFFFFF").pack(anchor="w")
            e = ttk.Entry(tab_reg)
            if default_val:
                e.insert(0, default_val)
            e.pack(fill="x", pady=(2, 6))
            self.reg_entries[key] = e

        ttk.Button(tab_reg, text="Зареєструватися та увійти", style="Accent.TButton", command=self._register_and_login).pack(fill="x", pady=(6, 0))

        tab_admin = tk.Frame(nb, bg="#FFFFFF", padx=18, pady=15)
        nb.add(tab_admin, text="🛡️ Адміністратор")

        tk.Label(tab_admin, text="Логін адміністратора:", font=("Segoe UI", 9, "bold"), bg="#FFFFFF").pack(anchor="w")
        self.ent_admin_login = ttk.Entry(tab_admin)
        self.ent_admin_login.insert(0, "admin")
        self.ent_admin_login.pack(fill="x", pady=(4, 10))

        tk.Label(tab_admin, text="Пароль (admin):", font=("Segoe UI", 9, "bold"), bg="#FFFFFF").pack(anchor="w")
        self.ent_admin_pass = ttk.Entry(tab_admin, show="*")
        self.ent_admin_pass.insert(0, "admin")
        self.ent_admin_pass.pack(fill="x", pady=(4, 15))

        ttk.Button(tab_admin, text="Увійти як Адміністратор", style="Accent.TButton", command=self._login_admin).pack(fill="x", pady=4)

        guest_bar = tk.Frame(self, bg="#F9F8F6")
        guest_bar.pack(fill="x", pady=(12, 0))
        ttk.Button(guest_bar, text="👀 Продовжити як Гість (тільки перегляд каталогу)", command=self._login_guest).pack(fill="x")

    def _login_reader(self):
        val = self.cb_login_reader.get()
        if not val:
            return messagebox.showwarning("Увага", "Оберіть читача зі списку!", parent=self)
        r_id = int(val.split(":")[0])
        reader = next((x for x in self.lib._readers if x.reader_id == r_id), None)
        pwd = self.ent_reader_pass.get().strip()
        if not reader or pwd != reader.password:
            return messagebox.showerror("Помилка", "Невірний пароль читача!", parent=self)
        if reader.is_blocked:
            return messagebox.showerror("Доступ заборонено", f"Обліковий запис {reader.name} заблоковано адміністратором!", parent=self)
        self.result_role = "Читач"
        self.result_reader_id = reader.reader_id
        self.destroy()

    def _register_and_login(self):
        name = self.reg_entries["name"].get().strip()
        phone = self.reg_entries["phone"].get().strip()
        email = self.reg_entries["email"].get().strip()
        pwd = self.reg_entries["pass"].get().strip() or "1234"
        if not name or len(phone) < 6:
            return messagebox.showwarning("Помилка", "Вкажіть коректні ПІБ та номер телефону!", parent=self)
        new_id = max([r.reader_id for r in self.lib._readers] or [0]) + 1
        avatar = CLIENT_AVATAR_FILES[(new_id - 1) % len(CLIENT_AVATAR_FILES)]
        new_reader = Reader(new_id, name, phone, email, avatar_file=avatar, password=pwd)
        self.lib.register_reader(new_reader)
        messagebox.showinfo("Вітаємо!", f"Читача {name} успішно зареєстровано (ID #{new_id})!", parent=self)
        self.result_role = "Читач"
        self.result_reader_id = new_id
        self.destroy()

    def _login_admin(self):
        login = self.ent_admin_login.get().strip()
        pwd = self.ent_admin_pass.get().strip()
        if login == "admin" and pwd == "admin":
            self.result_role = "Адміністратор"
            self.destroy()
        else:
            messagebox.showerror("Помилка", "Невірний логін або пароль адміністратора!", parent=self)

    def _login_guest(self):
        self.result_role = "Гість"
        self.result_reader_id = None
        self.destroy()

    def _on_close(self):
        if not self.result_role:
            self.result_role = "Гість"
        self.destroy()




class LibraryApp:
    def __init__(self, root: tk.Tk, library: Library):
        self.root = root
        self.lib = library
        self.root.title("Читай / LIBRARY MANAGEMENT SYSTEM")
        self.root.geometry("1240x800")

        self.current_theme = tk.StringVar(value="Світла")
        self.current_role = tk.StringVar(value="Гість")
        self.active_reader_id = tk.IntVar(value=1)

        self.genre_filter_var = tk.StringVar(value="Усі жанри")
        self.sort_mode_var = tk.StringVar(value="За жанром (А-Я)")

        self.themes = {
            "Світла": {
                "bg": "#F9F8F6",
                "sidebar_bg": "#F2EFF0",
                "card_bg": "#FFFFFF",
                "fg": "#1A202C",
                "text_secondary": "#718096",
                "accent": "#154332",
                "accent_active": "#1E5E46",
                "tree_bg": "#FFFFFF",
                "tree_fg": "#2D3748",
                "tree_head_bg": "#F2EFF0",
                "tree_select_bg": "#E2E8F0",
                "tree_select_fg": "#1A202C",
                "entry_bg": "#FFFFFF",
                "entry_fg": "#1A202C",
                "border": "#CBD5E0",
            },
            "Темна": {
                "bg": "#121212",
                "sidebar_bg": "#1E1E1E",
                "card_bg": "#252526",
                "fg": "#E0E0E0",
                "text_secondary": "#A0A0A0",
                "accent": "#2D6A4F",
                "accent_active": "#40916C",
                "tree_bg": "#1E1E1E",
                "tree_fg": "#E0E0E0",
                "tree_head_bg": "#2D2D2D",
                "tree_select_bg": "#3A3A3C",
                "tree_select_fg": "#FFFFFF",
                "entry_bg": "#2D2D2D",
                "entry_fg": "#E0E0E0",
                "border": "#3A3A3C",
            },
        }

        self.top_bar = tk.Frame(root, padx=25, pady=12)
        self.top_bar.pack(fill="x")

        self.lbl_logo = tk.Label(self.top_bar, text="📗 Читай", font=("Segoe UI", 15, "bold"))
        self.lbl_logo.pack(side="left")
        self.lbl_sublogo = tk.Label(self.top_bar, text="SYSTEM", font=("Segoe UI", 8, "bold"))
        self.lbl_sublogo.pack(side="left", padx=(5, 0))

        self.btn_open_wallet_window = ttk.Button(
            self.top_bar, text="💰 Гаманець та закупка книг", style="Accent.TButton", command=self._open_wallet_modal
        )

        self.user_bar = tk.Frame(self.top_bar)
        self.user_bar.pack(side="right")

        self.lbl_active_user = tk.Label(self.user_bar, text="", font=("Segoe UI", 9, "bold"))
        self.lbl_active_user.pack(side="left", padx=(0, 12))

        self.btn_logout_top = ttk.Button(self.user_bar, text="🚪 Змінити акаунт / Увійти", command=self.logout_and_relogin)
        self.btn_logout_top.pack(side="right")

        self.container = tk.Frame(root)
        self.container.pack(fill="both", expand=True)

        self.sidebar = tk.Frame(self.container, width=240, padx=15, pady=20)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self.main_content = tk.Frame(self.container, padx=25, pady=15)
        self.main_content.pack(side="right", fill="both", expand=True)

        self.pages = {}
        for k in ["catalog", "readers", "borrows", "db_explorer", "my_books", "settings"]:
            self.pages[k] = tk.Frame(self.main_content)

        self._setup_catalog_page()
        self._setup_readers_page()
        self._setup_borrows_page()
        self._setup_db_explorer_page()
        self._setup_my_books_page()
        self._setup_settings_page()

        self._apply_theme()


    def prompt_authentication(self):

        self.root.update_idletasks()
        auth = AuthDialog(self.root, self.lib)
        self.root.wait_window(auth)

        role = auth.result_role or "Гість"
        self.current_role.set(role)
        if auth.result_reader_id:
            self.active_reader_id.set(auth.result_reader_id)

        self._update_user_header()
        self._setup_sidebar()
        self._rebuild_settings_for_role()
        self.show_page("catalog")
        self.refresh_all()

    def logout_and_relogin(self):

        self.prompt_authentication()

    def _update_user_header(self):
        role = self.current_role.get()
        if role == "Адміністратор":
            self.lbl_active_user.config(text="🛡️ Режим: Адміністратор")
            self.btn_logout_top.config(text="🚪 Вийти з акаунту")
        elif role == "Читач":
            r = next((x for x in self.lib._readers if x.reader_id == self.active_reader_id.get()), None)
            r_name = r.name if r else f"Читач #{self.active_reader_id.get()}"
            self.lbl_active_user.config(text=f"👤 Читач: {r_name}")
            self.btn_logout_top.config(text="🚪 Вийти з акаунту")
        else:
            self.lbl_active_user.config(text="👀 Гостьовий режим (Тільки перегляд)")
            self.btn_logout_top.config(text="🔑 Увійти / Реєстрація")


    def _apply_theme(self):
        t = self.themes[self.current_theme.get()]

        self.root.configure(bg=t["bg"])
        self.top_bar.configure(bg=t["bg"])
        self.user_bar.configure(bg=t["bg"])
        self.lbl_logo.configure(bg=t["bg"], fg=t["accent"])
        self.lbl_sublogo.configure(bg=t["bg"], fg=t["text_secondary"])
        self.lbl_active_user.configure(bg=t["bg"], fg=t["fg"])
        self.container.configure(bg=t["bg"])
        self.sidebar.configure(bg=t["sidebar_bg"])
        self.main_content.configure(bg=t["bg"])

        for p in self.pages.values():
            p.configure(bg=t["bg"])

        s = ttk.Style()
        s.theme_use("clam")
        s.configure(".", font=("Segoe UI", 10), background=t["bg"], foreground=t["fg"])
        s.configure("Treeview", background=t["tree_bg"], fieldbackground=t["tree_bg"], foreground=t["tree_fg"], rowheight=32, borderwidth=0)
        s.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background=t["tree_head_bg"], foreground=t["fg"], relief="flat")
        s.map("Treeview", background=[("selected", t["tree_select_bg"])], foreground=[("selected", t["tree_select_fg"])])

        s.configure("TCombobox", fieldbackground=t["entry_bg"], background=t["card_bg"], foreground=t["fg"])
        s.map("TCombobox", fieldbackground=[("readonly", t["entry_bg"])], foreground=[("readonly", t["fg"])])

        s.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), foreground="#FFFFFF", background=t["accent"], borderwidth=0)
        s.map("Accent.TButton", background=[("active", t["accent_active"])])

        s.configure("TNotebook", background=t["bg"], borderwidth=0)
        s.configure("TNotebook.Tab", background=t["sidebar_bg"], foreground=t["fg"], padding=[10, 5])
        s.map("TNotebook.Tab", background=[("selected", t["card_bg"])], foreground=[("selected", t["fg"])])

        self._apply_theme_to_widgets(self.main_content, t)
        self._setup_sidebar()

    def _apply_theme_to_widgets(self, parent, t):
        for child in parent.winfo_children():
            w_type = child.winfo_class()
            if w_type in ["Frame", "Labelframe"]:
                child.configure(bg=t["bg"])
                if w_type == "Labelframe":
                    child.configure(fg=t["fg"])
                self._apply_theme_to_widgets(child, t)
            elif w_type == "Label":
                if child not in [getattr(self, "lbl_my_debt", None), getattr(self, "lbl_stats", None)]:
                    child.configure(bg=t["bg"], fg=t["fg"])
            elif w_type == "Button":
                child.configure(bg=t["sidebar_bg"], fg=t["fg"], activebackground=t["bg"], activeforeground=t["fg"])

    def _setup_sidebar(self):
        for widget in self.sidebar.winfo_children():
            widget.destroy()

        t = self.themes[self.current_theme.get()]
        tk.Label(self.sidebar, text="МЕНЮ СИСТЕМИ", font=("Segoe UI", 8, "bold"), bg=t["sidebar_bg"], fg=t["text_secondary"], anchor="w").pack(fill="x", pady=(0, 12))

        role = self.current_role.get()
        if role == "Адміністратор":
            self.btn_open_wallet_window.pack(side="left", padx=20)
            nav = [
                ("📚 Каталог книг", "catalog"),
                ("👥 Керування читачами", "readers"),
                ("🔄 Видачі та штрафи", "borrows"),
                ("🗄️ Реляційна БД (SQL / BLOB)", "db_explorer"),
                ("⚙️ Налаштування та інструменти", "settings"),
            ]
        elif role == "Читач":
            self.btn_open_wallet_window.pack_forget()
            nav = [
                ("📚 Каталог книг", "catalog"),
                ("🎒 Мої книги та штрафи", "my_books"),
                ("⚙️ Налаштування профілю", "settings"),
            ]
        else:
            self.btn_open_wallet_window.pack_forget()
            nav = [
                ("📚 Каталог книг (Огляд)", "catalog"),
                ("⚙️ Налаштування теми", "settings"),
            ]

        for text, key in nav:
            btn = tk.Button(
                self.sidebar, text=f"  {text}", font=("Segoe UI", 10), bg=t["sidebar_bg"], fg=t["fg"],
                activebackground=t["bg"], activeforeground=t["fg"], bd=0, anchor="w", relief="flat",
                cursor="hand2", command=lambda k=key: self.show_page(k)
            )
            btn.pack(fill="x", pady=3, ipady=6)


        tk.Frame(self.sidebar, bg=t["sidebar_bg"]).pack(fill="both", expand=True)
        exit_txt = "🔑 Увійти в акаунт" if role == "Гість" else "🚪 Вийти з акаунту"
        btn_exit = tk.Button(
            self.sidebar, text=f"  {exit_txt}", font=("Segoe UI", 10, "bold"),
            bg=t["sidebar_bg"], fg="#E53E3E" if role != "Гість" else t["accent"],
            activebackground=t["bg"], bd=0, anchor="w", relief="flat", cursor="hand2",
            command=self.logout_and_relogin
        )
        btn_exit.pack(fill="x", pady=5, ipady=6)

    def show_page(self, key):
        for p in self.pages.values():
            p.pack_forget()
        self.pages[key].pack(fill="both", expand=True)
        if key == "settings" and hasattr(self, "analytics_canvas"):
            self._render_canvas_analytics()

    def refresh_all(self):
        self.refresh_catalog()
        self.refresh_readers()
        self.refresh_borrows()
        self.refresh_db_explorer()
        self.refresh_my_books()
        if hasattr(self, "analytics_canvas"):
            self._render_canvas_analytics()


    def _open_wallet_modal(self):
        modal = tk.Toplevel(self.root)
        modal.title("💰 Гаманець та закупівля книг")
        modal.geometry("700x560")
        modal.configure(padx=20, pady=20)
        modal.transient(self.root)
        modal.grab_set()

        t = self.themes[self.current_theme.get()]
        modal.configure(bg=t["bg"])

        top_f = tk.Frame(modal, bg=t["bg"])
        top_f.pack(fill="x", pady=(0, 15))

        lbl_balance = tk.Label(
            top_f, text="", font=("Segoe UI", 15, "bold"),
            fg="#4E9F3D" if self.current_theme.get() == "Темна" else "#2E7D32", bg=t["bg"]
        )
        lbl_balance.pack(side="left")

        def update_bal_label():
            usd_equiv = round(self.lib.wallet_balance / USD_RATE, 2) if self.lib.currency == "UAH" else self.lib.wallet_balance
            lbl_balance.config(text=f"Баланс: {self.lib.wallet_balance} {self.lib.currency} (≈ ${usd_equiv} USD)")

        update_bal_label()

        def toggle_currency():
            ok, msg = self.lib.convert_wallet_currency()
            update_bal_label()
            refresh_shop()
            messagebox.showinfo("Валюта", msg, parent=modal)

        ttk.Button(top_f, text="💱 Перевести UAH <-> USD", command=toggle_currency).pack(side="right")

        notebook = ttk.Notebook(modal)
        notebook.pack(fill="both", expand=True)

        tab_shop = tk.Frame(notebook, bg=t["bg"], padx=10, pady=10)
        notebook.add(tab_shop, text="🛒 Магазин нових книг")

        cols_shop = ("id", "title", "author", "genre", "price")
        tree_shop = ttk.Treeview(tab_shop, columns=cols_shop, show="headings", height=8)
        for c, h, w in [("id", "ID", 40), ("title", "Назва", 180), ("author", "Автор", 140), ("genre", "Жанр", 90), ("price", "Ціна", 100)]:
            tree_shop.heading(c, text=h)
            tree_shop.column(c, width=w, anchor="center" if c in ["id", "price", "genre"] else "w")
        tree_shop.pack(fill="both", expand=True, pady=(0, 10))

        def refresh_shop():
            tree_shop.delete(*tree_shop.get_children())
            for b in self.lib.shop_catalog:
                p_val = b.price if self.lib.currency == "UAH" else round(b.price / USD_RATE, 2)
                tree_shop.insert("", "end", values=(b.book_id, b.title, b.author, b.genre, f"{p_val} {self.lib.currency}"))

        refresh_shop()

        def buy_selected():
            sel = tree_shop.selection()
            if not sel:
                return messagebox.showwarning("Увага", "Оберіть книгу з магазину!", parent=modal)
            shop_id = int(tree_shop.item(sel[0])["values"][0])
            ok, msg = self.lib.buy_new_book_for_library(shop_id)
            if ok:
                messagebox.showinfo("Успіх", msg, parent=modal)
                update_bal_label()
                refresh_shop()
                self.refresh_all()
            else:
                messagebox.showerror("Помилка", msg, parent=modal)

        ttk.Button(tab_shop, text="🛒 Купити обрану книгу у фонд", style="Accent.TButton", command=buy_selected).pack(anchor="e")

        tab_history = tk.Frame(notebook, bg=t["bg"], padx=10, pady=10)
        notebook.add(tab_history, text="📜 Історія транзакцій")

        cols_hist = ("date", "type", "reader", "book", "amount")
        tree_hist = ttk.Treeview(tab_history, columns=cols_hist, show="headings", height=8)
        for c, h, w in [("date", "Дата", 120), ("type", "Тип", 90), ("reader", "Читач/Адм", 130), ("book", "Деталі", 160), ("amount", "Сума", 90)]:
            tree_hist.heading(c, text=h)
            tree_hist.column(c, width=w, anchor="center" if c in ["date", "type", "amount"] else "w")
        tree_hist.pack(fill="both", expand=True, pady=(0, 10))

        for pay in reversed(self.lib.payment_history):
            tree_hist.insert("", "end", values=(pay["date"], pay.get("type", "Штраф"), pay["reader"], pay["book"], pay["amount"]))


    def _setup_catalog_page(self):
        p = self.pages["catalog"]

        hdr = tk.Frame(p)
        hdr.pack(fill="x", pady=(0, 8))
        self.lbl_cat_sub = tk.Label(hdr, text="БІБЛІОТЕЧНИЙ ФОНД (СОРТУВАННЯ ЗА ЖАНРАМИ)", font=("Segoe UI", 8, "bold"))
        self.lbl_cat_sub.pack(anchor="w")

        title_f = tk.Frame(hdr)
        title_f.pack(fill="x")
        self.lbl_cat_title = tk.Label(title_f, text="Каталог книг", font=("Segoe UI", 18, "bold"))
        self.lbl_cat_title.pack(side="left")

        self.btn_add_book = ttk.Button(title_f, text="+ Додати книгу", style="Accent.TButton", command=self._open_add_book_dialog)
        self.btn_reader_borrow = ttk.Button(title_f, text="📖 Взяти обрану книгу на руки", style="Accent.TButton", command=self._reader_borrow_selected_book)


        filter_bar = tk.Frame(p)
        filter_bar.pack(fill="x", pady=(0, 8))

        tk.Label(filter_bar, text="Фільтр за жанром:", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 6))
        self.cb_genre_filter = ttk.Combobox(
            filter_bar, textvariable=self.genre_filter_var,
            values=["Усі жанри", "Драма", "Повість", "Пригоди", "Роман", "Поезія", "Фантастика", "Детектив"],
            state="readonly", width=18
        )
        self.cb_genre_filter.pack(side="left", padx=(0, 18))
        self.cb_genre_filter.bind("<<ComboboxSelected>>", lambda e: self.refresh_catalog())

        tk.Label(filter_bar, text="Сортування:", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 6))
        self.cb_sort_mode = ttk.Combobox(
            filter_bar, textvariable=self.sort_mode_var,
            values=["За жанром (А-Я)", "За назвою (А-Я)", "За роком видання", "Спочатку доступні"],
            state="readonly", width=20
        )
        self.cb_sort_mode.pack(side="left")
        self.cb_sort_mode.bind("<<ComboboxSelected>>", lambda e: self.refresh_catalog())

        self.lbl_stats = tk.Label(p, text="", font=("Segoe UI", 9), bd=1, relief="solid")
        self.lbl_stats.pack(fill="x", pady=(0, 10), ipadx=10, ipady=6)

        cols = ("id", "genre", "title", "author", "year", "status")
        self.tree_catalog = ttk.Treeview(p, columns=cols, show="headings")
        for c, h, w in [
            ("id", "ID", 50),
            ("genre", "Жанр", 120),
            ("title", "Назва книги (Двічі клікніть для перегляду анотації та обкладинки)", 290),
            ("author", "Автор", 180),
            ("year", "Рік", 60),
            ("status", "Статус", 95),
        ]:
            self.tree_catalog.heading(c, text=h)
            self.tree_catalog.column(c, width=w, anchor="center" if c in ["id", "year", "status", "genre"] else "w")

        self.tree_catalog.pack(fill="both", expand=True)
        self.tree_catalog.bind("<Double-1>", self._on_book_double_click)

    def refresh_catalog(self):
        t = self.themes[self.current_theme.get()]
        self.lbl_stats.configure(bg=t["card_bg"], fg=t["fg"])

        role = self.current_role.get()
        self.btn_add_book.pack_forget()
        self.btn_reader_borrow.pack_forget()
        if role == "Адміністратор":
            self.btn_add_book.pack(side="right")
        elif role == "Читач":
            self.btn_reader_borrow.pack(side="right")

        self.tree_catalog.delete(*self.tree_catalog.get_children())

        selected_genre = self.genre_filter_var.get()
        books_list = list(self.lib)
        if selected_genre != "Усі жанри":
            books_list = [
                b for b in books_list
                if b.genre == selected_genre or (selected_genre == "Повість" and b.genre == "Історична повість")
            ]

        sort_mode = self.sort_mode_var.get()
        if sort_mode == "За жанром (А-Я)":
            books_list.sort(key=lambda b: (b.genre, b.title))
        elif sort_mode == "За назвою (А-Я)":
            books_list.sort(key=lambda b: b.title)
        elif sort_mode == "За роком видання":
            books_list.sort(key=lambda b: b.year)
        elif sort_mode == "Спочатку доступні":
            books_list.sort(key=lambda b: (not b.is_available, b.genre, b.title))

        for b in books_list:
            status = "Доступна ✅" if b.is_available else "На руках 📖"
            self.tree_catalog.insert("", "end", values=(b.book_id, b.genre, b.title, b.author, b.year, status))

        s = self.lib.calculate_statistics()
        self.lbl_stats.config(
            text=f"Усього видань: {s['total_books']}  |  В наявності: {s['available_books']}  |  На руках: {s['issued_books']}  |  Боржників: {s['overdue_books']}"
        )

    def _reader_borrow_selected_book(self):
        """Взяття обраної книги на руки безпосередньо від імені авторизованого читача."""
        if self.current_role.get() != "Читач":
            return messagebox.showwarning("Увага", "Функція доступна лише авторизованим читачам!")
        sel = self.tree_catalog.selection()
        if not sel:
            return messagebox.showwarning("Увага", "Оберіть книгу в каталозі, яку хочете взяти на руки!")
        b_id = int(self.tree_catalog.item(sel[0])["values"][0])
        r_id = self.active_reader_id.get()
        ok, msg = self.lib.issue_book(b_id, r_id, simulate_days_ago=0)
        if ok:
            messagebox.showinfo("Книгу видано", msg)
            self.refresh_all()
        else:
            messagebox.showerror("Неможливо взяти книгу", msg)

    def _on_book_double_click(self, event):
        sel = self.tree_catalog.selection()
        if not sel:
            return
        b_id = int(self.tree_catalog.item(sel[0])["values"][0])
        book = next((x for x in self.lib if x.book_id == b_id), None)
        if book:
            self._open_book_details_dialog(book)

    def _open_book_details_dialog(self, book: Book):
        dialog = tk.Toplevel(self.root)
        dialog.title(f"{book.title} — Деталі та анотація")
        dialog.geometry("700x480")
        dialog.transient(self.root)
        dialog.grab_set()

        t = self.themes[self.current_theme.get()]
        dialog.configure(bg=t["bg"])

        left_p = tk.Frame(dialog, bg=t["sidebar_bg"], width=230)
        left_p.pack(side="left", fill="y")
        left_p.pack_propagate(False)

        img_label = tk.Label(left_p, bg=t["sidebar_bg"])
        img_label.pack(fill="both", expand=True)

        cover_img = get_genre_cover_image(book.genre, width=230, height=480)
        if cover_img:
            img_label.config(image=cover_img)
            img_label.image = cover_img

        right_p = tk.Frame(dialog, bg=t["bg"], padx=20, pady=20)
        right_p.pack(side="right", fill="both", expand=True)

        tk.Label(right_p, text=f"ID {book.book_id:04d} • {book.genre.upper()}", font=("Segoe UI", 8, "bold"), fg=t["accent"], bg=t["bg"]).pack(anchor="w")
        tk.Label(right_p, text=book.title, font=("Segoe UI", 17, "bold"), bg=t["bg"], fg=t["fg"], wraplength=410, justify="left").pack(anchor="w")
        tk.Label(right_p, text=book.author, font=("Segoe UI", 11), bg=t["bg"], fg=t["text_secondary"]).pack(anchor="w", pady=(0, 10))

        status_txt = "Доступна у бібліотеці" if book.is_available else "На руках у читача"
        status_bg = "#1E3A2B" if (self.current_theme.get() == "Темна" and book.is_available) else ("#E6F4EA" if book.is_available else "#3A1E1E")
        status_fg = "#66BB6A" if (self.current_theme.get() == "Темна" and book.is_available) else ("#137333" if book.is_available else "#D93025")

        tags_f = tk.Frame(right_p, bg=t["bg"])
        tags_f.pack(anchor="w", pady=(0, 12))
        tk.Label(tags_f, text=f"{book.year} рік", font=("Segoe UI", 9), bg=t["sidebar_bg"], fg=t["fg"], padx=8, pady=3).pack(side="left", padx=(0, 5))
        tk.Label(tags_f, text=book.genre, font=("Segoe UI", 9), bg=t["sidebar_bg"], fg=t["fg"], padx=8, pady=3).pack(side="left", padx=(0, 5))
        tk.Label(tags_f, text=status_txt, font=("Segoe UI", 9, "bold"), bg=status_bg, fg=status_fg, padx=8, pady=3).pack(side="left")

        tk.Label(right_p, text="ДЕТАЛЬНА АНОТАЦІЯ ВИДАННЯ", font=("Segoe UI", 8, "bold"), fg=t["text_secondary"], bg=t["bg"]).pack(anchor="w")
        txt_annot = tk.Text(right_p, font=("Segoe UI", 10), bg=t["entry_bg"], fg=t["entry_fg"], bd=1, relief="solid", wrap="word", height=8, padx=8, pady=6)
        txt_annot.insert("1.0", book.annotation)
        txt_annot.config(state="disabled")
        txt_annot.pack(fill="both", expand=True, pady=(5, 14))

        role = self.current_role.get()
        btn_f = tk.Frame(right_p, bg=t["bg"])
        btn_f.pack(fill="x")

        if role == "Адміністратор":
            def remove_b():
                if not book.is_available:
                    return messagebox.showwarning("Неможливо видалити", "Книга зараз видана на руки! Поверніть її у фонд.", parent=dialog)
                if messagebox.askyesno("Підтвердження", f"Видалити книгу '{book.title}' з фонду?", parent=dialog):
                    self.lib.remove_book(book)
                    dialog.destroy()
                    self.refresh_all()
                    messagebox.showinfo("Успіх", "Книгу видалено з каталогу та БД.", parent=self.root)

            ttk.Button(btn_f, text="🗑️ Видалити з фонду", command=remove_b).pack(side="left")
            if book.is_available:
                ttk.Button(
                    btn_f, text="📥 Оформити видачу", style="Accent.TButton",
                    command=lambda: [dialog.destroy(), self._open_issue_dialog(book.book_id)]
                ).pack(side="right")

        elif role == "Читач":
            if book.is_available:
                def borrow_now():
                    ok, msg = self.lib.issue_book(book.book_id, self.active_reader_id.get(), simulate_days_ago=0)
                    if ok:
                        messagebox.showinfo("Книгу взято", msg, parent=dialog)
                        dialog.destroy()
                        self.refresh_all()
                    else:
                        messagebox.showerror("Помилка", msg, parent=dialog)

                ttk.Button(btn_f, text="📖 Взяти цю книгу на руки (на 14 днів)", style="Accent.TButton", command=borrow_now).pack(side="right")
            else:
                tk.Label(btn_f, text="Книга тимчасово відсутня (знаходиться на руках)", font=("Segoe UI", 9, "italic"), bg=t["bg"], fg=t["text_secondary"]).pack(side="right")

        else:
            tk.Label(btn_f, text="Щоб взяти книгу на руки, увійдіть або зареєструйтеся як Читач", font=("Segoe UI", 9, "italic"), bg=t["bg"], fg=t["text_secondary"]).pack(side="left")

    def _open_add_book_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Додати нову книгу")
        dialog.geometry("450x520")
        dialog.transient(self.root)
        dialog.grab_set()

        t = self.themes[self.current_theme.get()]
        dialog.configure(bg=t["bg"], padx=25, pady=20)

        tk.Label(dialog, text="Нова книга", font=("Segoe UI", 18, "bold"), bg=t["bg"], fg=t["fg"]).pack(anchor="w", pady=(0, 15))

        fields = {}
        for label, key in [("Назва книги", "title"), ("Автор", "author"), ("Рік видання", "year")]:
            tk.Label(dialog, text=label, font=("Segoe UI", 9, "bold"), bg=t["bg"], fg=t["fg"]).pack(anchor="w")
            e = tk.Entry(dialog, bg=t["entry_bg"], fg=t["entry_fg"], insertbackground=t["fg"], relief="solid", bd=1)
            e.pack(fill="x", pady=(0, 10))
            fields[key] = e

        tk.Label(dialog, text="Жанр (обкладинка підтягнеться автоматично)", font=("Segoe UI", 9, "bold"), bg=t["bg"], fg=t["fg"]).pack(anchor="w")
        cb_genre = ttk.Combobox(dialog, values=["Драма", "Повість", "Пригоди", "Роман", "Поезія", "Фантастика", "Детектив"], state="readonly")
        cb_genre.set("Роман")
        cb_genre.pack(fill="x", pady=(0, 10))

        tk.Label(dialog, text="Анотація (Memo)", font=("Segoe UI", 9, "bold"), bg=t["bg"], fg=t["fg"]).pack(anchor="w")
        txt_annot = tk.Text(dialog, font=("Segoe UI", 9), height=5, bd=1, relief="solid", bg=t["entry_bg"], fg=t["entry_fg"], insertbackground=t["fg"])
        txt_annot.pack(fill="x", pady=(0, 15))

        def save():
            try:
                title, author = fields["title"].get().strip(), fields["author"].get().strip()
                year = int(fields["year"].get().strip())
                genre = cb_genre.get()
                annot = txt_annot.get("1.0", "end").strip()
                if not title or not author:
                    raise ValueError

                new_id = max([b.book_id for b in self.lib] or [100]) + 1
                self.lib.add_book(Book(new_id, title, author, year, genre, annot))
                messagebox.showinfo("Успіх", f"Книгу '{title}' додано до каталогу та БД!", parent=dialog)
                self.refresh_all()
                dialog.destroy()
            except ValueError:
                messagebox.showerror("Помилка", "Перевірте коректність заповнення полів!", parent=dialog)

        btn_f = tk.Frame(dialog, bg=t["bg"])
        btn_f.pack(fill="x")
        ttk.Button(btn_f, text="Скасувати", command=dialog.destroy).pack(side="left")
        ttk.Button(btn_f, text="+ Додати до каталогу", style="Accent.TButton", command=save).pack(side="right")

    def _setup_readers_page(self):
        p = self.pages["readers"]

        hdr = tk.Frame(p)
        hdr.pack(fill="x", pady=(0, 10))
        tk.Label(hdr, text="ЧИТАЦЬКІ ПРОФІЛІ", font=("Segoe UI", 8, "bold")).pack(anchor="w")

        title_f = tk.Frame(hdr)
        title_f.pack(fill="x")
        tk.Label(title_f, text="Керування читачами", font=("Segoe UI", 18, "bold")).pack(side="left")
        ttk.Button(title_f, text="+ Зареєструвати читача", style="Accent.TButton", command=self._open_add_reader_dialog).pack(side="right")

        cols = ("id", "name", "phone", "email", "avatar", "status")
        self.tree_readers = ttk.Treeview(p, columns=cols, show="headings")
        for c, h, w in [
            ("id", "ID", 50), ("name", "ПІБ Читача", 200), ("phone", "Телефон", 130),
            ("email", "Email", 180), ("avatar", "Файл фото", 150), ("status", "Статус", 110)
        ]:
            self.tree_readers.heading(c, text=h)
            self.tree_readers.column(c, width=w, anchor="center" if c in ["id", "phone", "status"] else "w")
        self.tree_readers.pack(fill="both", expand=True, pady=(0, 10))
        self.tree_readers.bind("<Double-1>", lambda e: self._show_reader_photo())

        btn_bar = tk.Frame(p)
        btn_bar.pack(fill="x")
        ttk.Button(btn_bar, text="👁️ Картка та зміна фото читача", command=self._show_reader_photo).pack(side="left")
        ttk.Button(btn_bar, text="🚫 Заблокувати / Розблокувати", command=self._action_toggle_block).pack(side="right")

    def refresh_readers(self):
        self.tree_readers.delete(*self.tree_readers.get_children())
        for r in self.lib._readers:
            status = "Заблоковано ❌" if r.is_blocked else "Активний ✅"
            photo_label = "BLOB у БД" if r.photo_blob else r.avatar_file
            self.tree_readers.insert("", "end", values=(r.reader_id, r.name, r.phone, r.email, photo_label, status))

    def _show_reader_photo(self):
        sel = self.tree_readers.selection()
        if not sel:
            return messagebox.showwarning("Увага", "Оберіть читача зі списку!")
        r_id = int(self.tree_readers.item(sel[0])["values"][0])
        r = next((x for x in self.lib._readers if x.reader_id == r_id), None)
        if not r:
            return

        dlg = tk.Toplevel(self.root)
        dlg.title(f"Картка читача — {r.name}")
        dlg.geometry("470x500")
        dlg.transient(self.root)
        dlg.grab_set()

        t = self.themes[self.current_theme.get()]
        dlg.configure(bg=t["bg"], padx=20, pady=20)

        lbl_img = tk.Label(dlg, bg=t["card_bg"], bd=1, relief="solid")
        lbl_img.pack(pady=10)

        lbl_file_info = tk.Label(dlg, text="", font=("Segoe UI", 8), bg=t["bg"], fg=t["text_secondary"])
        lbl_file_info.pack(pady=(0, 6))

        def refresh_dialog_avatar():
            img = load_avatar_image(r.avatar_file, size=(150, 150), blob_bytes=r.photo_blob)
            if img:
                lbl_img.config(image=img, text="")
                lbl_img.image = img
            else:
                lbl_img.config(image="", text=f"👤 Файл не знайдено:\n{r.avatar_file}", font=("Segoe UI", 10), width=22, height=7)
            src_txt = "BLOB з БД" if r.photo_blob else f"Файл: {r.avatar_file}"
            lbl_file_info.config(text=src_txt)

        refresh_dialog_avatar()

        tk.Label(dlg, text=r.name, font=("Segoe UI", 13, "bold"), bg=t["bg"], fg=t["fg"]).pack()
        tk.Label(dlg, text=f"Дата нар.: {r.birth_date} | Тел.: {r.phone}", font=("Segoe UI", 9), bg=t["bg"], fg=t["text_secondary"]).pack(pady=2)
        tk.Label(dlg, text=f"Email: {r.email}", font=("Segoe UI", 9), bg=t["bg"], fg=t["text_secondary"]).pack(pady=2)

        def switch_next_avatar():
            ok, msg = self.lib.cycle_reader_avatar(r.reader_id)
            if ok:
                refresh_dialog_avatar()
                self.refresh_all()

        def upload_and_save_blob():
            path = filedialog.askopenfilename(parent=dlg, filetypes=[("Зображення", "*.jpg *.jpeg *.png *.bmp")])
            if not path:
                return
            with open(path, "rb") as f:
                data = f.read()
            r.photo_blob = data
            self.lib.dm.update_reader_photo_blob(r.reader_id, data)
            refresh_dialog_avatar()
            self.refresh_all()
            messagebox.showinfo("БД BLOB", "Фотографію успішно збережено в БД SQLite!", parent=dlg)

        btn_box = tk.Frame(dlg, bg=t["bg"])
        btn_box.pack(pady=15)
        ttk.Button(btn_box, text="🔄 Змінити фото (наступне)", style="Accent.TButton", command=switch_next_avatar).pack(side="left", padx=5)
        ttk.Button(btn_box, text="📂 Завантажити з диска (BLOB)", command=upload_and_save_blob).pack(side="left", padx=5)

    def _action_toggle_block(self):
        sel = self.tree_readers.selection()
        if not sel:
            return messagebox.showwarning("Увага", "Оберіть читача зі списку!")
        r_id = int(self.tree_readers.item(sel[0])["values"][0])
        ok, msg = self.lib.toggle_reader_block(r_id)
        if ok:
            messagebox.showinfo("Результат", msg)
            self.refresh_all()

    def _open_add_reader_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Зареєструвати читача")
        dialog.geometry("400x400")
        dialog.transient(self.root)
        dialog.grab_set()

        t = self.themes[self.current_theme.get()]
        dialog.configure(bg=t["bg"], padx=20, pady=20)

        tk.Label(dialog, text="Новий читач", font=("Segoe UI", 16, "bold"), bg=t["bg"], fg=t["fg"]).pack(anchor="w", pady=(0, 15))

        entries = {}
        for lbl, key in [("ПІБ Читача", "name"), ("Телефон", "phone"), ("Email", "email"), ("Дата народження", "bdate")]:
            tk.Label(dialog, text=lbl, font=("Segoe UI", 9, "bold"), bg=t["bg"], fg=t["fg"]).pack(anchor="w")
            e = tk.Entry(dialog, bg=t["entry_bg"], fg=t["entry_fg"], insertbackground=t["fg"], relief="solid", bd=1)
            e.pack(fill="x", pady=(0, 8))
            entries[key] = e
        entries["bdate"].insert(0, "15.05.2004")

        tk.Label(dialog, text="Фото профілю:", font=("Segoe UI", 9, "bold"), bg=t["bg"], fg=t["fg"]).pack(anchor="w")
        cb_av = ttk.Combobox(dialog, values=CLIENT_AVATAR_FILES, state="readonly")
        cb_av.current(0)
        cb_av.pack(fill="x", pady=(0, 10))

        def save():
            name = entries["name"].get().strip()
            phone = entries["phone"].get().strip()
            email = entries["email"].get().strip()
            bdate = entries["bdate"].get().strip() or "01.01.2004"
            if not name or not phone:
                return messagebox.showwarning("Помилка", "Заповніть обов'язкові поля!", parent=dialog)
            new_id = max([r.reader_id for r in self.lib._readers] or [0]) + 1
            self.lib.register_reader(Reader(new_id, name, phone, email, avatar_file=cb_av.get(), birth_date=bdate))
            messagebox.showinfo("Успіх", f"Читача {name} зареєстровано та збережено в БД!", parent=dialog)
            self.refresh_all()
            dialog.destroy()

        ttk.Button(dialog, text="Зареєструвати", style="Accent.TButton", command=save).pack(fill="x", pady=10)


    def _setup_borrows_page(self):
        p = self.pages["borrows"]

        hdr = tk.Frame(p)
        hdr.pack(fill="x", pady=(0, 10))
        tk.Label(hdr, text="ОБЛІК ФОНДУ ТА ШТРАФІВ (100 грн / день)", font=("Segoe UI", 8, "bold")).pack(anchor="w")

        title_f = tk.Frame(hdr)
        title_f.pack(fill="x")
        tk.Label(title_f, text="Видача та повернення", font=("Segoe UI", 18, "bold")).pack(side="left")
        ttk.Button(title_f, text="+ Оформити видачу", style="Accent.TButton", command=lambda: self._open_issue_dialog()).pack(side="right")

        cols = ("book_id", "book_title", "reader_name", "due_date", "overdue_days", "fine")
        self.tree_borrows = ttk.Treeview(p, columns=cols, show="headings")
        for c, h, w in [
            ("book_id", "ID Книги", 70), ("book_title", "Книга", 230), ("reader_name", "Читач", 180),
            ("due_date", "Термін (14 дн)", 110), ("overdue_days", "Прострочено", 90), ("fine", "Штраф (грн)", 100)
        ]:
            self.tree_borrows.heading(c, text=h)
            self.tree_borrows.column(c, width=w, anchor="center" if c in ["book_id", "due_date", "overdue_days", "fine"] else "w")
        self.tree_borrows.pack(fill="both", expand=True, pady=(0, 10))

        btn_bar = tk.Frame(p)
        btn_bar.pack(fill="x")
        ttk.Button(btn_bar, text="↩ Прийняти книгу та зарахувати штраф", style="Accent.TButton", command=self._action_return_book).pack(side="left")

    def refresh_borrows(self):
        self.tree_borrows.delete(*self.tree_borrows.get_children())
        for rec in self.lib.get_active_borrows():
            overdue_days = rec.get_overdue_days()
            fine = rec.calculate_fine()
            fine_str = f"{fine} грн ⚠️" if fine > 0 else "0 грн ✅"
            days_str = f"{overdue_days} дн" if overdue_days > 0 else "Вчасно"

            self.tree_borrows.insert("", "end", values=(
                rec.book.book_id, rec.book.title, rec.reader.name, rec.due_date.strftime("%d.%m.%Y"), days_str, fine_str
            ))

    def _action_return_book(self):
        sel = self.tree_borrows.selection()
        if not sel:
            return messagebox.showwarning("Увага", "Оберіть видачу у таблиці!")

        b_id = int(self.tree_borrows.item(sel[0])["values"][0])
        ok, msg, fine = self.lib.return_book(b_id)
        if ok:
            messagebox.showinfo("Результат повернення", msg)
            self.refresh_all()

    def _open_issue_dialog(self, preselect_book_id=None):
        dialog = tk.Toplevel(self.root)
        dialog.title("Оформити видачу")
        dialog.geometry("440x420")
        dialog.transient(self.root)
        dialog.grab_set()

        t = self.themes[self.current_theme.get()]
        dialog.configure(bg=t["bg"], padx=20, pady=20)

        tk.Label(dialog, text="Оформити видачу", font=("Segoe UI", 16, "bold"), bg=t["bg"], fg=t["fg"]).pack(anchor="w", pady=(0, 15))

        tk.Label(dialog, text="Оберіть книгу (Lookup -> Books)", font=("Segoe UI", 9, "bold"), bg=t["bg"], fg=t["fg"]).pack(anchor="w")
        avail_books = [f"{b.book_id}: {b.title}" for b in self.lib if b.is_available]
        cb_books = ttk.Combobox(dialog, values=avail_books, state="readonly")
        cb_books.pack(fill="x", pady=(0, 10))
        if preselect_book_id:
            pb = next((f"{b.book_id}: {b.title}" for b in self.lib if b.book_id == preselect_book_id), None)
            if pb:
                cb_books.set(pb)

        tk.Label(dialog, text="Оберіть читача (Lookup -> Readers)", font=("Segoe UI", 9, "bold"), bg=t["bg"], fg=t["fg"]).pack(anchor="w")
        active_readers = [f"{r.reader_id}: {r.name}" for r in self.lib._readers if not r.is_blocked]
        cb_readers = ttk.Combobox(dialog, values=active_readers, state="readonly")
        cb_readers.pack(fill="x", pady=(0, 10))

        tk.Label(dialog, text="Симуляція протермінування (днів тому):", font=("Segoe UI", 9), bg=t["bg"], fg=t["text_secondary"]).pack(anchor="w")
        spin_sim = ttk.Spinbox(dialog, from_=0, to=60, width=10)
        spin_sim.set(0)
        spin_sim.pack(anchor="w", pady=(0, 10))

        info_bg = "#1E3A2B" if self.current_theme.get() == "Темна" else "#E8F5E9"
        info_fg = "#66BB6A" if self.current_theme.get() == "Темна" else "#1B5E20"

        info_f = tk.Frame(dialog, bg=info_bg, padx=10, pady=10)
        info_f.pack(fill="x", pady=(0, 15))
        tk.Label(info_f, text="Безкоштовно: 14 днів.\nПонад 14 днів = 100 грн штрафу за кожен день.", font=("Segoe UI", 8, "bold"), bg=info_bg, fg=info_fg).pack(anchor="w")

        def submit():
            if not cb_books.get() or not cb_readers.get():
                return messagebox.showwarning("Помилка", "Заповніть усі поля!", parent=dialog)
            b_id = int(cb_books.get().split(":")[0])
            r_id = int(cb_readers.get().split(":")[0])
            sim_days = int(spin_sim.get() or 0)

            ok, msg = self.lib.issue_book(b_id, r_id, simulate_days_ago=sim_days)
            if ok:
                messagebox.showinfo("Успіх", msg, parent=dialog)
                self.refresh_all()
                dialog.destroy()

        btn_f = tk.Frame(dialog, bg=t["bg"])
        btn_f.pack(fill="x")
        ttk.Button(btn_f, text="Скасувати", command=dialog.destroy).pack(side="left")
        ttk.Button(btn_f, text="Видати книгу", style="Accent.TButton", command=submit).pack(side="right")

    def _setup_db_explorer_page(self):
        p = self.pages["db_explorer"]

        tk.Label(p, text="РЕЛЯЦІЙНА БАЗА ДАНИХ SQLITE (3 ПОВ'ЯЗАНІ ТАБЛИЦІ 1:N)", font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(p, text="Огляд БД: Books, Readers, Loans (Lookup + Memo + BLOB)", font=("Segoe UI", 16, "bold")).pack(anchor="w", pady=(0, 8))

        top_split = tk.Frame(p)
        top_split.pack(fill="both", expand=True)

        f_b = tk.LabelFrame(top_split, text=" Таблиця «Books» ", padx=5, pady=5)
        f_b.pack(side="left", fill="both", expand=True, padx=(0, 5))

        self.db_tree_books = ttk.Treeview(f_b, columns=("id", "title", "genre"), show="headings", height=5)
        for c, h, w in [("id", "Код", 45), ("title", "Назва книги", 180), ("genre", "Жанр", 95)]:
            self.db_tree_books.heading(c, text=h)
            self.db_tree_books.column(c, width=w, anchor="center" if c == "id" else "w")
        self.db_tree_books.pack(fill="both", expand=True)
        self.db_tree_books.bind("<<TreeviewSelect>>", self._on_db_book_select)
        self._build_db_navigator(f_b, self.db_tree_books)

        f_r = tk.LabelFrame(top_split, text=" Таблиця «Readers» ", padx=5, pady=5)
        f_r.pack(side="left", fill="both", expand=True, padx=(5, 0))

        self.db_tree_readers = ttk.Treeview(f_r, columns=("id", "name", "bdate"), show="headings", height=5)
        for c, h, w in [("id", "Код", 45), ("name", "ПІБ Читача", 190), ("bdate", "Дата нар.", 95)]:
            self.db_tree_readers.heading(c, text=h)
            self.db_tree_readers.column(c, width=w, anchor="center" if c in ("id", "bdate") else "w")
        self.db_tree_readers.pack(fill="both", expand=True)
        self.db_tree_readers.bind("<<TreeviewSelect>>", self._on_db_reader_select)
        self._build_db_navigator(f_r, self.db_tree_readers)

        f_l = tk.LabelFrame(p, text=" Таблиця «Loans» (Lookup-поля замість числових кодів FK) ", padx=5, pady=5)
        f_l.pack(fill="both", expand=True, pady=(8, 0))

        cols_l = ("lid", "book", "reader", "iss", "due", "cnt", "ret", "st")
        self.db_tree_loans = ttk.Treeview(f_l, columns=cols_l, show="headings", height=5)
        for c, h, w in [
            ("lid", "ID", 40), ("book", "Книга (Lookup)", 180), ("reader", "Читач (Lookup)", 180),
            ("iss", "Видано", 85), ("due", "Термін", 85), ("cnt", "К-сть", 45), ("ret", "Повернено", 85), ("st", "Статус", 90)
        ]:
            self.db_tree_loans.heading(c, text=h)
            self.db_tree_loans.column(c, width=w, anchor="center" if c not in ("book", "reader") else "w")
        self.db_tree_loans.pack(fill="both", expand=True)
        self._build_db_navigator(f_l, self.db_tree_loans)

        bottom_panel = tk.Frame(p)
        bottom_panel.pack(fill="x", pady=(8, 0))

        m1 = tk.LabelFrame(bottom_panel, text=" DBMemo: Анотація книги ", padx=5, pady=5)
        m1.pack(side="left", fill="both", expand=True, padx=(0, 5))
        self.db_memo_book = tk.Text(m1, height=4, wrap="word", font=("Segoe UI", 9))
        self.db_memo_book.pack(fill="both", expand=True)

        m2 = tk.LabelFrame(bottom_panel, text=" DBMemo: Інформація про читача ", padx=5, pady=5)
        m2.pack(side="left", fill="both", expand=True, padx=5)
        self.db_memo_reader = tk.Text(m2, height=4, wrap="word", font=("Segoe UI", 9))
        self.db_memo_reader.pack(fill="both", expand=True)

        p_blob = tk.LabelFrame(bottom_panel, text=" Фото (BLOB) ", padx=5, pady=5)
        p_blob.pack(side="right")
        self.db_lbl_photo = tk.Label(p_blob, text="Фото", width=14, height=4, relief="solid", bd=1)
        self.db_lbl_photo.pack()

    def _build_db_navigator(self, parent, tree: ttk.Treeview):
        bar = tk.Frame(parent)
        bar.pack(fill="x", pady=(3, 0))

        def move(mode: str):
            items = tree.get_children()
            if not items:
                return
            sel = tree.selection()
            idx = items.index(sel[0]) if sel else 0
            if mode == "first":
                idx = 0
            elif mode == "prev":
                idx = max(0, idx - 1)
            elif mode == "next":
                idx = min(len(items) - 1, idx + 1)
            elif mode == "last":
                idx = len(items) - 1
            tree.selection_set(items[idx])
            tree.focus(items[idx])
            tree.see(items[idx])

        for lbl, m in [("|<", "first"), ("<", "prev"), (">", "next"), (">|", "last")]:
            ttk.Button(bar, text=lbl, width=4, command=lambda mode=m: move(mode)).pack(side="left", padx=1)

    def refresh_db_explorer(self):
        if not hasattr(self, "db_tree_books"):
            return
        self.db_tree_books.delete(*self.db_tree_books.get_children())
        for b in self.lib._books:
            self.db_tree_books.insert("", "end", values=(b.book_id, b.title, b.genre))

        self.db_tree_readers.delete(*self.db_tree_readers.get_children())
        for r in self.lib._readers:
            self.db_tree_readers.insert("", "end", values=(r.reader_id, r.name, r.birth_date))

        self.db_tree_loans.delete(*self.db_tree_loans.get_children())
        for row in self.lib.dm.get_loans_lookup_rows():
            self.db_tree_loans.insert("", "end", values=row)

    def _on_db_book_select(self, event=None):
        sel = self.db_tree_books.selection()
        if not sel:
            return
        b_id = int(self.db_tree_books.item(sel[0])["values"][0])
        book = next((x for x in self.lib._books if x.book_id == b_id), None)
        if book:
            self.db_memo_book.delete("1.0", tk.END)
            self.db_memo_book.insert("1.0", book.annotation)

    def _on_db_reader_select(self, event=None):
        sel = self.db_tree_readers.selection()
        if not sel:
            return
        r_id = int(self.db_tree_readers.item(sel[0])["values"][0])
        reader = next((x for x in self.lib._readers if x.reader_id == r_id), None)
        if reader:
            self.db_memo_reader.delete("1.0", tk.END)
            self.db_memo_reader.insert("1.0", f"ПІБ: {reader.name}\nТел.: {reader.phone}\nEmail: {reader.email}\nФото: {reader.avatar_file}")
            img = load_avatar_image(reader.avatar_file, size=(72, 72), blob_bytes=reader.photo_blob)
            if img:
                self.db_lbl_photo.config(image=img, text="", width=72, height=72)
                self.db_lbl_photo.image = img
            else:
                self.db_lbl_photo.config(image="", text="Немає фото", width=14, height=4)


    def _setup_my_books_page(self):
        p = self.pages["my_books"]

        self.hdr_my = tk.Frame(p, padx=15, pady=15, bd=1, relief="solid")
        self.hdr_my.pack(fill="x", pady=(0, 15))

        self.lbl_reader_avatar = tk.Label(self.hdr_my)
        self.lbl_reader_avatar.pack(side="left", padx=(0, 15))

        self.info_f_my = tk.Frame(self.hdr_my)
        self.info_f_my.pack(side="left", fill="both", expand=True)

        self.lbl_my_name = tk.Label(self.info_f_my, text="", font=("Segoe UI", 14, "bold"))
        self.lbl_my_name.pack(anchor="w")

        self.lbl_my_details = tk.Label(self.info_f_my, text="", font=("Segoe UI", 9))
        self.lbl_my_details.pack(anchor="w", pady=(0, 6))

        ttk.Button(self.info_f_my, text="🔄 Змінити моє фото", command=self._cycle_my_own_avatar).pack(anchor="w")

        self.lbl_my_debt = tk.Label(self.hdr_my, text="", font=("Segoe UI", 12, "bold"), padx=10, pady=5)
        self.lbl_my_debt.pack(side="right")

        cols = ("rec_id", "title", "author", "due_date", "fine")
        self.tree_my_books = ttk.Treeview(p, columns=cols, show="headings")
        for c, h, w in [("rec_id", "ID Запису", 70), ("title", "Назва книги", 240), ("author", "Автор", 160), ("due_date", "Термін повернення", 120), ("fine", "Поточний штраф", 110)]:
            self.tree_my_books.heading(c, text=h)
            self.tree_my_books.column(c, width=w, anchor="center" if c in ["rec_id", "due_date", "fine"] else "w")
        self.tree_my_books.pack(fill="both", expand=True, pady=(0, 10))

        btn_bar = tk.Frame(p)
        btn_bar.pack(fill="x")
        ttk.Button(btn_bar, text="📖 Взяти нову книгу з каталогу", command=lambda: self.show_page("catalog")).pack(side="left")
        ttk.Button(btn_bar, text="💳 Сплатити штраф онлайн", style="Accent.TButton", command=self._pay_fine_online_action).pack(side="right")

    def _cycle_my_own_avatar(self):
        r_id = self.active_reader_id.get()
        ok, msg = self.lib.cycle_reader_avatar(r_id)
        if ok:
            self.refresh_all()

    def refresh_my_books(self):
        self.tree_my_books.delete(*self.tree_my_books.get_children())
        reader = next((r for r in self.lib._readers if r.reader_id == self.active_reader_id.get()), None)
        if not reader:
            return

        t = self.themes[self.current_theme.get()]
        self.hdr_my.configure(bg=t["card_bg"])
        self.info_f_my.configure(bg=t["card_bg"])
        self.lbl_my_name.config(text=f"Профіль: {reader.name}", bg=t["card_bg"], fg=t["fg"])
        self.lbl_my_details.config(text=f"Тел: {reader.phone}  |  Email: {reader.email}  |  Фото: {reader.avatar_file}", bg=t["card_bg"], fg=t["text_secondary"])

        img = load_avatar_image(reader.avatar_file, size=(68, 68), blob_bytes=reader.photo_blob)
        if img:
            self.lbl_reader_avatar.config(image=img, bg=t["card_bg"])
            self.lbl_reader_avatar.image = img

        total_debt = 0
        for rec in self.lib.get_user_borrows(reader.reader_id):
            fine = rec.calculate_fine()
            total_debt += fine
            fine_str = f"{fine} грн ⚠️" if fine > 0 else "0 грн ✅"
            self.tree_my_books.insert("", "end", values=(rec.record_id, rec.book.title, rec.book.author, rec.due_date.strftime("%d.%m.%Y"), fine_str))

        debt_bg = "#3A1E1E" if self.current_theme.get() == "Темна" else "#FFF5F5"
        debt_fg = "#EF5350" if self.current_theme.get() == "Темна" else "#C5221F"
        self.lbl_my_debt.config(text=f"Борг: {total_debt} грн", bg=debt_bg, fg=debt_fg)

    def _pay_fine_online_action(self):
        sel = self.tree_my_books.selection()
        if not sel:
            return messagebox.showwarning("Увага", "Оберіть запис із заборгованістю!")
        rec_id = int(self.tree_my_books.item(sel[0])["values"][0])
        ok, msg = self.lib.pay_reader_fine_online(rec_id)
        if ok:
            messagebox.showinfo("Оплата успішна", msg)
            self.refresh_all()
        else:
            messagebox.showwarning("Помилка оплати", msg)

    def _setup_settings_page(self):
        self._rebuild_settings_for_role()

    def _rebuild_settings_for_role(self):
        p = self.pages["settings"]
        for w in p.winfo_children():
            w.destroy()

        role = self.current_role.get()

        tk.Label(p, text="НАЛАШТУВАННЯ ТА ПРОФІЛЬ", font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(p, text="Налаштування системи та облікового запису", font=("Segoe UI", 18, "bold")).pack(anchor="w", pady=(0, 10))

        notebook = ttk.Notebook(p)
        notebook.pack(fill="both", expand=True)

        tab_config = tk.Frame(notebook, padx=15, pady=15)
        notebook.add(tab_config, text="⚙️ Основні налаштування")

        f_theme = tk.LabelFrame(tab_config, text=" Зовнішній вигляд (Тема інтерфейсу) ", font=("Segoe UI", 10, "bold"), padx=15, pady=15)
        f_theme.pack(fill="x", pady=(0, 15))

        tk.Label(f_theme, text="Оберіть тему оформлення:").pack(side="left", padx=(0, 10))
        cb_theme = ttk.Combobox(f_theme, textvariable=self.current_theme, values=["Світла", "Темна"], state="readonly", width=14)
        cb_theme.pack(side="left")
        cb_theme.bind("<<ComboboxSelected>>", lambda e: self._apply_theme())

        # Блок облікового запису та виходу
        f_acc = tk.LabelFrame(tab_config, text=" Обліковий запис та сесія ", font=("Segoe UI", 10, "bold"), padx=15, pady=15)
        f_acc.pack(fill="x", pady=(0, 15))

        tk.Label(f_acc, text=f"Поточна роль у системі: {role}", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 8))

        if role == "Читач":
            ttk.Button(f_acc, text="🔄 Змінити фото мого профілю (images.jpg / images1.jpg)", command=self._cycle_my_own_avatar).pack(side="left", padx=(0, 10))

        exit_label = "🔑 Увійти як Читач або Адміністратор" if role == "Гість" else "🚪 Вийти з акаунту (Змінити користувача)"
        ttk.Button(f_acc, text=exit_label, style="Accent.TButton", command=self.logout_and_relogin).pack(side="left")

        f_set = tk.LabelFrame(tab_config, text=" Довідкова інформація бібліотеки ", font=("Segoe UI", 10, "bold"), padx=15, pady=15)
        f_set.pack(fill="x")

        tk.Label(f_set, text="Безкоштовний термін видачі:").grid(row=0, column=0, sticky="e", pady=4)
        tk.Label(f_set, text="14 днів", font=("Segoe UI", 9, "bold")).grid(row=0, column=1, sticky="w", padx=10)

        tk.Label(f_set, text="Розмір пені за прострочення:").grid(row=1, column=0, sticky="e", pady=4)
        tk.Label(f_set, text="100 грн / день", font=("Segoe UI", 9, "bold"), fg="#C5221F").grid(row=1, column=1, sticky="w", padx=10)

        tk.Label(f_set, text="Актуальний курс валют:").grid(row=2, column=0, sticky="e", pady=4)
        tk.Label(f_set, text=f"1 USD = {USD_RATE} UAH", font=("Segoe UI", 9, "bold"), fg="#2E7D32").grid(row=2, column=1, sticky="w", padx=10)

        if role == "Адміністратор":
            tab_overload = tk.Frame(notebook, padx=15, pady=15)
            notebook.add(tab_overload, text="🔀 Перевантаження та ООП-ієрархії")

            lf_type = tk.LabelFrame(tab_overload, text=" 1. Перевантаження за ТИПОМ аргументу (@singledispatch) ", font=("Segoe UI", 9, "bold"), padx=10, pady=8)
            lf_type.pack(fill="x", pady=(0, 8))

            tk.Label(lf_type, text="Введіть значення (число int, текст str або список через кому):").pack(anchor="w")
            self.entry_ov_type = tk.Entry(lf_type, width=45)
            self.entry_ov_type.insert(0, "101")
            self.entry_ov_type.pack(side="left", padx=(0, 10), pady=4)
            ttk.Button(lf_type, text="Обробити запит", style="Accent.TButton", command=self._run_type_overload_demo).pack(side="left")

            lf_count = tk.LabelFrame(tab_overload, text=" 2. Перевантаження за КІЛЬКІСТЮ аргументів (*args) ", font=("Segoe UI", 9, "bold"), padx=10, pady=8)
            lf_count.pack(fill="x", pady=(0, 8))

            tk.Label(lf_count, text="Введіть 1, 2 або 3 числа через пробіл (напр., '5', '5 100', '5 100 0.2'):").pack(anchor="w")
            self.entry_ov_count = tk.Entry(lf_count, width=45)
            self.entry_ov_count.insert(0, "5 100 0.15")
            self.entry_ov_count.pack(side="left", padx=(0, 10), pady=4)
            ttk.Button(lf_count, text="Розрахувати штраф", style="Accent.TButton", command=self._run_count_overload_demo).pack(side="left")

            lf_poly = tk.LabelFrame(tab_overload, text=" 3. Поліморфізм ієрархій «Будинок – Навчальний корпус» та «Цифровий пристрій – Мобільний телефон» ", font=("Segoe UI", 9, "bold"), padx=10, pady=8)
            lf_poly.pack(fill="x", pady=(0, 8))
            ttk.Button(lf_poly, text="🏢 Вивести в циклі об'єкти різних типів", style="Accent.TButton", command=self._run_polymorphic_oop_demo).pack(side="left")

            self.ov_memo = tk.Text(tab_overload, height=11, font=("Consolas", 9))
            self.ov_memo.pack(fill="both", expand=True, pady=(5, 0))

            tab_canvas = tk.Frame(notebook, padx=15, pady=15)
            notebook.add(tab_canvas, text="🎨 Базова графіка (Canvas-діаграми)")

            top_c = tk.Frame(tab_canvas)
            top_c.pack(fill="x", pady=(0, 8))
            tk.Label(top_c, text="Візуалізація стану фонду примітивами Canvas (Pie, Rectangle, Line, Text):", font=("Segoe UI", 10, "bold")).pack(side="left")
            ttk.Button(top_c, text="🔄 Оновити графіку", style="Accent.TButton", command=self._render_canvas_analytics).pack(side="right")

            self.analytics_canvas = tk.Canvas(tab_canvas, bg="white", height=360, bd=1, relief="solid")
            self.analytics_canvas.pack(fill="both", expand=True)

            tab_math = tk.Frame(notebook, padx=15, pady=15)
            notebook.add(tab_math, text="📊 Табулювання функцій")

            self.functions_map = {
                "y = sin(x) + 1": lambda x: math.sin(x) + 1,
                "y = x^2 - 4": lambda x: x**2 - 4,
                "y = cos(x) * exp(-0.1*x)": lambda x: math.cos(x) * math.exp(-0.1 * x),
                "y = sqrt(x) + 2": lambda x: math.sqrt(x) + 2 if x >= 0 else 0,
            }

            f_inputs = tk.Frame(tab_math)
            f_inputs.pack(fill="x", pady=(0, 10))

            tk.Label(f_inputs, text="Оберіть функцію:").grid(row=0, column=0, sticky="w", padx=(0, 5))
            self.combo_func = ttk.Combobox(f_inputs, values=list(self.functions_map.keys()), state="readonly", width=25)
            self.combo_func.current(0)
            self.combo_func.grid(row=0, column=1, columnspan=3, sticky="w", pady=5)

            tk.Label(f_inputs, text="Межа a:").grid(row=1, column=0, sticky="w")
            self.entry_a = tk.Entry(f_inputs, width=8)
            self.entry_a.insert(0, "0.0")
            self.entry_a.grid(row=1, column=1, sticky="w", padx=5)

            tk.Label(f_inputs, text="Межа b:").grid(row=1, column=2, sticky="w")
            self.entry_b = tk.Entry(f_inputs, width=8)
            self.entry_b.insert(0, "3.14")
            self.entry_b.grid(row=1, column=3, sticky="w", padx=5)

            tk.Label(f_inputs, text="Крок h:").grid(row=1, column=4, sticky="w", padx=(10, 0))
            self.entry_h = tk.Entry(f_inputs, width=8)
            self.entry_h.insert(0, "0.2")
            self.entry_h.grid(row=1, column=5, sticky="w", padx=5)

            f_opts = tk.Frame(tab_math)
            f_opts.pack(fill="x", pady=(0, 10))
            self.var_math_plot = tk.BooleanVar(value=True)
            tk.Checkbutton(f_opts, text="Будувати графік matplotlib", variable=self.var_math_plot).pack(side="left")

            f_mbtn = tk.Frame(tab_math)
            f_mbtn.pack(fill="x", pady=(0, 10))

            ttk.Button(f_mbtn, text="🧮 Протабулювати", style="Accent.TButton", command=self._run_math_tabulation).pack(side="left", padx=(0, 5))
            ttk.Button(f_mbtn, text="💾 Експорт у CSV", command=self._export_math_csv).pack(side="left", padx=5)
            ttk.Button(f_mbtn, text="🧹 Очистити", command=self._clear_math_memo).pack(side="left", padx=5)

            self.math_memo = tk.Text(tab_math, height=10, font=("Consolas", 9))
            self.math_memo.pack(fill="both", expand=True, pady=(5, 0))

            self.last_x_data = []
            self.last_y_data = []

        self._apply_theme_to_widgets(p, self.themes[self.current_theme.get()])

    def _render_canvas_analytics(self):
        if not hasattr(self, "analytics_canvas"):
            return
        c = self.analytics_canvas
        c.delete("all")
        s = self.lib.calculate_statistics()
        total = s["total_books"]
        if total == 0:
            c.create_text(250, 150, text="Фонд порожній", font=("Segoe UI", 12))
            return

        avail = s["available_books"]
        issued = s["issued_books"]
        ext_avail = (avail / total) * 360.0
        ext_issued = (issued / total) * 360.0

        c.create_text(160, 25, text="Структура фонду (Pie)", font=("Segoe UI", 11, "bold"))
        if ext_avail > 0:
            c.create_arc(50, 50, 270, 270, start=0, extent=ext_avail, style=tk.PIESLICE, fill="#2E7D32", outline="white", width=2)
        if ext_issued > 0:
            c.create_arc(50, 50, 270, 270, start=ext_avail, extent=ext_issued, style=tk.PIESLICE, fill="#1565C0", outline="white", width=2)

        c.create_rectangle(50, 290, 68, 308, fill="#2E7D32", outline="black")
        c.create_text(76, 299, text=f"В наявності: {avail} ({avail / total * 100:.1f}%)", anchor="w", font=("Segoe UI", 9, "bold"))

        c.create_rectangle(50, 318, 68, 336, fill="#1565C0", outline="black")
        c.create_text(76, 327, text=f"На руках: {issued} ({issued / total * 100:.1f}%)", anchor="w", font=("Segoe UI", 9, "bold"))

        c.create_line(360, 40, 360, 280, width=2)
        c.create_line(360, 280, 820, 280, width=2)
        c.create_text(580, 25, text="Розподіл книг за жанрами (Rectangle)", font=("Segoe UI", 11, "bold"))

        genre_counts = {}
        for b in self.lib:
            genre_counts[b.genre] = genre_counts.get(b.genre, 0) + 1

        max_cnt = max(genre_counts.values())
        bar_w = 45
        for idx, (g_name, cnt) in enumerate(genre_counts.items()):
            x1 = 380 + idx * 60
            x2 = x1 + bar_w
            bar_h = int((cnt / max_cnt) * 200)
            y1 = 280 - bar_h
            color = GENRE_COLORS.get(g_name, "#154332")
            c.create_rectangle(x1, y1, x2, 280, fill=color, outline="black")
            c.create_text((x1 + x2) // 2, y1 - 10, text=str(cnt), font=("Segoe UI", 9, "bold"))
            c.create_text((x1 + x2) // 2, 295, text=g_name[:8], font=("Segoe UI", 8))

    def _run_polymorphic_oop_demo(self):
        self.ov_memo.insert(tk.END, "\n--- [3. ПОЛІМОРФНИЙ ОБХІД ІЄРАРХІЙ КЛАСІВ У ЦИКЛІ] ---\n")
        self.ov_memo.insert(tk.END, self.lib.get_polymorphic_infrastructure_report() + "\n")
        self.ov_memo.see(tk.END)

    def _run_type_overload_demo(self):
        raw_val = self.entry_ov_type.get()
        parsed = parse_user_input(raw_val)
        self.ov_memo.insert(tk.END, "\n--- [1. ПЕРЕВАНТАЖЕННЯ ЗА ТИПОМ] ---\n")
        self.ov_memo.insert(tk.END, f"Вхідні дані: {parsed} | Визначений тип: {type(parsed).__name__}\n")
        try:
            res = process_library_item(parsed)
            self.ov_memo.insert(tk.END, f"Результат: {res}\n")
        except TypeError as e:
            self.ov_memo.insert(tk.END, f"Помилка: {e}\n")
        self.ov_memo.see(tk.END)

    def _run_count_overload_demo(self):
        raw_val = self.entry_ov_count.get().strip()
        if not raw_val:
            return messagebox.showwarning("Увага", "Введіть числа через пробіл!")
        parts = raw_val.split()
        nums = []
        for p in parts:
            try:
                nums.append(float(p) if "." in p else int(p))
            except ValueError:
                return messagebox.showerror("Помилка", f"'{p}' не є коректним числом!")
        self.ov_memo.insert(tk.END, "\n--- [2. ПЕРЕВАНТАЖЕННЯ ЗА КІЛЬКІСТЮ] ---\n")
        self.ov_memo.insert(tk.END, f"Передано аргументів: {len(nums)} | Масив: {nums}\n")
        try:
            res = calculate_library_fee(*nums)
            self.ov_memo.insert(tk.END, f"Розрахована сума: {res:.2f} грн\n")
        except (ValueError, TypeError) as e:
            self.ov_memo.insert(tk.END, f"Помилка розрахунку: {e}\n")
        self.ov_memo.see(tk.END)

    def _run_math_tabulation(self):
        try:
            a = float(self.entry_a.get())
            b = float(self.entry_b.get())
            h = float(self.entry_h.get())
            if h <= 0:
                return messagebox.showerror("Помилка", "Крок h має бути більше 0!")
            if a >= b:
                return messagebox.showerror("Помилка", "Ліва межа a повинна бути меншою за b!")

            func_name = self.combo_func.get()
            func = self.functions_map[func_name]
            self.math_memo.delete("1.0", tk.END)

            x_vals, y_vals = [], []
            x = a
            while x <= b + h / 2:
                try:
                    y = func(x)
                except ValueError:
                    y = float("nan")
                x_vals.append(round(x, 4))
                y_vals.append(round(y, 4))
                x += h

            self.math_memo.insert(tk.END, f"{'X':<12}\t{'Y':<12}\n" + "-" * 30 + "\n")
            for xv, yv in zip(x_vals, y_vals):
                self.math_memo.insert(tk.END, f"{xv:<12.4f}\t{yv:<12.4f}\n")

            valid_pts = [(xv, yv) for xv, yv in zip(x_vals, y_vals) if not math.isnan(yv)]
            if valid_pts:
                min_pt = min(valid_pts, key=lambda item: item[1])
                max_pt = max(valid_pts, key=lambda item: item[1])
                integral = sum(
                    (valid_pts[i][1] + valid_pts[i + 1][1]) * (valid_pts[i + 1][0] - valid_pts[i][0]) / 2
                    for i in range(len(valid_pts) - 1)
                )
                self.math_memo.insert(
                    tk.END,
                    f"\n--- АНАЛІЗ ФУНКЦІЇ ---\nМінімум: Y({min_pt[0]}) = {min_pt[1]}\n"
                    f"Максимум: Y({max_pt[0]}) = {max_pt[1]}\nПлоща (Інтеграл): ≈ {integral:.4f}\n"
                )

            self.last_x_data, self.last_y_data = x_vals, y_vals

            if self.var_math_plot.get():
                if not HAS_MATPLOTLIB:
                    return messagebox.showwarning("Увага", "Бібліотеку Matplotlib не встановлено!")
                plt.figure(figsize=(6, 4))
                plt.plot(x_vals, y_vals, color="#1f77b4", marker="o", linestyle="-", label=func_name)
                if valid_pts:
                    plt.plot(min_pt[0], min_pt[1], "go", markersize=8, label=f"Min ({min_pt[0]}, {min_pt[1]})")
                    plt.plot(max_pt[0], max_pt[1], "ro", markersize=8, label=f"Max ({max_pt[0]}, {max_pt[1]})")
                plt.title(f"Графік: {func_name}")
                plt.xlabel("X")
                plt.ylabel("Y")
                plt.grid(True, linestyle="--", alpha=0.6)
                plt.legend()
                plt.tight_layout()
                plt.show()
        except ValueError:
            messagebox.showerror("Помилка", "Введіть коректні числові значення!")

    def _export_math_csv(self):
        if not self.last_x_data:
            return messagebox.showwarning("Увага", "Спочатку виконайте обчислення!")
        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV файли", "*.csv"), ("Усі файли", "*.*")], title="Зберегти результати табулювання"
        )
        if filepath:
            try:
                with open(filepath, mode="w", newline="", encoding="utf-8") as file:
                    writer = csv.writer(file, delimiter=";")
                    writer.writerow(["X", "Y"])
                    for xv, yv in zip(self.last_x_data, self.last_y_data):
                        writer.writerow([str(xv).replace(".", ","), str(yv).replace(".", ",")])
                messagebox.showinfo("Успіх", "Дані збережено у CSV!")
            except Exception as e:
                messagebox.showerror("Помилка", f"Не вдалося зберегти файл: {e}")

    def _clear_math_memo(self):
        self.math_memo.delete("1.0", tk.END)
        self.last_x_data = []
        self.last_y_data = []
if __name__ == "__main__":
    db_module = LibraryDataModule("library_system.db")
    library = Library("Central Library", db_module)

    if db_module.is_empty():
        books_data = [

            (104, "Лісова пісня", "Леся Українка", 1911, "Драма",
             "Драма-феєрія у трьох діях, присвячена красі волинського Полісся та вічному конфлікту між високим духовним поривом (Мавка) і буденною матеріальною обмеженістю людського існування (Лукаш, Килина)."),
            (103, "Кайдашева сім'я", "Іван Нечуй-Левицький", 1879, "Повість",
             "Соціально-побутова сатирична повість-хроніка про життя великої селянської родини Омелька Кайдаша у селі Семигори, де дріб'язкові сварки за грушу чи мотовило руйнують родинну злагоду."),
            (106, "Тіні забутих предків", "Михайло Коцюбинський", 1911, "Повість",
             "Поетична повість про трагічне кохання гуцульських Ромео і Джульєтти — Івана Палійчука та Марічки Гутенюк — на тлі давніх карпатських традицій, легенд і містичного світосприйняття верховинців."),
            (111, "Захар Беркут", "Іван Франко", 1883, "Повість",
             "Історична повість про героїчну боротьбу вільної тухольської громади в Карпатах проти монголо-татарської навали 1241 року, де мудрість старійшини Захара та єдність народу перемагають зраду й силу."),
            (113, "Я (Романтика)", "Микола Хвильовий", 1924, "Повість",
             "Психологічна імпресіоністична новела-повість про трагічне роздвоєння особистості чекіста, який заради фанатичної ідеї загірної комуни прирікає на смерть власну матір."),
            (102, "Тигролови", "Іван Багряний", 1944, "Пригоди",
             "Динамічний пригодницький роман про неймовірну втечу українського інженера-авіатора Григорія Многогрішного з етапного поїзда НКВС у безкрайній сибірській тайзі та його життя в родині сміливих мисливців Сірків."),
            (121, "Українські джури", "Володимир Рутківський", 2007, "Пригоди",
             "Захоплива історико-пригодницька сага про перших козаків-характерників, небезпечні степові виправи та становлення юних джур Грицика і Санька у боротьбі за рідну землю."),
            (101, "Місто", "Валер'ян Підмогильний", 1928, "Роман",
             "Перший урбаністичний психологічний роман в українській літературі про підкорення Києва амбітним сільським юнаком Степаном Радченком, його творчі пошуки, моральні компроміси та перетворення на письменника."),
            (107, "Залишенець. Чорний Ворон", "Василь Шкляр", 2009, "Роман",
             "Історичний роман про запеклу партизанську боротьбу повстанців Холодного Яру під проводом отамана Чорного Ворона проти більшовицької окупації на початку 1920-х років."),
            (108, "Фелікс Австрія", "Софія Андрухович", 2014, "Роман",
             "Вишуканий ретро-роман про складні, сповнені любові, ревнощів і взаємної залежності стосунки панянки Аделі та її служниці Стефи у Станіславові на зламі XIX–XX століть."),
            (109, "Інтернат", "Сергій Жадан", 2017, "Роман",
             "Сучасний антивоєнний роман про триденну подорож вчителя української мови Паші крізь лінію фронту взимку 2015 року, щоб забрати свого племінника з інтернату і повернути його додому."),
            (110, "Сузір’я дів", "Мирослав Лаюк", 2018, "Роман",
             "Багатошарова родинна сага, що переплітає долі кількох поколінь жінок на тлі драматичних подій української історії XX та XXI століть."),
            (112, "Волинь", "Улас Самчук", 1934, "Роман",
             "Монументальний роман-трилогія про формування національної самосвідомості волинського селянства, родинний уклад та духовне зростання головного героя Володька Довбенка."),
            (114, "Собор", "Олесь Гончар", 1968, "Роман",
             "Філософський роман-попередження про захист історичної пам'яті, козацького собору в Зачіплянці та людської гідності від бездуховності й кар'єризму."),
            (116, "Чорна рада", "Пантелеймон Куліш", 1857, "Роман",
             "Перший україномовний історичний роман-хроніка, що відтворює драматичні події Чорної ради 1663 року в Ніжині, боротьбу за гетьманську булаву та долі полковника Шрама й його сина Петра."),
            (117, "Земля", "Ольга Кобилянська", 1902, "Роман",
             "Глибока соціально-психологічна трагедія про братовбивство на буковинському селі через владу землі над людиною, заснована на реальних подіях."),
            (118, "Перехресні стежки", "Іван Франко", 1900, "Роман",
             "Соціально-психологічний та детективний роман про принципового галицького адвоката Євгенія Рафаловича, який відстоює права селян і намагається врятувати кохану жінку від тиранії."),
            (119, "Марія", "Улас Самчук", 1933, "Роман",
             "Перший у світовій літературі художній твір про Голодомор 1932–1933 років в Україні, розказаний крізь трагічну історію життя селянської жінки-матері Марії."),
            (120, "Хіба ревуть воли, як ясла повні?", "Панас Мирний", 1880, "Роман",
             "Соціально-психологічний роман із народного життя про трагічний шлях правдошукача Чіпки Варениченка від працьовитого хлібороба до розбійника через соціальну несправедливість."),
            (105, "Кобзар", "Тарас Шевченко", 1840, "Поезія",
             "Безсмертна збірка поетичних творів генія українського народу Тараса Шевченка, що стала духовним символом національного відродження та боротьби за свободу."),
            (115, "Маруся Чурай", "Ліна Костенко", 1979, "Поезія",
             "Історичний роман у віршах про легендарну полтавську піснетворку часів Хмельниччини, її трагічне кохання до Гриця Бобренка та долю України в добу визвольної війни."),
            (122, "Енеїда", "Іван Котляревський", 1798, "Поезія",
             "Перший друкований твір нової української літератури — бурлескно-травестійна поема, у якій троянці постають відважними українськими козаками з яскравим народним гумором."),
            (123, "Мойсей", "Іван Франко", 1905, "Поезія",
             "Філософська поема-притча про сорокарічне блукання народу пустелею до Землі Обітованої, взаємини пророка і маси та відповідальність за майбутнє нації."),
        ]
        for b_tuple in books_data:
            library.add_book(Book(*b_tuple))


        library.register_reader(
            Reader(1, "Олександр Рябов", "+380671234567", "ryabov@example.com",
                   avatar_file=CLIENT_AVATAR_FILES[0], birth_date="15.05.2004", password="1234")
        )
        library.register_reader(
            Reader(2, "Марія Шевченко", "+380509876543", "shevchenko@example.com",
                   avatar_file=CLIENT_AVATAR_FILES[1], birth_date="22.09.2003", password="1234")  # images.jpg
        )
        library.register_reader(
            Reader(3, "Іван Петренко", "+380931112233", "petrenko@example.com",
                   avatar_file=CLIENT_AVATAR_FILES[2], birth_date="10.11.2005", password="1234")  # images1.jpg
        )

        library.issue_book(101, 2, simulate_days_ago=20)
    else:
        library.sync_from_db()

    root = tk.Tk()
    app = LibraryApp(root, library)
    app.prompt_authentication()
    root.mainloop()
