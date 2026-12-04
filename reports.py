# ===== reports.py =====
# تقارير لوحة الأدمن: الأرقام اللي بتظهر في Dashboard
from datetime import datetime                   # الوقت الحالي
import database as db                           # قاعدة البيانات
from utils import DATE_FORMAT                   # شكل التاريخ


def dashboard_summary():                        # الأرقام الأربعة الرئيسية
    now = datetime.now().strftime(DATE_FORMAT)  # الوقت الحالي كنص
    with db.get_connection() as conn:           # افتح اتصال
        total_bookings = conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE status != 'Cancelled'").fetchone()[0]  # الحجوزات الفعالة
        revenue = conn.execute(
            "SELECT COALESCE(SUM(CASE WHEN paid = 1 THEN fare + seat_price + tax ELSE 0 END), 0) "
            "- COALESCE(SUM(refund), 0) FROM bookings").fetchone()[0]       # الإيرادات = المدفوع - المسترد
        active_flights = conn.execute(
            "SELECT COUNT(*) FROM flights WHERE departure > ?", (now,)).fetchone()[0]   # الرحلات القادمة
        passengers = conn.execute(
            "SELECT COUNT(DISTINCT passenger_id) FROM bookings WHERE status != 'Cancelled'").fetchone()[0]  # عدد المسافرين
    return {"total_bookings": total_bookings, "revenue": round(revenue, 2),
            "active_flights": active_flights, "passengers": passengers}     # رجّعهم في قاموس


def bookings_by_class():                        # توزيع الحجوزات على الدرجات
    with db.get_connection() as conn:           # افتح اتصال
        rows = conn.execute("SELECT seat_class, COUNT(*) AS n FROM bookings "
                            "WHERE status != 'Cancelled' GROUP BY seat_class").fetchall()   # جمّع بالدرجة
    return {r["seat_class"]: r["n"] for r in rows}      # قاموس: الدرجة والعدد


def bookings_per_day(days=7):                   # عدد الحجوزات في آخر أيام (للرسم البياني)
    with db.get_connection() as conn:           # افتح اتصال
        rows = conn.execute("SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS n FROM bookings "
                            "WHERE status != 'Cancelled' GROUP BY day ORDER BY day DESC LIMIT ?",
                            (days,)).fetchall() # جمّع باليوم وخد آخر أيام
    return {r["day"]: r["n"] for r in reversed(rows)}   # رتّبهم من الأقدم للأحدث


def recent_reservations(limit=10):              # جدول آخر الحجوزات
    with db.get_connection() as conn:           # افتح اتصال
        rows = conn.execute(
            "SELECT b.pnr, p.name, b.flight_number, f.origin, f.destination, b.status, "
            "(b.fare + b.seat_price + b.tax) AS total FROM bookings b "
            "JOIN passengers p ON p.passenger_id = b.passenger_id "
            "JOIN flights f ON f.flight_number = b.flight_number "
            "ORDER BY b.created_at DESC, b.pnr LIMIT ?", (limit,)).fetchall()   # اربط الجداول وهات آخر الحجوزات
    return [{"pnr": r["pnr"], "passenger": r["name"], "flight": r["flight_number"],
             "route": f"{r['origin']}-{r['destination']}", "status": r["status"],
             "total": round(r["total"], 2)} for r in rows]      # رجّعهم كقايمة قواميس