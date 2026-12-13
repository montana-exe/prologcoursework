"""Одношаговая регрессия приращений. Все ряды синтетические."""
import random
from statistics import mean


def generate(seed, n):
    rng = random.Random(seed)
    for _ in range(n):
        prev = rng.uniform(.25, 1.8)
        delta = rng.uniform(-.24, .24)
        now = prev + delta
        future = max(0, now + .65 * delta + rng.gauss(0, .08))
        yield prev, now, future


def fit(rows):
    pairs = [(b-a, c-b) for a,b,c in rows]
    return sum(x*y for x,y in pairs) / sum(x*x for x,y in pairs)


BETA = fit(generate(34, 1200))


def predict(prev, now):
    return max(0, now + BETA * (now-prev))


def metrics():
    rows = list(generate(35, 400))
    for label, fn in [('Инерция', lambda a,b:b), ('Регрессия', predict)]:
        errors = [abs(fn(a,b)-c) for a,b,c in rows]
        correct = sum((fn(a,b)>1)==(c>1) for a,b,c in rows)
        print(label, 'MAE', round(mean(errors),5), 'верно', correct, '/ 400')


if __name__ == '__main__':
    print('beta',BETA)
    metrics()
