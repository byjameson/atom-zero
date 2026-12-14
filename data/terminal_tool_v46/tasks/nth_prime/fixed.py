import math


def nth_prime(count):
    """Return the count-th prime, counting from 1."""
    if count < 1:
        raise ValueError("count must be positive")
    if count < 6:
        limit = 15
    else:
        limit = int(count * (math.log(count) + math.log(math.log(count)))) + 10
    while True:
        sieve = [True] * (limit + 1)
        sieve[0] = sieve[1] = False
        for number in range(2, int(limit ** 0.5) + 1):
            if sieve[number]:
                for multiple in range(number * number, limit + 1, number):
                    sieve[multiple] = False
        primes = [index for index, flag in enumerate(sieve) if flag]
        if len(primes) >= count:
            return primes[count - 1]
        limit *= 2
