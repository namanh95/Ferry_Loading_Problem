"""Exact small-state benchmark for outbound terminal door assignment. Requires NumPy."""
import csv
from functools import lru_cache
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent
DOORS = 4


def state_stream(seed):
    rng = np.random.default_rng(seed)
    # Capacity units are handling slots available in the current dispatch window.
    carry = []
    for epoch in range(3):
        jobs = carry + [(int(rng.integers(4)), int(rng.integers(1, 4)),
                         int(rng.integers(1, 4)), 0) for _ in range(6)]
        caps = tuple(int(c) for c in rng.integers(2, 5, size=DOORS))
        cost = np.array([[1 + abs(d - dest) * size for d in range(DOORS)]
                         for dest, size, priority, age in jobs])
        penalty = [12 + 3 * priority + 4 * age for dest, size, priority, age in jobs]
        sizes = [j[1] for j in jobs]
        allowed = [tuple(d for d in range(DOORS) if size <= caps[d]) for size in sizes]
        best, plan = solve(sizes, caps, cost, penalty, allowed)
        yield epoch, jobs, caps, cost, penalty, allowed, best, plan
        carry = [(dest, size, priority, age + 1)
                 for (dest, size, priority, age), d in zip(jobs, plan) if d == -1]


def solve(sizes, capacity, cost, penalty, allowed):
    @lru_cache(None)
    def dp(i, remaining):
        if i == len(sizes):
            return 0, ()
        value, tail = dp(i + 1, remaining)
        best = (penalty[i] + value, (-1,) + tail)
        for d in allowed[i]:
            if sizes[i] <= remaining[d]:
                cap = list(remaining)
                cap[d] -= sizes[i]
                value, tail = dp(i + 1, tuple(cap))
                best = min(best, (int(cost[i, d]) + value, (d,) + tail))
        return best
    return dp(0, capacity)


def features(jobs, caps, cost, i, d):
    dest, size, priority, age = jobs[i]
    pressure = sum(j[1] for j in jobs if j[0] == d) / caps[d]
    return [cost[i, d]/10, size/3, priority/3, age/2, caps[d]/4,
            (caps[d]-size)/4, pressure/4, abs(dest-d)/3]


def train():
    inputs, targets = [], []
    for seed in range(40):
        for _, jobs, caps, cost, _, allowed, _, plan in state_stream(seed):
            for i, ds in enumerate(allowed):
                for d in ds:
                    inputs.append(features(jobs, caps, cost, i, d))
                    targets.append(int(plan[i] == d))
    X = np.array(inputs)
    y = np.array(targets)
    rng = np.random.default_rng(72)
    W = rng.normal(0, 0.3, (X.shape[1], 12))
    b = np.zeros(12)
    v = rng.normal(0, 0.3, 12)
    a = 0.
    for _ in range(500):
        h = np.tanh(X @ W + b)
        p = 1 / (1 + np.exp(-(h @ v + a)))
        err = (p - y) / len(y)
        dh = (err[:, None] * v) * (1 - h*h)
        W -= 0.3 * X.T @ dh
        b -= 0.3 * dh.sum(0)
        v -= 0.3 * h.T @ err
        a -= 0.3 * err.sum()
    return W, b, v, a


def main():
    W, b, v, a = train()
    with (OUT / 'door_results.csv').open('w', newline='') as f:
        out = csv.writer(f)
        out.writerow(['seed','epoch','ranking','K','eligible','retained','reference','restricted','extra_deferrals'])
        for seed in range(100, 130):
            for epoch, jobs, caps, cost, penalty, allowed, best, plan in state_stream(seed):
                for method in ['learned','cost']:
                    ranks = []
                    for i, ds in enumerate(allowed):
                        def score(d):
                            if method == 'cost':
                                return -cost[i,d]
                            x = np.array(features(jobs,caps,cost,i,d))
                            return np.tanh(x @ W + b) @ v + a
                        ranks.append(sorted(ds, key=score, reverse=True))
                    for k in (1, 2, 3, 4):
                        retained = [r[:k] for r in ranks]
                        val, act = solve([j[1] for j in jobs], caps, cost, penalty, retained)
                        assert val >= best and (k != 4 or val == best)
                        out.writerow([seed, epoch, method, k, sum(map(len,allowed)),
                                      sum(map(len,retained)), best, val, act.count(-1)-plan.count(-1)])


if __name__ == '__main__':
    main()

