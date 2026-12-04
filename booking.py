# ===== booking.py =====
# منطق الحجز: جدولة الرحلات، منع التعارض، البحث، الحجز، الدفع، الإلغاء
from datetime import datetime, timedelta        # للتعامل مع الوقت
import database as db                           # ملف قاعدة البيانات
import billing                                  # ملف الأسعار والفواتير
from models import Aircraft, Flight, Passenger, Seat, Booking     # القوالب
from utils import clean_text, generate_pnr, parse_datetime, format_datetime    # دوال مساعدة

TURNAROUND_MINUTES = 60                         # الطيارة محتاجة ساعة بين رحلتين (تنضيف وتموين)
SORT_OPTIONS = ("price", "duration", "departure")   # طرق الترتيب المسموحة


# ---------- تسجيل الطيارات والرحلات ----------
def register_aircraft(aircraft_id, model, total_seats, seats_per_row=8, business_rows=7):
    aircraft = Aircraft(aircraft_id, model, total_seats, seats_per_row, business_rows)   # ابني الطيارة (بتتحقق من البيانات)
    with db.get_connection() as conn:           # افتح اتصال
        if db.get_aircraft(conn, aircraft.aircraft_id) is not None:     # لو موجودة قبل كده
            raise ValueError(f"Aircraft {aircraft.aircraft_id} already exists")     # ارفع إنذار
        db.insert_aircraft(conn, aircraft)      # احفظها
    return aircraft                             # رجّعها


def times_overlap(new_dep, new_arr, old_dep, old_arr):      # هل رحلتين متعارضين في الوقت؟
    gap = timedelta(minutes=TURNAROUND_MINUTES)             # الفاصل المطلوب بين رحلتين
    return new_dep < old_arr + gap and new_arr + gap > old_dep      # شرط التداخل مع حساب الفاصل


def schedule_flight(flight_number, airline, origin, destination, departure, arrival,
                    aircraft_id, base_price, stops=0, via=""):
    with db.get_connection() as conn:           # افتح اتصال
        aircraft = db.get_aircraft(conn, clean_text(aircraft_id, "Aircraft ID"))   # هات الطيارة
        if aircraft is None:                    # لو مش موجودة
            raise ValueError("Aircraft not found")      # ارفع إنذار
        flight = Flight(flight_number, airline, origin, destination, departure,
                        arrival, aircraft, base_price, stops, via)  # ابني الرحلة (بتتحقق من البيانات)
        if db.get_flight(conn, flight.flight_number) is not None:   # لو رقم الرحلة مكرر
            raise ValueError(f"Flight {flight.flight_number} already exists")      # ارفع إنذار
        for number, dep, arr in db.flights_for_aircraft(conn, aircraft.aircraft_id):   # لكل رحلة تانية لنفس الطيارة
            if times_overlap(flight.departure_time, flight.arrival_time,
                             parse_datetime(dep, "dep"), parse_datetime(arr, "arr")):  # لو متعارضة
                raise ValueError(f"Aircraft {aircraft.aircraft_id} is already busy with flight {number} at that time")
        db.insert_flight(conn, flight)          # احفظ الرحلة
    return flight                               # رجّعها


# ---------- خريطة المقاعد ----------
def build_seat_map(flight, booked_ids):         # بتبني قايمة كل مقاعد الطيارة
    aircraft = flight.aircraft                  # الطيارة
    seats = []                                  # قايمة فاضية
    for row in range(1, aircraft.rows + 1):     # لكل صف من 1 لآخر صف
        seat_class = aircraft.class_of_row(row)             # درجة الصف
        for letter in aircraft.seat_letters():  # لكل حرف مقعد
            seat = Seat(row, letter, seat_class, billing.seat_price(seat_class))    # ابني المقعد
            seat.is_booked = seat.seat_id in booked_ids     # محجوز لو موجود في المجموعة
            seats.append(seat)                  # ضيفه للقايمة
    return seats                                # رجّع القايمة


def get_seat_map(flight_number):                # خريطة مقاعد رحلة معينة
    flight_number = clean_text(flight_number, "Flight number").upper()      # نضّف الرقم
    with db.get_connection() as conn:           # افتح اتصال
        flight = db.get_flight(conn, flight_number)         # هات الرحلة
        if flight is None:                      # لو مش موجودة
            raise ValueError("Flight not found")            # ارفع إنذار
        booked = db.booked_seat_ids(conn, flight_number)    # المقاعد المحجوزة
    return flight, build_seat_map(flight, booked)           # رجّع الرحلة والمقاعد


