"""تحلیل یک بازهٔ دلخواه صندوق‌های درآمد ثابت.

همان دو خروجی برنامهٔ اصلی را می‌سازد، فقط برای یک دوره با تاریخ شروع و پایان:

    python custom_period_analysis.py 1404-06-01 1404-09-30

اگر تاریخ‌ها داده نشوند، برنامه آن‌ها را می‌پرسد.
نمودارها در پوشهٔ charts/custom ذخیره می‌شوند.
"""

import argparse

from persiantools.jdatetime import JalaliDate

from fund_analysis import (
    TARGET_FUND,
    compute_return,
    fetch_nav_data,
    plot_target_fund_comparison,
    plot_top_funds,
    to_persian_digits,
)

CUSTOM_CHARTS_DIR = "charts/custom"


def normalize_jalali_date(date_str: str) -> str:
    persian_digits = "۰۱۲۳۴۵۶۷۸۹"
    arabic_digits = "٠١٢٣٤٥٦٧٨٩"
    mapping = {persian_digits[i]: str(i) for i in range(10)}
    mapping.update({arabic_digits[i]: str(i) for i in range(10)})

    cleaned = "".join(mapping.get(ch, ch) for ch in date_str.strip())
    cleaned = cleaned.replace("/", "-").replace(".", "-")
    parts = cleaned.split("-")

    if len(parts) != 3 or any(not part.isdigit() for part in parts):
        raise ValueError(f"تاریخ نامعتبر است: {date_str}")

    year, month, day = map(int, parts)
    JalaliDate(year, month, day)
    return f"{year:04d}-{month:02d}-{day:02d}"


def ask_date(prompt: str) -> str:
    while True:
        raw = input(prompt).strip()
        try:
            return normalize_jalali_date(raw)
        except ValueError as error:
            print(f"{error}. مثال درست: 1404-06-01")


def read_period(start: str | None, end: str | None) -> tuple[str, str]:
    start_date = normalize_jalali_date(start) if start else ask_date(
        "تاریخ شروع دوره را وارد کنید (مثال: 1404-06-01): "
    )
    end_date = normalize_jalali_date(end) if end else ask_date(
        "تاریخ پایان دوره را وارد کنید (مثال: 1404-09-30): "
    )

    start_gregorian = JalaliDate(*map(int, start_date.split("-"))).to_gregorian()
    end_gregorian = JalaliDate(*map(int, end_date.split("-"))).to_gregorian()
    if start_gregorian > end_gregorian:
        raise ValueError("تاریخ شروع باید قبل از تاریخ پایان باشد.")

    return start_date, end_date


def print_summary(returns, start_date: str, end_date: str, target_fund: str):
    if returns.empty or target_fund not in returns.index:
        print(f"بازدهی {target_fund} در این دوره پیدا نشد.")
        return

    target_return = returns[target_fund]
    rank = int(returns.index.get_loc(target_fund)) + 1
    higher = returns[returns > target_return]
    mean_higher = higher.mean() if not higher.empty else 0

    print("----- خلاصه دوره -----")
    print(f"بازه: {to_persian_digits(start_date)} تا {to_persian_digits(end_date)}")
    print(f"تعداد صندوق‌ها: {to_persian_digits(len(returns))}")
    print(f"رتبه {target_fund}: {to_persian_digits(rank)}")
    print(f"بازدهی {target_fund}: {to_persian_digits(f'{target_return * 100:.2f}')}٪")
    print(f"میانگین کل: {to_persian_digits(f'{returns.mean() * 100:.2f}')}٪")
    print(f"تعداد بالاتر از {target_fund}: {to_persian_digits(len(higher))}")
    print(f"میانگین بالاتر: {to_persian_digits(f'{mean_higher * 100:.2f}')}٪")


def analyze_period(start_date: str, end_date: str, top_n: int = 50, target_fund: str = TARGET_FUND):
    print(f"دریافت داده از {start_date} تا {end_date} ...", flush=True)
    nav_prices = fetch_nav_data(start_date=start_date, end_date=end_date)

    if nav_prices.empty:
        print("داده‌ای برای این دوره دریافت نشد.")
        return

    periods = {"بازه انتخابی": start_date}
    returns = compute_return(nav_prices, start_date, end_date)
    print_summary(returns, start_date, end_date, target_fund)

    plot_top_funds(
        nav_prices,
        top_n=top_n,
        periods=periods,
        end_date=end_date,
        charts_dir=CUSTOM_CHARTS_DIR,
        custom_range=True,
    )
    plot_target_fund_comparison(
        nav_prices,
        target_fund=target_fund,
        periods=periods,
        end_date=end_date,
        charts_dir=CUSTOM_CHARTS_DIR,
        custom_range=True,
    )

    print("نمودارها ذخیره شدند:")
    print(f"  {CUSTOM_CHARTS_DIR}/top_{start_date}_{end_date}.png")
    print(f"  {CUSTOM_CHARTS_DIR}/{target_fund}_{start_date}_{end_date}.png")


def main():
    parser = argparse.ArgumentParser(
        description="تحلیل صندوق‌های درآمد ثابت فقط برای یک بازهٔ شروع تا پایان."
    )
    parser.add_argument("start", nargs="?", help="تاریخ شروع شمسی، مثال: 1404-06-01")
    parser.add_argument("end", nargs="?", help="تاریخ پایان شمسی، مثال: 1404-09-30")
    parser.add_argument("--top", type=int, default=50, help="تعداد صندوق‌های برتر نمودار")
    args = parser.parse_args()

    try:
        start_date, end_date = read_period(args.start, args.end)
    except ValueError as error:
        parser.error(str(error))

    analyze_period(start_date, end_date, top_n=args.top)


if __name__ == "__main__":
    main()
