"""住宅ローンの計算。本の数字は、全部ここから出す。

元利均等返済・毎月払い・ボーナス返済なし。利息は月利（年利÷12）で毎月つける。
円未満は計算の途中では丸めず、表に出すときに丸める（国土交通省の試算の再現だけは、円未満を切り捨てる）。
"""
from __future__ import annotations
import csv
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def pmt(P, r, n):
    """毎月の返済額。P 借入額、r 年利（%）、n 回数"""
    i = r / 1200
    return P / n if i == 0 else P * i / (1 - (1 + i) ** -n)


def balance(P, r, n, k):
    """k 回払ったあとの残高（金利が変わらないとき）"""
    i = r / 1200
    a = pmt(P, r, n)
    return P - a * k if i == 0 else P * (1 + i) ** k - a * ((1 + i) ** k - 1) / i


def ym(s, k):
    t = s[0] * 12 + s[1] - 1 + k
    return t // 12, t % 12 + 1


def months(a, b):
    """a から b まで何か月あるか"""
    return (b[0] - a[0]) * 12 + b[1] - a[1]


class Result:
    def __init__(self):
        self.rows = []      # (月の番号, 金利, 返済額, 利息, 残高, 未払利息)
        self.total = 0.0
        self.max_pay = 0.0
        self.peak_unpaid = 0.0
        self.first_unpaid = None
        self.last_pay = 0.0

    @property
    def end(self):
        return len(self.rows)


def simulate(P, n, rate, rule=True, floor_pay=0.0, prepay=None, recalc=60, cap=1.25, on_change=None):
    """変動金利のローンを 1 か月ずつ返す。

    rate(m)  m 回目（0 から）の返済にかかる年利（%）
    rule     True なら 5 年ルール・125%ルール。False なら金利が変わるたびに返済額を計算し直す
    floor_pay  毎月、最低でもこの額を払う（差額は繰り上げ返済。期間短縮型）
    prepay   {m: 額}  m 回目の返済のあとに繰り上げ返済する（期間短縮型）
    最後の回で、残りを全部払う（未払利息と残った元金も、最後にまとめて払う）
    """
    R = Result()
    B, U = P, 0.0
    r = rate(0)
    pay = pmt(P, r, n)
    for m in range(n):
        r2 = rate(m)
        if r2 != r:
            r = r2
            if not rule:
                pay = pmt(B, r, n - m)
        if rule and m and m % recalc == 0:
            pay = min(pmt(B + U, r, n - m), pay * cap)
        i = B * r / 1200
        p = max(pay, floor_pay)
        if m == n - 1:
            p = B + U + i
        p = min(p, B + U + i)
        left = p - i
        if left < 0:
            U -= left
            if R.first_unpaid is None:
                R.first_unpaid = m
        else:
            q = min(U, left)
            U -= q
            B -= left - q
        R.total += p
        if prepay and m in prepay:
            x = min(prepay[m], B)
            B -= x
            R.total += x
        R.rows.append((m, r, p, i, B, U))
        if m < n - 1:
            R.max_pay = max(R.max_pay, p)
        R.last_pay = p
        R.peak_unpaid = max(R.peak_unpaid, U)
        if B + U < 0.5:
            break
    return R


def solve(f, lo, hi, it=60):
    """f が増える関数のとき f(x)=0 になる x"""
    for _ in range(it):
        x = (lo + hi) / 2
        if f(x) < 0:
            lo = x
        else:
            hi = x
    return (lo + hi) / 2


