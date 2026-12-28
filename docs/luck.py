#!/usr/bin/env python3
"""How often does luck alone look like a winner?

Two versions with the same true skip rate get N views each. We count how often one of them
still looks at least 10 points better. Run: python3 docs/luck.py
"""
import random

TRUE_SKIP, GAP, RUNS = 0.45, 10, 20000
random.seed(1)


def skips(views):
    return sum(random.random() < TRUE_SKIP for _ in range(views))


print("Views each | Fake winners")
for views in (25, 50, 100, 200, 400):
    fake = sum(abs(skips(views) - skips(views)) * 100 >= GAP * views for _ in range(RUNS))
    print(f"{views:10} | {100 * fake / RUNS:.0f}%")
