"""国土交通省の試算（2010 年 2 月、mlit 000109268.pdf の 9 ページ）を、自分のコードで再現する。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from loan import pmt  # noqa: E402

RATES = [4.9, 5.7, 5.5, 5.7, 5.7, 6.0, 7.5, 8.5, 7.5, 6.9]   # 半年ごと。このあと 6.0、5.7


def run():
    P, n = 20_000_000, 420
    pay = int(pmt(P, 4.9, n))
    B, U, rows = P, 0, []
    for m in range(60):
        r = RATES[m // 6]
        i = int(B * r / 1200)
        if pay >= i:
            B -= pay - i
        else:
            U += i - pay
        rows.append((ym_(m), r, B, pay, i, U))
    return pay, rows


def ym_(m):
    t = 1987 * 12 + 5 + m   # 表の「4 年目＝平成 2 年 6 月」から逆算した借り入れは昭和 62 年 6 月
    return t // 12, t % 12 + 1


# 国土交通省の表にある値（残高, 利息, 未払利息, 未払利息の残高）。4 年目の初め・終わり、5 年目の初め・終わり
MLIT = {36: (19732282, 123326, 23661, 23661), 47: (19732282, 139770, 40105, 382596),
        48: (19732282, 123326, 23661, 406257), 59: (19732282, 113460, 13795, 607332)}

if __name__ == "__main__":
    pay, rows = run()
    ok = pay == 99665 and int(min(pay * 1.25, 1e9)) >= 118305
    for m, (b, i, u, su) in MLIT.items():
        _, r, B, p, i2, U = rows[m]
        ok = ok and (B, i2, i2 - p, U) == (b, i, u, su)
    pay6 = int(pmt(rows[-1][2], 6.0, 360))
    ok = ok and pay6 == 118305
    print("国土交通省の試算と 1 円まで一致" if ok else "国土交通省の試算と合いません")
    sys.exit(0 if ok else 1)