# ---- 金利の歴史 ----
def _read(name):
    with open(DATA / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _steps(name, col):
    return [((int(x["year"]), int(x["month"]), int(x["day"])), float(x[col])) for x in _read(name) if x[col] != ""]


def _month_start(steps, y, m):
    """その月の 1 日の時点の値"""
    v = None
    for d, r in steps:
        if d <= (y, m, 1):
            v = r
        else:
            break
    return v


def month_end(steps, y, m):
    v = None
    for d, r in steps:
        if d[:2] <= (y, m):
            v = r
        else:
            break
    return v


SHORT = _steps("short_prime.csv", "rate")
LONG = _steps("long_prime.csv", "rate")
KIJUN = [((int(x["year"]), int(x["month"]), int(x["day"])), float(x["base"]), float(x["after_year11"]) if x["after_year11"] else None)
         for x in _read("jhf_kijun.csv")]
FLAT = {(int(x["year"]), int(x["month"])): (float(x["rate"]), x["danshin_included"] == "1") for x in _read("flat35.csv")}
MEDIAN = {(int(x["year"]), int(x["month"])): float(x["applied_approx"]) for x in _read("jhf_variable_median.csv") if x["applied_approx"]}
MEDIAN_STORE = {(int(x["year"]), int(x["month"])): float(x["store_approx"]) for x in _read("jhf_variable_median.csv")}
SMBC = {(int(x["year"]), int(x["month"])): float(x["rate"]) for x in _read("smbc_store.csv")}
JGB10 = {(int(x["year"]), int(x["month"])): float(x["avg"]) for x in _read("jgb10.csv")}

ANNOUNCED = 2.875          # 2027-02-01 からの短期プライムレート（三菱UFJ銀行 2026-12-18 発表）
DANSHIN = 0.28             # 2017 年 9 月までのフラット35 は団信が別払い。比べるために足す


def short_prime(y, m):
    if (y, m) >= (2027, 2):
        return ANNOUNCED
    return month_end(SHORT, y, m)


def store_rate(y, m):
    """変動金利の店頭金利（短期プライムレート＋1%）"""
    return short_prime(y, m) + 1.0


def store_new(y, m):
    """その月に新しく借りる人の店頭金利。短期プライムレートが上がっても、銀行の店頭金利は少し遅れて動くので、
    2003 年からは三井住友銀行の公表値を使う（引下げ幅を、同じ時点どうしの引き算で出すため）"""
    return SMBC.get((y, m), store_rate(y, m)) if y >= 2003 else store_rate(y, m)


def kijun(y, m):
    v = None
    for d, b, g in KIJUN:
        if d[:2] <= (y, m):
            v = (b, g)
    return v


def flat35(y, m, danshin=True):
    r, inc = FLAT[y, m]
    return round(r + (0 if inc or not danshin else DANSHIN), 3)


def applied_at_start(y, m):
    """借りたときの変動の適用金利（主要都市銀行の中央値。2026 年 7 月からは、店頭の動きだけ足す）"""
    if (y, m) in MEDIAN:
        return MEDIAN[y, m]
    last = (2026, 6)
    return round(MEDIAN[last] + store_new(y, m) - store_new(*last), 3)   # 短プラではなく、銀行の店頭金利の動き


def existing_rate(start, disc, future=None):
    """すでに借りている人の金利。4/1 と 10/1 の店頭金利で見直し、7 月と 1 月の返済から効く。
    future(d) があれば、2027 年 7 月からの金利はそれを使う"""
    def f(m):
        y, mo = ym(start, m)
        if mo >= 7:
            ref = (y, 4)
        else:
            ref = (y - 1, 10)
        if future is not None and (y, mo) >= (2027, 7):
            return future((y, mo))
        s = store_new(*start) if ref < start else store_rate(*ref)
        return max(0.0, round(s - disc, 4))
    return f


def ramp(now, top, years, origin=(2027, 7)):
    """origin から years 年かけて now → top へ、半年ごとに等しい幅で上がり、あとはずっと top"""
    k = max(1, round(years * 2))

    def f(d):
        h = months(origin, d) // 6 + 1
        return now + (top - now) * min(1.0, h / k)
    return f


def rate_of(pay, B, n):
    """返済額 pay・残高 B・残り n 回になる年利。表計算の RATE 関数と同じもの"""
    return solve(lambda r: pmt(B, r, n) - pay, -5, 60)
