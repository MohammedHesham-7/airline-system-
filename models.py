# ===== models.py =====
# القوالب (Classes) بتاعة المشروع: الطيارة، المقعد، الرحلة، المسافر، الحجز
from datetime import datetime                   # عشان نسجل وقت الحجز
from utils import (clean_text, positive_int, non_negative_int, positive_number,
                   airport_code, parse_datetime, format_datetime, DATE_FORMAT)   # دوال التحقق اللي عملناها

BOOKING_STATUSES = ("Pending", "Confirmed", "Cancelled")    # حالات الحجز المسموحة
SEAT_CLASSES = ("Business", "Economy")          # درجات المقاعد المسموحة
SEAT_LETTERS = "ABCDEFGH"                       # حروف المقاعد (4 يمين و4 شمال = 8)


class Aircraft:                                 # قالب الطيارة
    def __init__(self, aircraft_id, model, total_seats, seats_per_row=8, business_rows=7):
        self.aircraft_id = clean_text(aircraft_id, "Aircraft ID")      # رقم الطيارة
        self.model = clean_text(model, "Model")                        # موديل الطيارة
        self.total_seats = positive_int(total_seats, "Total seats")    # إجمالي المقاعد (رقم صحيح موجب)
        self.seats_per_row = positive_int(seats_per_row, "Seats per row")   # عدد المقاعد في الصف
        if self.seats_per_row > len(SEAT_LETTERS):                     # لو أكتر من 8
            raise ValueError("Seats per row cannot exceed 8")          # ارفع إنذار
        if self.total_seats % self.seats_per_row != 0:                 # لو المقاعد مش بتكمّل صفوف كاملة
            raise ValueError("Total seats must fill complete rows")    # ارفع إنذار
        self.rows = self.total_seats // self.seats_per_row             # عدد الصفوف (القسمة الصحيحة)
        self.business_rows = non_negative_int(business_rows, "Business rows")   # عدد صفوف البيزنس
        if self.business_rows > self.rows:                             # لو صفوف البيزنس أكتر من كل الصفوف
            raise ValueError("Business rows cannot exceed total rows")     # ارفع إنذار

    def class_of_row(self, row):                # بترجّع درجة الصف (بيزنس ولا إيكونومي)
        return "Business" if row <= self.business_rows else "Economy"      # أول صفوف بيزنس والباقي إيكونومي

    def seat_letters(self):                     # بترجّع حروف المقاعد المستخدمة في الصف
        return SEAT_LETTERS[:self.seats_per_row]    # مثلا ABCDEFGH

    def __str__(self):                          # شكل الطباعة
        return f"Aircraft {self.aircraft_id} - {self.model} - {self.total_seats} seats"


class Seat:                                     # قالب المقعد
    def __init__(self, row, letter, seat_class, price, is_booked=False):
        self.row = positive_int(row, "Row")                            # رقم الصف
        self.letter = clean_text(letter, "Seat letter").upper()        # حرف المقعد بحروف كبيرة
        if len(self.letter) != 1 or self.letter not in SEAT_LETTERS:   # لازم حرف واحد من A لـ H
            raise ValueError("Seat letter must be one letter from A to H")     # ارفع إنذار
        if seat_class not in SEAT_CLASSES:                             # الدرجة لازم تكون من المسموح
            raise ValueError("Seat class must be Business or Economy")         # ارفع إنذار
        self.seat_class = seat_class                                   # درجة المقعد
        self.price = positive_number(price, "Seat price")              # سعر اختيار المقعد
        self.is_booked = bool(is_booked)                               # محجوز ولا لأ
        self.seat_id = f"{self.row}{self.letter}"                      # رقم المقعد زي 12A

    def __str__(self):                          # شكل الطباعة
        state = "Booked" if self.is_booked else "Available"            # الحالة كنص
        return f"{self.seat_id} ({self.seat_class}, ${self.price:.2f}) - {state}"