# ---------- البحث ----------
def search_flights(origin=None, destination=None, date=None, max_price=None,
                   stops=None, airline=None, sort_by="price"):
    if sort_by not in SORT_OPTIONS:             # لو طريقة الترتيب غلط
        raise ValueError(f"Sort must be one of: {', '.join(SORT_OPTIONS)}")     # ارفع إنذار
    results = []                                # قايمة النتايج
    with db.get_connection() as conn:           # افتح اتصال
        for flight in db.list_flights(conn):    # لكل رحلة
            if origin and flight.origin != origin.strip().upper():          # فلتر المطار
                continue                        # تخطّى
            if destination and flight.destination != destination.strip().upper():
                continue                        # تخطّى
            if date and format_datetime(flight.departure_time)[:10] != date.strip():    # فلتر اليوم
                continue                        # تخطّى
            if stops is not None and flight.stops != stops:                 # فلتر التوقفات
                continue                        # تخطّى
            if airline and flight.airline.lower() != airline.strip().lower():           # فلتر الشركة
                continue                        # تخطّى
            booked = len(db.booked_seat_ids(conn, flight.flight_number))    # عدد المقاعد المحجوزة
            total = flight.aircraft.total_seats                             # إجمالي المقاعد
            price = billing.calculate_fare(flight.base_price, "Economy", booked, total)  # السعر الحالي (بيتغير بالامتلاء)
            if max_price is not None and price > max_price:                 # فلتر السعر
                continue                        # تخطّى
            results.append({"flight": flight, "price": price, "booked": booked,
                            "available": total - booked})                   # ضيف النتيجة
    keys = {"price": lambda r: r["price"],                                  # الترتيب بالسعر
            "duration": lambda r: r["flight"].duration_minutes(),           # بالمدة
            "departure": lambda r: r["flight"].departure_time}              # بوقت الإقلاع
    results.sort(key=keys[sort_by])             # رتّب النتايج
    return results                              # رجّعها


# ---------- الحجز ----------
def new_pnr(conn):                              # بتولّد رقم حجز مش مستخدم
    while True:                                 # كرر لحد ما نلاقي رقم جديد
        pnr = generate_pnr()                    # ولّد رقم
        if db.get_booking(conn, pnr) is None:   # لو مش موجود
            return pnr                          # استخدمه


def book_seats(flight_number, items):           # بتحجز كذا مقعد مرة واحدة: items = [(name, passport, seat_id), ...]
    if not isinstance(items, list) or len(items) == 0:      # لازم قايمة مش فاضية
        raise ValueError("Select at least one seat")        # ارفع إنذار
    flight_number = clean_text(flight_number, "Flight number").upper()      # نضّف الرقم
    created = []                                # الحجوزات اللي اتعملت
    with db.get_connection() as conn:           # كل ده في عملية واحدة: يا كله يتحفظ يا ولا حاجة
        flight = db.get_flight(conn, flight_number)         # هات الرحلة
        if flight is None:                      # لو مش موجودة
            raise ValueError("Flight not found")            # ارفع إنذار
        if flight.departure_time <= datetime.now():         # لو الرحلة قلعت خلاص
            raise ValueError("This flight has already departed")    # ارفع إنذار
        all_seats = {s.seat_id: s for s in build_seat_map(flight, set())}   # كل مقاعد الطيارة بأرقامها
        booked_ids = db.booked_seat_ids(conn, flight_number)    # المحجوز فعلا
        booked_count = len(booked_ids)          # عددهم (بنحسب عليه السعر)
        used_seats, used_passports = set(), set()   # عشان نمنع التكرار جوه نفس الطلب
        for item in items:                      # لكل مسافر في الطلب
            if not isinstance(item, (tuple, list)) or len(item) != 3:   # لازم (اسم، جواز، مقعد)
                raise ValueError("Each item must be (name, passport, seat)")    # ارفع إنذار
            name, passport, seat_id = item      # فك الثلاثة
            passenger = Passenger(name, passport)           # ابني المسافر (بيتحقق من البيانات)
            seat_id = clean_text(seat_id, "Seat ID").upper()    # نضّف رقم المقعد
            if seat_id not in all_seats:        # لو المقعد مش موجود في الطيارة
                raise ValueError(f"Seat {seat_id} does not exist on this flight")   # ارفع إنذار
            if seat_id in booked_ids or seat_id in used_seats:  # لو محجوز أو مكرر
                raise ValueError(f"Seat {seat_id} is already booked")   # ارفع إنذار
            if (passenger.passport_number in used_passports or
                    db.passenger_has_active_booking(conn, flight_number, passenger.passport_number)):
                raise ValueError(f"Passenger {passenger.passport_number} already has a seat on this flight")
            seat = all_seats[seat_id]           # المقعد المطلوب
            fare = billing.calculate_fare(flight.base_price, seat.seat_class,
                                          booked_count, flight.aircraft.total_seats)    # الأجرة
            booking = Booking(new_pnr(conn), flight_number, passenger, seat_id, seat.seat_class,
                              fare, seat.price, billing.calculate_tax(fare))    # ابني الحجز (حالته Pending)
            db.insert_booking(conn, booking, db.find_or_create_passenger(conn, passenger))  # احفظه
            used_seats.add(seat_id)             # سجّل المقعد كمستخدم
            used_passports.add(passenger.passport_number)   # سجّل الجواز كمستخدم
            created.append(booking)             # ضيف الحجز للنتيجة
    return created                              # رجّع الحجوزات


