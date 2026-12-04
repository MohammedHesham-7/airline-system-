# ===== main.py =====
# نقطة تشغيل المشروع: قايمة في الـ Terminal بتربط كل الملفات ببعض
import booking                                  # منطق الحجز
import reports                                  # تقارير الأدمن
import seed_data                                # بيانات تجريبية
import database as db                           # قاعدة البيانات
from utils import ask_text, ask_int, format_datetime    # دوال الإدخال والتنسيق


def show_flights(results):                      # بتطبع نتايج البحث
    if not results:                             # لو مفيش نتايج
        print("No flights found.")              # قوله
        return                                  # اخرج
    for r in results:                           # لكل نتيجة
        f = r["flight"]                         # الرحلة
        print(f"{f.flight_number:<6} {f.airline:<16} {format_datetime(f.departure_time)}  "
              f"{f.duration_text():<7} {f.stops_text():<14} from ${r['price']:>7.2f}  "
              f"({r['available']} seats left)")    # سطر واحد لكل رحلة


def print_seat_map(flight, seats):              # بتطبع خريطة المقاعد في الـ Terminal
    letters = flight.aircraft.seat_letters()    # حروف المقاعد
    half = len(letters) // 2                    # نص الصف (ممر في النص)
    print(f"\nSeat map for {flight.flight_number} ({flight.aircraft.model})   X = booked")
    print("Row  " + " ".join(letters[:half]) + "   " + " ".join(letters[half:]))   # عناوين الحروف
    by_row = {}                                 # قاموس: الصف ومقاعده
    for seat in seats:                          # لكل مقعد
        by_row.setdefault(seat.row, []).append(seat)        # ضيفه لصفه
    for row, row_seats in by_row.items():       # لكل صف
        marks = ["X" if s.is_booked else s.letter for s in row_seats]   # X لو محجوز وإلا الحرف
        label = "B" if row_seats[0].seat_class == "Business" else "E"   # B بيزنس وE إيكونومي
        print(f"{row:>2}{label}  " + " ".join(marks[:half]) + "   " + " ".join(marks[half:]))


def menu_search():                              # 1) بحث عن رحلات
    origin = ask_text("From (e.g. CAI): ")      # من
    destination = ask_text("To (e.g. DXB): ")   # إلى
    sort_by = ask_text("Sort by price/duration/departure [price]: ") or "price"     # الترتيب
    show_flights(booking.search_flights(origin, destination, sort_by=sort_by))      # اعرض النتايج


def menu_seat_map():                            # 2) خريطة المقاعد
    flight, seats = booking.get_seat_map(ask_text("Flight number: "))   # هات الخريطة
    print_seat_map(flight, seats)               # اطبعها


def menu_book():                                # 3) حجز مقاعد
    number = ask_text("Flight number: ")        # رقم الرحلة
    flight, seats = booking.get_seat_map(number)    # الخريطة
    print_seat_map(flight, seats)               # اطبعها عشان يختار
    count = ask_int("How many passengers? ", minimum=1)     # عدد المسافرين
    items = []                                  # قايمة (اسم، جواز، مقعد)
    for i in range(1, count + 1):               # لكل مسافر
        name = ask_text(f"Passenger {i} name: ")            # الاسم
        passport = ask_text(f"Passenger {i} passport: ")    # الجواز
        seat = ask_text(f"Passenger {i} seat (e.g. 12A): ") # المقعد
        items.append((name, passport, seat))    # ضيفهم
    for b in booking.book_seats(number, items): # احجز واطبع كل حجز
        print("Booked:", b)                     # رقم الحجز والتفاصيل
    print("Use option 4 to pay for each booking.")


def menu_pay():                                 # 4) دفع حجز (تجريبي)
    print("Paid:", booking.pay_booking(ask_text("PNR: ")))      # ادفع واطبع الحجز


def menu_cancel():                              # 5) إلغاء حجز
    refund = booking.cancel_booking(ask_text("PNR: "))          # ألغي
    print(f"Cancelled. Refund: ${refund:.2f}")  # اطبع المسترد


def menu_invoice():                             # 6) فاتورة
    print(booking.get_invoice(ask_text("PNR: "))) # اطبع الفاتورة


def menu_admin():                               # 7) لوحة الأدمن
    s = reports.dashboard_summary()             # الأرقام الرئيسية
    print(f"\nBookings: {s['total_bookings']} | Revenue: ${s['revenue']:.2f} | "
          f"Active flights: {s['active_flights']} | Passengers: {s['passengers']}")
    print("By class:", reports.bookings_by_class())     # توزيع الدرجات
    print("Per day :", reports.bookings_per_day())      # الحجوزات اليومية
    print("\nRecent reservations:")                     # آخر الحجوزات
    for r in reports.recent_reservations():
        print(f"{r['pnr']:<9} {r['passenger']:<14} {r['flight']:<6} {r['route']:<8} "
              f"{r['status']:<10} ${r['total']:>8.2f}")


ACTIONS = {"1": menu_search, "2": menu_seat_map, "3": menu_book, "4": menu_pay,
           "5": menu_cancel, "6": menu_invoice, "7": menu_admin}    # كل رقم بيشغّل دالة


def main():                                     # الدالة الرئيسية
    db.init_db()                                # جهّز القاعدة
    if seed_data.seed_if_empty():               # لو دي أول مرة
        print("Demo data created.")             # قوله
    while True:                                 # كرر القايمة لحد ما يخرج
        print("\n===== ECU SkyWay =====")
        print("1 Search flights   2 Seat map   3 Book seats   4 Pay")
        print("5 Cancel booking   6 Invoice    7 Admin report  0 Exit")
        choice = ask_text("Choose: ")           # اختياره
        if choice == "0":                       # خروج
            print("Goodbye!")
            break                               # اخرج من اللوب
        action = ACTIONS.get(choice)            # هات الدالة المناسبة
        if action is None:                      # اختيار غلط
            print("Invalid choice.")
            continue                            # اسأله تاني
        try:                                    # جرّب تنفذ
            action()                            # شغّل الدالة
        except ValueError as error:             # أخطاء البيانات اللي إحنا رفعناها
            print("Error:", error)              # اطبع رسالة واضحة
        except Exception as error:              # أي غلط غير متوقع
            print("Unexpected error:", error)   # البرنامج مايقعش


if __name__ == "__main__":                      # لو الملف ده اللي اتشغل مباشرة
    main()                                      # شغّل البرنامج