"""50年の金利で、変動と固定を比べる（第3章）。35 年返済・4,000 万円。
変動＝短期プライムレート＋1%（引下げなし）。4/1 と 10/1 に見直し、7 月と 1 月の返済から。固定＝住宅金融公庫の基準金利（10 年目まで／11 年目から）"""
from loan import *


def var_rate(s):
    def f(m):
        y, mo = ym(s, m)
        ref = (y, 4) if mo >= 7 else (y - 1, 10)
        return store_rate(*s) if ref < s else store_rate(*ref)
    return f


def store_real(y, m):
    """当時の店頭金利に近い値：1990 年 11 月までは長期プライムレート、そのあと 1994 年 8 月までは機構のグラフ、あとは短プラ＋1%"""
    if (y, m) < (1990, 12):
        return month_end(LONG, y, m)
    return MEDIAN_STORE[y, m] if (y, m) < (1994, 9) else store_rate(y, m)


def real_check():
    """1983〜1991 年の 108 通りを、当時の基準で計算し直す。(変動の勝ち数, 通り数, 得の額の動きの最大)"""
    win = n = 0
    move, s = 0.0, (1983, 1)
    while s <= (1991, 12):
        def rate(m, s=s):
            y, mo = ym(s, m)
            ref = (y, 4) if mo >= 7 else (y - 1, 10)
            return store_real(*max(ref, s))
        a, b = kijun(*s)
        g = fixed_two(40_000_000, 420, a, b or a)[0] - simulate(40_000_000, 420, rate).total
        win, n, move, s = win + (g > 0), n + 1, max(move, abs(g - one(s)["gain"])), ym(s, 1)
    return win, n, move


def fixed_two(P, n, a, b):
    """10 年間は a%、11 年目から残りを b% で払う（公庫の段階金利）"""
    p1 = pmt(P, a, n)
    B = balance(P, a, n, 120)
    p2 = pmt(B, b, n - 120)
    return p1 * 120 + p2 * (n - 120), p1, p2


def one(s, P=40_000_000, n=420, rule=True):
    a, b = kijun(*s)
    r = simulate(P, n, var_rate(s), rule)
    f, p1, p2 = fixed_two(P, n, a, b if b else a)
    return dict(s=s, var0=store_rate(*s), fix=a, fix2=b, total=r.total, F=f, gain=f - r.total, unp=r.peak_unpaid, maxp=r.max_pay, p0=r.rows[0][2], fp=p1, r=r)


def all_starts():
    s, out = (1975, 1), []
    while s <= (1991, 12):
        out.append(one(s)); s = ym(s, 1)
    return out


if __name__ == "__main__":
    A = all_starts()
    L = [x for x in A if x["gain"] < 0]
    print(f"借りた月 {len(A)} 通りのうち、固定が勝つのは {len(L)} 通り（年月、変動の得〈万円〉）")
    print([(x["s"], round(x["gain"] / 1e4)) for x in L])
    print("各年6月：変動 固定 固定(11年目から) 変動の得(万円) 未払利息の最大(万円) 変動の返済額(最初 最大) 固定の返済額")
    for y in range(1975, 1992):
        x = one((y, 6)); print(y, x["var0"], x["fix"], x["fix2"], round(x["gain"] / 1e4), round(x["unp"] / 1e4), round(x["p0"]), round(x["maxp"]), round(x["fp"]))
    u, s = max((x["unp"], x["s"]) for x in A)
    print(f"未払利息が出たのは {sum(x['unp'] > 1 for x in A)} 通り。最大は {s[0]}年{s[1]}月の {u / 1e4:.0f}万円")