class Flight:                                   # قالب الرحلة
    def __init__(self, flight_number, airline, origin, destination,
                 departure_time, arrival_time, aircraft, base_price, stops=0, via=""):
        self.origin = airport_code(origin, "Origin")                   # مطار الإقلاع
        self.destination = airport_code(destination, "Destination")   # مطار الوصول
        if self.origin == self.destination:                            # لو الاتنين نفس المطار
            raise ValueError("Origin and destination cannot be the same")      # ارفع إنذار
        self.flight_number = clean_text(flight_number, "Flight number").upper()    # رقم الرحلة
        self.airline = clean_text(airline, "Airline")                  # اسم الشركة
        self.departure_time = parse_datetime(departure_time, "Departure time")     # وقت الإقلاع
        self.arrival_time = parse_datetime(arrival_time, "Arrival time")           # وقت الوصول
        if self.arrival_time <= self.departure_time:                   # لو الوصول قبل الإقلاع
            raise ValueError("Arrival must be after departure")        # ارفع إنذار
        if not isinstance(aircraft, Aircraft):                         # لازم تكون Object من Aircraft
            raise ValueError("Aircraft must be an Aircraft object")    # ارفع إنذار
        self.aircraft = aircraft                                       # الطيارة اللي هتنفذ الرحلة
        self.base_price = positive_number(base_price, "Base price")    # السعر الأساسي
        self.stops = non_negative_int(stops, "Stops")                  # عدد التوقفات
        if not isinstance(via, str):                                   # via لازم نص
            raise ValueError("Via must be text")                       # ارفع إنذار
        self.via = via.strip().upper()                                 # مطار التوقف (لو في)
        if self.stops > 0 and self.via == "":                          # توقف من غير ما نعرف فين
            raise ValueError("A flight with stops needs a via airport")    # ارفع إنذار
        if self.stops == 0:                                            # رحلة مباشرة
            self.via = ""                                              # مفيش توقف

    def duration_minutes(self):                 # مدة الرحلة بالدقايق
        return int((self.arrival_time - self.departure_time).total_seconds() // 60)    # الفرق بين الوقتين

    def duration_text(self):                    # مدة الرحلة كنص زي 3h 10m
        minutes = self.duration_minutes()       # هات الدقايق
        return f"{minutes // 60}h {minutes % 60:02d}m"                 # ساعات ودقايق

    def stops_text(self):                       # وصف التوقفات
        return "Direct" if self.stops == 0 else f"{self.stops} stop via {self.via}"   # مباشر أو بتوقف

    def __str__(self):                          # شكل الطباعة
        return (f"{self.flight_number} | {self.airline} | {self.origin} -> {self.destination} | "
                f"{format_datetime(self.departure_time)} | {self.duration_text()} | {self.stops_text()}")


class Passenger:                                # قالب المسافر
    def __init__(self, name, passport_number):
        self.name = clean_text(name, "Name")                           # الاسم (نص مش فاضي)
        self.passport_number = clean_text(passport_number, "Passport number").upper()   # رقم الجواز

    def __str__(self):                          # شكل الطباعة
        return f"Passenger: {self.name} | Passport: {self.passport_number}"


class Booking:                                  # قالب الحجز (حجز مقعد واحد لمسافر واحد)
    def __init__(self, pnr, flight_number, passenger, seat_id, seat_class,
                 fare, seat_price, tax, status="Pending", created_at=None, paid=False, refund=0.0):
        self.pnr = clean_text(pnr, "PNR").upper()                      # رقم الحجز
        self.flight_number = clean_text(flight_number, "Flight number").upper()    # رقم الرحلة
        if not isinstance(passenger, Passenger):                       # لازم Object من Passenger
            raise ValueError("Passenger must be a Passenger object")   # ارفع إنذار
        self.passenger = passenger                                     # المسافر
        self.seat_id = clean_text(seat_id, "Seat ID").upper()          # رقم المقعد
        if seat_class not in SEAT_CLASSES:                             # الدرجة لازم تكون صح
            raise ValueError("Seat class must be Business or Economy")         # ارفع إنذار
        self.seat_class = seat_class                                   # درجة الحجز
        self.fare = positive_number(fare, "Fare")                      # أجرة الرحلة
        self.seat_price = positive_number(seat_price, "Seat price")    # سعر المقعد
        self.tax = positive_number(tax, "Tax")                         # الضريبة
        if status not in BOOKING_STATUSES:                             # الحالة لازم تكون من المسموح
            raise ValueError("Status must be Pending, Confirmed or Cancelled")     # ارفع إنذار
        self.status = status                                           # حالة الحجز
        self.created_at = created_at or datetime.now().strftime(DATE_FORMAT)   # وقت الحجز (الوقت الحالي لو مش متحدد)
        self.paid = bool(paid)                                         # اتدفع ولا لأ
        self.refund = float(refund)                                    # المبلغ المسترد لو اتلغى

    def total(self):                            # الإجمالي = الأجرة + المقعد + الضريبة
        return round(self.fare + self.seat_price + self.tax, 2)        # مقرّب لرقمين عشريين

    def __str__(self):                          # شكل الطباعة
        return (f"{self.pnr} | {self.passenger.name} | {self.flight_number} | seat {self.seat_id} | "
                f"{self.status} | ${self.total():.2f}")