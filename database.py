# ===== database.py =====
# التعامل مع قاعدة البيانات SQLite: إنشاء الجداول وحفظ وقراءة البيانات
import sqlite3                                  # مكتبة SQLite الجاهزة مع بايثون
from contextlib import contextmanager           # عشان نعمل "with" بتاعتنا
from models import Aircraft, Flight, Passenger, Booking     # القوالب اللي هنبني منها الأوبجكتس
from utils import format_datetime               # دالة تنسيق التاريخ

DB_PATH = "airline.db"                          # اسم ملف قاعدة البيانات (بيتعمل لوحده)


@contextmanager
def get_connection():                           # بيفتح اتصال وبيقفله أوتوماتيك
    conn = sqlite3.connect(DB_PATH)             # افتح الاتصال بالملف
    conn.row_factory = sqlite3.Row              # خلّي الصفوف تتقري بأسماء الأعمدة
    conn.execute("PRAGMA foreign_keys = ON")    # فعّل التحقق من العلاقات بين الجداول
    try:                                        # جرّب
        yield conn                              # اديه الاتصال يشتغل بيه
        conn.commit()                           # لو كله تمام: احفظ التغييرات
    except Exception:                           # لو حصل أي غلط
        conn.rollback()                         # ارجع كل التغييرات (كأنها محصلتش)
        raise                                   # وارفع الغلط تاني عشان نشوفه
    finally:                                    # في كل الأحوال
        conn.close()                            # اقفل الاتصال


