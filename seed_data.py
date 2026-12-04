# ===== seed_data.py =====
# بيانات تجريبية للعرض: نفس الرحلات اللي في الواجهة (ES101 وNW204 ...)
from datetime import datetime, timedelta        # عشان التواريخ تبقى دايما في المستقبل
import database as db                           # قاعدة البيانات
import booking                                  # منطق الحجز
from utils import format_datetime               # تنسيق التاريخ


def at(day, hhmm):                              # بيعمل تاريخ ووقت نصي: يوم الرحلة + الساعة
    hour, minute = hhmm.split(":")              # افصل الساعة عن الدقيقة
    moment = day.replace(hour=int(hour), minute=int(minute))   # ركّب الوقت على اليوم
    return format_datetime(moment)              # رجّعه كنص بالشكل الموحد


def seed_if_empty():                            # بتضيف البيانات لو القاعدة فاضية
    db.init_db()                                # اتأكد إن الجداول موجودة
    with db.get_connection() as conn:           # افتح اتصال
        if db.list_flights(conn):               # لو في رحلات أصلا
            return False                        # متضيفش حاجة
    day = (datetime.now() + timedelta(days=17)).replace(second=0, microsecond=0)   # بعد 17 يوم من النهارده
    next_day = day + timedelta(days=1)          # اليوم اللي بعده (للرحلة اللي بتوصل بعد نص الليل)

    # الطيارات: A001 وA002 وA003 فيهم 224 مقعد، وA004 وA005 فيهم 160 مقعد
    booking.register_aircraft("A001", "Boeing 737-800", 224, 8, 7)
    booking.register_aircraft("A002", "Boeing 737-800", 224, 8, 7)
    booking.register_aircraft("A003", "Airbus A320", 224, 8, 7)
    booking.register_aircraft("A004", "Airbus A220", 160, 8, 4)
    booking.register_aircraft("A005", "Embraer E190", 160, 8, 4)

    # الرحلات (نفس اللي في صفحة النتايج)
    booking.schedule_flight("ES101", "ECU SkyWay", "CAI", "DXB", at(day, "08:30"), at(day, "11:40"), "A001", 320)
    booking.schedule_flight("NW204", "Nile Wings", "CAI", "DXB", at(day, "13:15"), at(day, "16:30"), "A002", 355)
    booking.schedule_flight("GC310", "Gulf Crest", "CAI", "DXB", at(day, "06:10"), at(day, "11:25"), "A003", 270, 1, "DOH")
    booking.schedule_flight("AT120", "Atlas Air", "CAI", "DXB", at(day, "19:00"), at(day, "22:20"), "A004", 290)
    booking.schedule_flight("PH045", "Pharos Airlines", "CAI", "DXB", at(day, "10:50"), at(day, "16:05"), "A005", 245, 1, "JED")
    booking.schedule_flight("ES215", "ECU SkyWay", "CAI", "DXB", at(day, "22:30"), at(next_day, "01:45"), "A001", 410)

    # حجوزات تجريبية عشان لوحة الأدمن يبقى فيها أرقام
    people = [("Alice Brown", "P1001", "ES101", "1A"), ("David Lee", "P1002", "ES101", "12C"),
              ("Sara Ali", "P1003", "NW204", "9B"), ("Omar Hassan", "P1004", "NW204", "20F"),
              ("Mona Said", "P1005", "GC310", "3D"), ("Youssef Adel", "P1006", "AT120", "15E"),
              ("Laila Nour", "P1007", "PH045", "8A"), ("Karim Fathy", "P1008", "ES215", "2B")]
    for index, (name, passport, flight, seat) in enumerate(people):     # لكل مسافر
        created = booking.book_seats(flight, [(name, passport, seat)])[0]   # احجز له
        if index % 3 != 2:                      # أغلبهم يدفع
            booking.pay_booking(created.pnr)    # ادفع الحجز
    return True                                 # اتضافت البيانات