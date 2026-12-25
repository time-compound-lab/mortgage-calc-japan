"""いまの変動を、いま固定に替えたら（第4章・第7章）。"""
from report_card import *


def switch(start, P=40_000_000, n=420, fx=None, cost=0.0, rule=True, c=None):
    """2026 年 12 月の返済のあとに、残高＋費用を固定で借り直す。費用は円。
    戻り値：替えた場合の残りの総額、このまま（金利据え置き）の残りの総額、追い越される金利"""
    c = c or card(start, P, n, rule)
    left = n - c['k']
    if fx is None:
        fx = 3.85 if left > 240 else 3.53
    F = fixed_total(c['bal'] + cost, fx, left)

    def rest(X, T):
        r = simulate(P, n, existing_rate(start, c['disc'], ramp(c['now'], X, T)), rule)
        return r.total - sum(x[2] for x in r.rows[:c['k']])
    stay = c['stay'] - c['paid']
    be = {T: solve(lambda X: rest(X, T) - F, c['now'], 60) for T in (3, 5, 10)}
    return dict(F=F, stay=stay, be=be, fx=fx, left=left, pay=pmt(c['bal'] + cost, fx, left), c=c)


if __name__ == "__main__":
    print("借りた年 費用 替える固定 残り回数 | 返済額 替えたあと vs いま | このままと比べた損（万円） | 5年などで何%まで上がれば替えて得か")
    for y in range(2008, 2026):
        c = card((y, 6))
        for cost in (0, 1_000_000):
            w = switch((y, 6), c=c, cost=cost)
            print(y, cost, w['fx'], w['left'], f"pay {w['pay']:.0f} vs {c['rows'][c['k']-1][2]:.0f} | {(w['F']-w['stay'])/1e4:.0f} | ", {k: round(v, 2) for k, v in w['be'].items()})