# ---------- الدفع والإلغاء ----------
def pay_booking(pnr):                           # دفع تجريبي: Pending بتبقى Confirmed
    pnr = clean_text(pnr, "PNR").upper()        # نضّف الرقم
    with db.get_connection() as conn:           # افتح اتصال
        booking = db.get_booking(conn, pnr)     # هات الحجز
        if booking is None:                     # لو مش موجود
            raise ValueError("Booking not found")           # ارفع إنذار
        if booking.status == "Cancelled":       # لو ملغي
            raise ValueError("Cannot pay for a cancelled booking")  # ارفع إنذار
        if booking.status == "Confirmed":       # لو مدفوع قبل كده
            raise ValueError("Booking is already paid")     # ارفع إنذار
        db.update_booking(conn, pnr, "Confirmed", True, 0.0)    # حدّث الحالة
        return db.get_booking(conn, pnr)        # رجّع الحجز المحدّث


def cancel_booking(pnr, now=None):              # إلغاء حجز وحساب الاسترداد
    pnr = clean_text(pnr, "PNR").upper()        # نضّف الرقم
    now = now or datetime.now()                 # الوقت الحالي (ممكن نمرره في الاختبار)
    with db.get_connection() as conn:           # افتح اتصال
        booking = db.get_booking(conn, pnr)     # هات الحجز
        if booking is None:                     # لو مش موجود
            raise ValueError("Booking not found")           # ارفع إنذار
        if booking.status == "Cancelled":       # لو ملغي قبل كده
            raise ValueError("Booking is already cancelled")    # ارفع إنذار
        flight = db.get_flight(conn, booking.flight_number)     # هات الرحلة
        hours = (flight.departure_time - now).total_seconds() / 3600    # الساعات المتبقية للرحلة
        if hours <= 0:                          # لو الرحلة قلعت
            raise ValueError("This flight has already departed")    # ارفع إنذار
        refund = billing.refund_amount(booking.total(), hours) if booking.paid else 0.0   # استرداد لو مدفوع بس
        db.update_booking(conn, pnr, "Cancelled", booking.paid, refund)     # سجّل الإلغاء
    return refund                               # رجّع المبلغ المسترد


def get_invoice(pnr):                           # بترجّع فاتورة حجز
    pnr = clean_text(pnr, "PNR").upper()        # نضّف الرقم
    with db.get_connection() as conn:           # افتح اتصال
        booking = db.get_booking(conn, pnr)     # هات الحجز
        if booking is None:                     # لو مش موجود
            raise ValueError("Booking not found")           # ارفع إنذار
        flight = db.get_flight(conn, booking.flight_number)     # هات رحلته
    return billing.Invoice(booking, flight)     # ابني الفاتورة