def init_db():                                  # بتنشئ الجداول لو مش موجودة
    with get_connection() as conn:              # افتح اتصال
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS aircraft (
                aircraft_id TEXT PRIMARY KEY,
                model TEXT NOT NULL,
                total_seats INTEGER NOT NULL,
                seats_per_row INTEGER NOT NULL,
                business_rows INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS flights (
                flight_number TEXT PRIMARY KEY,
                airline TEXT NOT NULL,
                origin TEXT NOT NULL,
                destination TEXT NOT NULL,
                departure TEXT NOT NULL,
                arrival TEXT NOT NULL,
                aircraft_id TEXT NOT NULL REFERENCES aircraft(aircraft_id),
                base_price REAL NOT NULL,
                stops INTEGER NOT NULL DEFAULT 0,
                via TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS passengers (
                passenger_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                passport_number TEXT NOT NULL UNIQUE
            );
            CREATE TABLE IF NOT EXISTS bookings (
                pnr TEXT PRIMARY KEY,
                flight_number TEXT NOT NULL REFERENCES flights(flight_number),
                passenger_id INTEGER NOT NULL REFERENCES passengers(passenger_id),
                seat_id TEXT NOT NULL,
                seat_class TEXT NOT NULL,
                fare REAL NOT NULL,
                seat_price REAL NOT NULL,
                tax REAL NOT NULL,
                status TEXT NOT NULL,
                paid INTEGER NOT NULL DEFAULT 0,
                refund REAL NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            CREATE UNIQUE INDEX IF NOT EXISTS uniq_active_seat
                ON bookings(flight_number, seat_id) WHERE status != 'Cancelled';
        """)                                    # آخر سطر: ممنوع مقعد واحد يتحجز مرتين (الحجز الملغي مش بيتحسب)


# ---------- الطيارات ----------
def insert_aircraft(conn, aircraft):            # بتحفظ طيارة
    conn.execute("INSERT INTO aircraft VALUES (?, ?, ?, ?, ?)",     # علامات ؟ بتحمي من حقن SQL
                 (aircraft.aircraft_id, aircraft.model, aircraft.total_seats,
                  aircraft.seats_per_row, aircraft.business_rows))  # القيم بالترتيب


def get_aircraft(conn, aircraft_id):            # بتجيب طيارة برقمها
    row = conn.execute("SELECT * FROM aircraft WHERE aircraft_id = ?", (aircraft_id,)).fetchone()   # ابحث
    if row is None:                             # لو مش موجودة
        return None                             # رجّع None
    return Aircraft(row["aircraft_id"], row["model"], row["total_seats"],
                    row["seats_per_row"], row["business_rows"])     # ابني Object منها


# ---------- الرحلات ----------
def insert_flight(conn, flight):                # بتحفظ رحلة
    conn.execute("INSERT INTO flights VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                 (flight.flight_number, flight.airline, flight.origin, flight.destination,
                  format_datetime(flight.departure_time), format_datetime(flight.arrival_time),
                  flight.aircraft.aircraft_id, flight.base_price, flight.stops, flight.via))    # القيم بالترتيب


def row_to_flight(conn, row):                   # بتحوّل صف من القاعدة لـ Object من Flight
    aircraft = get_aircraft(conn, row["aircraft_id"])               # هات الطيارة بتاعة الرحلة
    return Flight(row["flight_number"], row["airline"], row["origin"], row["destination"],
                  row["departure"], row["arrival"], aircraft, row["base_price"],
                  row["stops"], row["via"])     # ابني الرحلة


def get_flight(conn, flight_number):            # بتجيب رحلة برقمها
    row = conn.execute("SELECT * FROM flights WHERE flight_number = ?", (flight_number,)).fetchone()   # ابحث
    return None if row is None else row_to_flight(conn, row)        # رجّع الرحلة أو None


def list_flights(conn):                         # بتجيب كل الرحلات مرتبة بالإقلاع
    rows = conn.execute("SELECT * FROM flights ORDER BY departure").fetchall()   # كل الصفوف
    return [row_to_flight(conn, row) for row in rows]               # حوّل كل صف لـ Object


def flights_for_aircraft(conn, aircraft_id):    # كل رحلات طيارة معينة (عشان نكشف التعارض)
    rows = conn.execute("SELECT flight_number, departure, arrival FROM flights WHERE aircraft_id = ?",
                        (aircraft_id,)).fetchall()                  # هات الأرقام والأوقات
    return [(r["flight_number"], r["departure"], r["arrival"]) for r in rows]   # رجّعها كقايمة


# ---------- المسافرين ----------
def find_or_create_passenger(conn, passenger):  # بتدوّر على المسافر برقم جوازه أو بتنشئه
    row = conn.execute("SELECT passenger_id FROM passengers WHERE passport_number = ?",
                       (passenger.passport_number,)).fetchone()     # دوّر
    if row is not None:                         # لو موجود
        return row["passenger_id"]              # رجّع رقمه
    cursor = conn.execute("INSERT INTO passengers (name, passport_number) VALUES (?, ?)",
                          (passenger.name, passenger.passport_number))  # أنشئه
    return cursor.lastrowid                     # رجّع رقمه الجديد


# ---------- الحجوزات ----------
BOOKING_SELECT = ("SELECT b.*, p.name, p.passport_number FROM bookings b "
                  "JOIN passengers p ON p.passenger_id = b.passenger_id")   # استعلام مشترك بيجيب الحجز مع بيانات المسافر


def row_to_booking(row):                        # بتحوّل صف لـ Object من Booking
    passenger = Passenger(row["name"], row["passport_number"])      # ابني المسافر
    return Booking(row["pnr"], row["flight_number"], passenger, row["seat_id"], row["seat_class"],
                   row["fare"], row["seat_price"], row["tax"], row["status"],
                   row["created_at"], bool(row["paid"]), row["refund"])     # ابني الحجز


def insert_booking(conn, booking, passenger_id):    # بتحفظ حجز
    conn.execute("INSERT INTO bookings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                 (booking.pnr, booking.flight_number, passenger_id, booking.seat_id,
                  booking.seat_class, booking.fare, booking.seat_price, booking.tax,
                  booking.status, int(booking.paid), booking.refund, booking.created_at))  # القيم بالترتيب


def get_booking(conn, pnr):                     # بتجيب حجز برقمه
    row = conn.execute(BOOKING_SELECT + " WHERE b.pnr = ?", (pnr,)).fetchone()   # ابحث
    return None if row is None else row_to_booking(row)            # رجّع الحجز أو None


def booked_seat_ids(conn, flight_number):       # المقاعد المحجوزة فعلا في رحلة (من غير الملغي)
    rows = conn.execute("SELECT seat_id FROM bookings WHERE flight_number = ? AND status != 'Cancelled'",
                        (flight_number,)).fetchall()                # هات المقاعد
    return {r["seat_id"] for r in rows}         # رجّعها كمجموعة (set)


def passenger_has_active_booking(conn, flight_number, passport_number):    # هل المسافر معاه حجز فعال على الرحلة؟
    row = conn.execute(
        "SELECT 1 FROM bookings b JOIN passengers p ON p.passenger_id = b.passenger_id "
        "WHERE b.flight_number = ? AND p.passport_number = ? AND b.status != 'Cancelled'",
        (flight_number, passport_number)).fetchone()                # دوّر
    return row is not None                      # True لو لقينا


def update_booking(conn, pnr, status, paid, refund):    # بتعدل حالة الحجز
    conn.execute("UPDATE bookings SET status = ?, paid = ?, refund = ? WHERE pnr = ?",
                 (status, int(paid), refund, pnr))  # حدّث الصف


def list_bookings(conn, limit=100):             # آخر الحجوزات
    rows = conn.execute(BOOKING_SELECT + " ORDER BY b.created_at DESC, b.pnr LIMIT ?", (limit,)).fetchall()   # هاتهم
    return [row_to_booking(row) for row in rows]                    # حوّلهم لـ Objects