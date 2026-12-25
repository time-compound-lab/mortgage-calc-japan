"""借りた年別の通信簿（第4章）。1,000 万円あたりと 4,000 万円の両方で使う。"""
import sys
from loan import *

NOW = (2026, 12)      # ここまで払った、という時点（12 月の返済まで）


def fixed_total(P, r, n):
    return pmt(P, r, n) * n


def card(start, P=40_000_000, n=420, rule=True, ap=None, fx=None):
    ap = applied_at_start(*start) if ap is None else ap
    disc = round(store_new(*start) - ap, 4)
    fx = flat35(*start) if fx is None else fx
    k = months(start, NOW) + 1
    now = round(store_rate(2027, 2) - disc, 4)
    F = fixed_total(P, fx, n)

    def tot(X, T):
        return simulate(P, n, existing_rate(start, disc, ramp(now, X, T)), rule).total
    stay = simulate(P, n, existing_rate(start, disc, lambda d: now), rule)
    paid = sum(x[2] for x in stay.rows[:k])
    bal = stay.rows[k - 1][4] + stay.rows[k - 1][5]
    be = {}
    for T in (3, 5, 10):
        be[T] = None if stay.total >= F else solve(lambda X: tot(X, T) - F, now, 60)
    # 下がったら追いつけるか：これから先ずっと一定の金利なら、何%で引き分けか
    even = solve(lambda X: simulate(P, n, existing_rate(start, disc, lambda d: X), rule).total - F, 0, 60)
    return dict(start=start, ap=ap, disc=disc, fx=fx, now=now, k=k, F=F, stay=stay.total,
                paid_gain=pmt(P, fx, n) * k - paid, bal_gain=balance(P, fx, n, k) - bal, bal=bal,
                final_gain=F - stay.total, be=be, even=even, paid=paid, fixpay=pmt(P, fx, n),
                pay0=stay.rows[0][2], pay_max=stay.max_pay, rows=stay.rows)


def card_stay(start, P=40_000_000, n=420):
    """(ここまでの得, このままなら の差) だけを速く出す"""
    disc = round(store_new(*start) - applied_at_start(*start), 4)
    fx, k = flat35(*start), months(start, NOW) + 1
    now = round(store_rate(2027, 2) - disc, 4)
    r = simulate(P, n, existing_rate(start, disc, lambda d: now))
    return pmt(P, fx, n) * k - sum(x[2] for x in r.rows[:k]), fixed_total(P, fx, n) - r.total


def mine(argv):
    """自分のローン：借りた年 月 借入額（万円） 返済年数 [借りたときの変動 比べる固定]"""
    use = "使い方：python3 report_card.py 年 月 借入額（万円） 返済年数 [借りたときの変動% 比べる固定%]\n例：python3 report_card.py 2021 6 4000 35"
    try:
        y, m, man, years = int(argv[0]), int(argv[1]), float(argv[2]), int(argv[3])
        ap, fx = (float(argv[4]), float(argv[5])) if len(argv) == 6 else (None, None)
    except (ValueError, IndexError):
        sys.exit(use)
    if len(argv) not in (4, 6) or not (2003, 10) <= (y, m) <= (2026, 6) or not 1 <= m <= 12 or man <= 0:
        sys.exit(use + "\n借りた月は 2003 年 10 月から 2026 年 6 月まで")
    if not 0 < years <= 50 or months((y, m), NOW) + 1 >= years * 12:
        sys.exit("返済年数は 50 年まで。2026 年 12 月までに返し終わるローンは計算できません")
    if fx is None and not 21 <= years <= 35:
        sys.exit("フラット35 のデータは 21〜35 年の返済のものです。ほかの年数は、最後に変動と固定の金利を足してください")
    c = card((y, m), man * 1e4, years * 12, ap=ap, fx=fx)

    def w(v, a="得", b="損"):
        return f"{abs(v) / 1e4:,.0f}万円の{a if v >= 0 else b}"
    print(f"{y}年{m}月に{man:,.0f}万円を{years}年で借りた場合（計算の条件は付録D）")
    print(f"借りたとき：変動 {c['ap']:.2f}%、固定 {c['fx']:.2f}%。2027年7月からの変動：{c['now']:.2f}%")
    print(f"2026年12月までに払った額：変動のほうが {w(c['paid_gain'])}。残高は {c['bal'] / 1e4:,.0f}万円")
    print(f"金利がこのままなら、総返済額：変動のほうが {w(c['final_gain'])}")
    print(f"これから先ずっと {c['even']:.2f}% なら、固定と引き分け")
    for T, v in c["be"].items():
        if v is not None:
            print(f"{T}年かけて {v:.2f}% まで上がり、そのまま下がらなければ、固定と引き分け")


if __name__ == "__main__":
    if sys.argv[1:]:
        mine(sys.argv[1:])
        sys.exit()
    print("借りた月  変動 固定 いまの変動 | ここまでの得 残高の差 | このままなら | 追い越される金利(3,5,10年) | 引き分けの金利")
    for y in range(2004, 2026):
        c = card((y, 6))
        print(y, f"{c['ap']:.2f} {c['fx']:.2f} {c['now']:.2f} | {c['paid_gain']/1e4:6.0f} {c['bal_gain']/1e4:5.0f} | {c['final_gain']/1e4:6.0f} |",
              [None if v is None else round(v, 2) for v in c['be'].values()], f"| {c['even']:.2f} pay {c['pay0']:.0f} fix {c['fixpay']:.0f} max {c['pay_max']:.0f} bal {c['bal']/1e4:.0f}")
    # 毎月の開始月で、このままなら負ける月
    s = (2003, 10); lose = []
    while s <= (2026, 6):
        c = card(s)
        if c['final_gain'] < 0:
            lose.append((s, round(c['final_gain'] / 1e4)))
        s = ym(s, 1)
    print(len(lose), lose)
