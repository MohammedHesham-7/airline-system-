# ===== utils.py =====
# دوال مساعدة مشتركة: التحقق من البيانات، التواريخ، أرقام الحجز، وإدخال المستخدم
import random                                   # لتوليد أرقام الحجز العشوائية
import string                                   # للحصول على الحروف والأرقام الجاهزة
from datetime import datetime                   # للتعامل مع التاريخ والوقت

DATE_FORMAT = "%Y-%m-%d %H:%M"                  # شكل التاريخ الموحد في المشروع كله (2026-12-20 08:30)
TAX_RATE = 0.12                                 # نسبة الضريبة 12%


def clean_text(value, field_name):              # بينضف النص ويتأكد إنه مش فاضي
    if not isinstance(value, str):              # لو القيمة مش نص (مثلا رقم)
        raise ValueError(f"{field_name} must be non-empty text")   # ارفع إنذار
    value = value.strip()                       # شيل المسافات الزيادة من الأول والآخر
    if value == "":                             # لو النص فاضي بعد التنضيف
        raise ValueError(f"{field_name} must be non-empty text")   # ارفع إنذار
    return value                                # رجّع النص النضيف


def positive_int(value, field_name):            # بيتأكد إن القيمة رقم صحيح أكبر من صفر
    if isinstance(value, bool) or not isinstance(value, int):      # bool بيعتبر int في بايثون فبنستبعده
        raise ValueError(f"{field_name} must be a whole number")   # مش رقم صحيح
    if value <= 0:                              # لو صفر أو سالب
        raise ValueError(f"{field_name} must be greater than zero")  # ارفع إنذار
    return value                                # رجّع الرقم


def non_negative_int(value, field_name):        # رقم صحيح من صفر وأكتر (للتوقفات مثلا)
    if isinstance(value, bool) or not isinstance(value, int):      # لازم رقم صحيح
        raise ValueError(f"{field_name} must be a whole number")   # مش رقم صحيح
    if value < 0:                               # لو سالب
        raise ValueError(f"{field_name} cannot be negative")       # ارفع إنذار
    return value                                # رجّع الرقم


def positive_number(value, field_name):         # رقم (صحيح أو عشري) أكبر من صفر، للأسعار
    if isinstance(value, bool) or not isinstance(value, (int, float)):   # لازم رقم
        raise ValueError(f"{field_name} must be a number")         # مش رقم
    if value <= 0:                              # لو صفر أو سالب
        raise ValueError(f"{field_name} must be greater than zero")    # ارفع إنذار
    return float(value)                         # رجّعه كرقم عشري


def airport_code(value, field_name):            # كود المطار: 3 حروف زي CAI
    code = clean_text(value, field_name).upper()    # نضّفه وحوّله لحروف كبيرة
    if len(code) != 3 or not code.isalpha():    # لازم 3 حروف بس
        raise ValueError(f"{field_name} must be a 3-letter airport code")   # ارفع إنذار
    return code                                 # رجّع الكود


def parse_datetime(value, field_name):          # بيحوّل النص لتاريخ ووقت حقيقي
    if isinstance(value, datetime):             # لو هو أصلا تاريخ
        return value                            # رجّعه زي ما هو
    if not isinstance(value, str):              # لو مش نص ولا تاريخ
        raise ValueError(f"{field_name} must be a date and time")  # ارفع إنذار
    try:                                        # جرّب تحوّله
        return datetime.strptime(value.strip(), DATE_FORMAT)       # حوّل النص حسب الشكل المتفق عليه
    except ValueError:                          # لو الشكل غلط
        raise ValueError(f"{field_name} must look like 2026-12-20 08:30")   # ارفع إنذار بالشكل الصح


def format_datetime(value):                     # بيحوّل التاريخ لنص بالشكل الموحد
    return value.strftime(DATE_FORMAT)          # رجّع النص


def generate_pnr():                             # بيولّد رقم حجز زي ES-4F7K2
    chars = string.ascii_uppercase + string.digits   # الحروف الكبيرة والأرقام
    return "ES-" + "".join(random.choice(chars) for _ in range(5))   # ES- وبعدها 5 رموز عشوائية


def ask_text(prompt):                           # بيسأل المستخدم ويرجّع النص
    return input(prompt).strip()                # input بيقرأ من الكيبورد وstrip بيشيل المسافات


def ask_int(prompt, minimum=None):              # بيسأل عن رقم صحيح ويعيد السؤال لو غلط
    while True:                                 # كرر لحد ما يدخل رقم صح
        text = input(prompt).strip()            # اقرأ اللي كتبه
        try:                                    # جرّب
            number = int(text)                  # حوّل النص لرقم صحيح
        except ValueError:                      # لو مش رقم
            print("Please enter a whole number.")    # قوله يدخل رقم
            continue                            # اسأله تاني
        if minimum is not None and number < minimum:   # لو أقل من الحد الأدنى
            print(f"Number must be at least {minimum}.")   # قوله الحد الأدنى
            continue                            # اسأله تاني
        return number                           # رجّع الرقم الصح