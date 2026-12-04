# ===== test_all.py =====
# اختبارات تلقائية: بتتأكد إن كل جزء في المشروع شغال صح. التشغيل: python test_all.py
import os                                       # للتعامل مع الملفات
import tempfile                                 # لعمل ملف قاعدة بيانات مؤقت
import unittest                                 # مكتبة الاختبارات الجاهزة
from datetime import datetime, timedelta        # للتواريخ
import database as db                           # قاعدة البيانات
import booking                                  # منطق الحجز
import billing                                  # الأسعار
import reports                                  # التقارير
from models import Aircraft, Flight, Passenger  # القوالب
from utils import format_datetime               # تنسيق التاريخ


def future(days, hour=10, minute=0):            # بتعمل تاريخ في المستقبل كنص
    moment = (datetime.now() + timedelta(days=days)).replace(hour=hour, minute=minute, second=0, microsecond=0)
    return format_datetime(moment)              # رجّعه كنص


class ModelTests(unittest.TestCase):            # اختبارات القوالب
    def test_aircraft_valid(self):              # طيارة صح
        plane = Aircraft("A1", "Boeing", 224)   # 224 = 28 صف × 8
        self.assertEqual(plane.rows, 28)        # لازم 28 صف

    def test_aircraft_rejects_bad_seats(self):  # طيارة بمقاعد غلط
        for bad in ("180", -5, 0, 10.5, True):  # نص وسالب وصفر وعشري وbool
            with self.assertRaises(ValueError): # لازم يرفع ValueError
                Aircraft("A1", "Boeing", bad)

    def test_aircraft_incomplete_rows(self):    # مقاعد مش بتكمل صفوف
        with self.assertRaises(ValueError):
            Aircraft("A1", "Boeing", 180)       # 180 مش بتتقسم على 8

    def test_passenger_cleans_text(self):       # المسافر بينضف الاسم
        self.assertEqual(Passenger("  Sara  ", "x1").name, "Sara")

    def test_passenger_rejects_bad_input(self): # مسافر ببيانات غلط
        for name, passport in ((123, "P1"), ("   ", "P1"), ("Ali", ""), ("Ali", None)):
            with self.assertRaises(ValueError):
                Passenger(name, passport)

    def test_flight_rules(self):                # قواعد الرحلة
        plane = Aircraft("A1", "Boeing", 224)
        with self.assertRaises(ValueError):     # نفس المطار
            Flight("T1", "X", "CAI", "CAI", future(1), future(2), plane, 100)
        with self.assertRaises(ValueError):     # الوصول قبل الإقلاع
            Flight("T1", "X", "CAI", "DXB", future(2), future(1), plane, 100)
        with self.assertRaises(ValueError):     # سعر سالب
            Flight("T1", "X", "CAI", "DXB", future(1), future(2), plane, -1)
        with self.assertRaises(ValueError):     # توقف من غير مطار
            Flight("T1", "X", "CAI", "DXB", future(1), future(2), plane, 100, 1, "")


