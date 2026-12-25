"""これから借りる人（第6章）・5年ルール（第5章）・過去の急上昇（第8章）。
借りるのは 2027 年 1 月。変動は 2026 年 12 月の三菱UFJ銀行の最優遇 1.445%、2027 年 7 月の返済から 1.695%。固定は同じ月のフラット35 の 3.85%"""
from loan import *

P, N, START = 40_000_000, 420, (2027, 1)
AP, FX = 1.445, 3.85
DISC = round(store_rate(*START) - AP, 4)
NOWR = round(store_rate(2027, 2) - DISC, 4)
FT = pmt(P, FX, N) * N


def run(X, T, rule=True, floor_pay=0.0, n=N, p=P, prepay=None, recalc=60, cap=1.25):
    return simulate(p, n, existing_rate(START, DISC, ramp(NOWR, X, T)), rule, floor_pay, prepay, recalc, cap)


def breakeven(T, rule=True, floor_pay=0.0, n=N, target=FT):
    return solve(lambda X: run(X, T, rule, floor_pay, n).total - target, NOWR, 40)


def ganri_kinto(rate, n, p=P):
    """元金均等返済の総返済額"""
    return sum(p / n + p * (1 - m / n) * rate(m) / 1200 for m in range(n))


def premises():
    """6.2 節：前提を一つずつ変えたときの、5年・10年の線"""
    def line(**k):
        return [breakeven(T, **k) for T in (5, 10)]
    ft = ganri_kinto(lambda m: FX, N)
    even = [solve(lambda X: ganri_kinto(existing_rate(START, DISC, ramp(NOWR, X, T)), N) - ft, NOWR, 40) for T in (5, 10)]
    return {"この章の条件のまま": line(), "返済期間を25年に": line(n=300, target=pmt(P, FX, 300) * 300), "5年ルールなし": line(rule=False),
            "元金均等返済": even, "固定が3.60%なら": line(target=pmt(P, 3.6, N) * N), "固定が4.10%なら": line(target=pmt(P, 4.1, N) * N)}


def replay(start_hist, floor=0.3, now=None):
    """過去の短期プライムレートの動きを、2027 年 7 月から半年ごとに、いまの金利に足す"""
    now = NOWR if now is None else now
    b = short_prime(*start_hist)

    def f(d):
        h = months((2027, 7), d) // 6 + 1
        t = ym(start_hist, 6 * h)
        v = short_prime(*t) if t <= (2026, 12) else ANNOUNCED
        return max(floor, now + v - b)
    return f


def run_replay(h, rule=True, floor_pay=0.0, **k):
    return simulate(P, N, existing_rate(START, DISC, replay(h, **k)), rule, floor_pay)


if __name__ == "__main__":
    print("固定に負ける金利（借りるのは 2027 年 1 月、変動 1.695% と固定 3.85%、4,000 万円・35 年）")
    for T in (0.5, 5, 10, 15, 20):
        print(f"{T:g}年かけて {breakeven(T):.2f}% まで上がったとき。固定と同じ額を払い続ければ {breakeven(T, True, pmt(P, FX, N)):.2f}%")
    print("筋書きごとの総返済額（万円）、いちばん高い月の返済額（円）、未払利息の最大（万円）")
    for X, T, t in ((NOWR, 1, "いまのまま"), (3, 5, "5年で3%"), (4, 5, "5年で4%"), (5, 5, "5年で5%"), (6, 5, "5年で6%")):
        r = run(X, T)
        print(f"{t}：{r.total / 1e4:,.0f}  {r.max_pay:,.0f}  {r.peak_unpaid / 1e4:,.0f}")
    print(f"固定：{FT / 1e4:,.0f}  {pmt(P, FX, N):,.0f}")
    print("過去の急上昇が、いま来たら（第8章）")
    for h in ((1973, 3), (1979, 3), (1989, 5)):
        r = run_replay(h)
        print(f"{h[0]}年型：{r.total / 1e4:,.0f}  {r.max_pay:,.0f}  {r.peak_unpaid / 1e4:,.0f}")
