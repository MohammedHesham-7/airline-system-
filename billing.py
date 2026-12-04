# ===== billing.py =====
# الأسعار والضرايب والاسترداد والفواتير
from utils import TAX_RATE, format_datetime     # نسبة الضريبة ودالة تنسيق التاريخ

SEAT_PRICES = {"Business": 50.0, "Economy": 20.0}           # سعر اختيار المقعد حسب الدرجة
CLASS_MULTIPLIER = {"Business": 1.8, "Economy": 1.0}        # البيزنس أغلى من الإيكونومي بـ 1.8 مرة


def seat_price(seat_class):                     # بترجّع سعر اختيار المقعد
    if seat_class not in SEAT_PRICES:           # لو الدرجة مش معروفة
        raise ValueError("Unknown seat class")  # ارفع إنذار
    return SEAT_PRICES[seat_class]              # رجّع السعر


def occupancy_factor(booked, total):            # معامل التسعير المتغير حسب الامتلاء
    if total <= 0:                              # لو عدد المقاعد غلط
        raise ValueError("Total seats must be greater than zero")   # ارفع إنذار
    rate = booked / total                       # نسبة الامتلاء (من 0 لـ 1)
    if rate >= 0.8:                             # لو الطيارة شبه مليانة
        return 1.30                             # السعر يزيد 30%
    if rate >= 0.5:                             # لو نص الطيارة اتحجز
        return 1.15                             # السعر يزيد 15%
    return 1.0                                  # غير كده السعر عادي


def calculate_fare(base_price, seat_class, booked, total):      # أجرة الرحلة للمسافر
    if seat_class not in CLASS_MULTIPLIER:      # لو الدرجة غلط
        raise ValueError("Unknown seat class")  # ارفع إنذار
    factor = occupancy_factor(booked, total)    # معامل الامتلاء
    return round(base_price * CLASS_MULTIPLIER[seat_class] * factor, 2)    # السعر × الدرجة × الامتلاء


def calculate_tax(fare):                        # الضريبة على الأجرة
    return round(fare * TAX_RATE, 2)            # 12% من الأجرة


def refund_amount(total_paid, hours_before_departure):          # بيحسب المبلغ المسترد عند الإلغاء
    if hours_before_departure >= 48:            # قبل الرحلة بيومين أو أكتر
        rate = 0.9                              # استرداد 90%
    elif hours_before_departure >= 24:          # قبل الرحلة بيوم
        rate = 0.5                              # استرداد 50%
    else:                                       # أقل من يوم
        rate = 0.0                              # مفيش استرداد
    return round(total_paid * rate, 2)          # المبلغ المسترد


class Invoice:                                  # قالب الفاتورة
    def __init__(self, booking, flight):
        self.booking = booking                  # الحجز
        self.flight = flight                    # الرحلة

    def lines(self):                            # بنود الفاتورة
        return [("Flight fare", self.booking.fare),            # أجرة الرحلة
                ("Taxes and fees", self.booking.tax),          # الضرايب
                ("Seat selection", self.booking.seat_price)]   # اختيار المقعد

    def total(self):                            # إجمالي الفاتورة
        return self.booking.total()             # من الحجز

    def __str__(self):                          # شكل الفاتورة المطبوعة
        b, f = self.booking, self.flight        # اختصارات
        text = ["=" * 42, "ECU SkyWay - INVOICE", "=" * 42,                       # العنوان
                f"PNR       : {b.pnr}",                                           # رقم الحجز
                f"Passenger : {b.passenger.name} ({b.passenger.passport_number})",     # المسافر
                f"Flight    : {f.flight_number} {f.origin} -> {f.destination}",   # الرحلة
                f"Departure : {format_datetime(f.departure_time)}",               # وقت الإقلاع
                f"Seat      : {b.seat_id} ({b.seat_class})",                      # المقعد
                f"Status    : {b.status}", "-" * 42]                              # الحالة
        for label, amount in self.lines():      # لكل بند
            text.append(f"{label:<20} ${amount:>10.2f}")       # اكتب اسم البند والمبلغ
        text.append("-" * 42)                   # خط فاصل
        text.append(f"{'TOTAL':<20} ${self.total():>10.2f}")   # الإجمالي
        return "\n".join(text)                  # دمج الأسطر كلها في نص واحد