class BookingTests(unittest.TestCase):          # اختبارات المنطق والقاعدة
    def setUp(self):                            # بتتنفذ قبل كل اختبار
        handle, self.path = tempfile.mkstemp(suffix=".db")     # ملف مؤقت
        os.close(handle)                        # اقفله (SQLite هيفتحه)
        db.DB_PATH = self.path                  # خلّي المشروع يستخدمه
        db.init_db()                            # اعمل الجداول
        booking.register_aircraft("A1", "Boeing", 224, 8, 7)   # طيارة
        booking.register_aircraft("A2", "Airbus", 160, 8, 4)   # طيارة تانية
        booking.schedule_flight("T1", "ECU SkyWay", "CAI", "DXB", future(10, 8), future(10, 11), "A1", 300)
        booking.schedule_flight("T2", "Nile Wings", "CAI", "DXB", future(10, 9), future(10, 12), "A2", 200, 1, "DOH")

    def tearDown(self):                         # بتتنفذ بعد كل اختبار
        os.remove(self.path)                    # امسح الملف المؤقت

    def test_aircraft_conflict(self):           # طيارة في رحلتين في نفس الوقت
        with self.assertRaises(ValueError):
            booking.schedule_flight("T3", "X", "CAI", "LHR", future(10, 10), future(10, 14), "A1", 100)

    def test_turnaround_gap(self):              # لازم فاصل ساعة بين رحلتين
        with self.assertRaises(ValueError):     # بعد الوصول بنص ساعة بس
            booking.schedule_flight("T3", "X", "DXB", "CAI", future(10, 11, 30), future(10, 15), "A1", 100)
        booking.schedule_flight("T4", "X", "DXB", "CAI", future(10, 12, 30), future(10, 16), "A1", 100)

    def test_duplicate_flight_number(self):     # رقم رحلة مكرر
        with self.assertRaises(ValueError):
            booking.schedule_flight("T1", "X", "CAI", "LHR", future(20), future(21), "A2", 100)

    def test_book_and_no_double_booking(self):  # مقعد متحجزش مرتين
        booking.book_seats("T1", [("Ali", "P1", "12A")])
        with self.assertRaises(ValueError):
            booking.book_seats("T1", [("Sara", "P2", "12A")])

    def test_invalid_seat(self):                # مقعد مش موجود
        for seat in ("99Z", "12J", "0A", "A"):
            with self.assertRaises(ValueError):
                booking.book_seats("T1", [("Ali", "P1", seat)])

    def test_same_passenger_twice(self):        # نفس الجواز مرتين على نفس الرحلة
        booking.book_seats("T1", [("Ali", "P1", "1A")])
        with self.assertRaises(ValueError):
            booking.book_seats("T1", [("Ali", "P1", "1B")])

    def test_group_booking_is_all_or_nothing(self):     # لو واحد فشل، الكل يتلغي
        with self.assertRaises(ValueError):
            booking.book_seats("T1", [("Ali", "P1", "1A"), ("Sara", "P2", "ZZZ")])
        _, seats = booking.get_seat_map("T1")
        self.assertFalse(any(s.is_booked for s in seats))   # ولا مقعد اتحجز

    def test_status_flow(self):                 # Pending ثم Confirmed
        b = booking.book_seats("T1", [("Ali", "P1", "5C")])[0]
        self.assertEqual(b.status, "Pending")
        self.assertEqual(booking.pay_booking(b.pnr).status, "Confirmed")
        with self.assertRaises(ValueError):     # دفع مرتين
            booking.pay_booking(b.pnr)

    def test_cancel_frees_seat_and_refunds(self):       # الإلغاء بيفضّي المقعد ويرجّع فلوس
        b = booking.book_seats("T1", [("Ali", "P1", "5C")])[0]
        booking.pay_booking(b.pnr)
        refund = booking.cancel_booking(b.pnr)  # الرحلة بعد 10 أيام: استرداد 90%
        self.assertAlmostEqual(refund, round(b.total() * 0.9, 2))
        booking.book_seats("T1", [("Sara", "P2", "5C")])    # المقعد اتحرر
        with self.assertRaises(ValueError):     # إلغاء مرتين
            booking.cancel_booking(b.pnr)

    def test_unpaid_cancel_has_no_refund(self):         # إلغاء حجز لسه مدفعش
        b = booking.book_seats("T1", [("Ali", "P1", "5C")])[0]
        self.assertEqual(booking.cancel_booking(b.pnr), 0.0)

    def test_refund_by_time(self):              # الاسترداد حسب الوقت المتبقي
        self.assertEqual(billing.refund_amount(100, 72), 90.0)
        self.assertEqual(billing.refund_amount(100, 30), 50.0)
        self.assertEqual(billing.refund_amount(100, 5), 0.0)

    def test_dynamic_pricing(self):             # السعر بيزيد مع الامتلاء
        self.assertEqual(billing.occupancy_factor(10, 100), 1.0)
        self.assertEqual(billing.occupancy_factor(50, 100), 1.15)
        self.assertEqual(billing.occupancy_factor(80, 100), 1.30)

    def test_business_costs_more(self):         # البيزنس أغلى
        eco = billing.calculate_fare(300, "Economy", 0, 224)
        biz = billing.calculate_fare(300, "Business", 0, 224)
        self.assertGreater(biz, eco)

    def test_search_filter_and_sort(self):      # البحث والفلترة والترتيب
        by_price = booking.search_flights("cai", "dxb", sort_by="price")
        self.assertEqual([r["flight"].flight_number for r in by_price], ["T2", "T1"])   # T2 أرخص
        direct = booking.search_flights("CAI", "DXB", stops=0)
        self.assertEqual([r["flight"].flight_number for r in direct], ["T1"])
        cheap = booking.search_flights("CAI", "DXB", max_price=250)
        self.assertEqual([r["flight"].flight_number for r in cheap], ["T2"])
        self.assertEqual(booking.search_flights("CAI", "LHR"), [])   # مفيش رحلات
        with self.assertRaises(ValueError):     # ترتيب غلط
            booking.search_flights(sort_by="color")

    def test_invoice_total(self):               # الفاتورة والإجمالي
        b = booking.book_seats("T1", [("Ali", "P1", "1A")])[0]    # بيزنس
        invoice = booking.get_invoice(b.pnr)
        self.assertAlmostEqual(invoice.total(), b.fare + b.tax + b.seat_price)
        self.assertIn(b.pnr, str(invoice))      # الفاتورة فيها رقم الحجز

    def test_reports(self):                     # التقارير
        a = booking.book_seats("T1", [("Ali", "P1", "1A")])[0]
        booking.book_seats("T1", [("Sara", "P2", "20B")])
        booking.pay_booking(a.pnr)
        summary = reports.dashboard_summary()
        self.assertEqual(summary["total_bookings"], 2)
        self.assertEqual(summary["passengers"], 2)
        self.assertEqual(summary["active_flights"], 2)
        self.assertAlmostEqual(summary["revenue"], a.total())   # المدفوع بس
        self.assertEqual(reports.bookings_by_class(), {"Business": 1, "Economy": 1})
        self.assertEqual(len(reports.recent_reservations()), 2)

    def test_past_flight_rejected(self):        # مفيش حجز على رحلة قلعت
        booking.register_aircraft("A3", "Old", 160, 8, 4)
        booking.schedule_flight("T9", "X", "CAI", "DXB", future(-3, 8), future(-3, 11), "A3", 100)
        with self.assertRaises(ValueError):
            booking.book_seats("T9", [("Ali", "P1", "1A")])


if __name__ == "__main__":                      # لو الملف ده اتشغل مباشرة
    unittest.main(verbosity=2)                  # شغّل كل الاختبارات