/*
 * Exact all-in equity for two-hand preflop matchups.
 *
 * Reads lines "c1 c2 c3 c4" (cards 0..51, card = rank * 4 + suit, rank 0 = deuce)
 * from stdin, deals every one of the C(48,5) = 1,712,304 boards for each, and
 * prints "c1 c2 c3 c4 win tie lose" (counts of boards for the first hand).
 *
 *   cc -O3 -o equity equity.c
 *
 * Driven by make_equity.py, which splits the matchups across processes.
 */
#include <stdio.h>
#include <stdint.h>

static int top_bit(uint32_t m) { return 31 - __builtin_clz(m); }

/* Highest card of a straight in rank mask m (bit 12 = ace), or -1. */
static int straight_high(uint32_t m) {
    uint32_t mm = (m << 1) | ((m >> 12) & 1); /* bit k = rank k-1, bit 0 = ace low */
    uint32_t s = mm & (mm >> 1) & (mm >> 2) & (mm >> 3) & (mm >> 4);
    return s ? top_bit(s) + 3 : -1;
}

/* Top n ranks of mask m, packed 4 bits each, highest first. */
static uint32_t top_n(uint32_t m, int n) {
    uint32_t v = 0;
    for (int i = 0; i < n; i++) {
        int r = m ? top_bit(m) : 0;
        v = (v << 4) | (uint32_t)r;
        if (m) m &= ~(1u << r);
    }
    return v;
}

/* Value of the best five of seven cards; higher is better. */
static uint32_t eval7(const int *c) {
    uint32_t suit[4] = {0, 0, 0, 0};
    int count[13] = {0};
    for (int i = 0; i < 7; i++) {
        suit[c[i] & 3] |= 1u << (c[i] >> 2);
        count[c[i] >> 2]++;
    }
    for (int s = 0; s < 4; s++) {
        if (__builtin_popcount(suit[s]) >= 5) {
            int h = straight_high(suit[s]);
            if (h >= 0) return (8u << 20) | (uint32_t)h;
            return (5u << 20) | top_n(suit[s], 5);
        }
    }
    uint32_t quads = 0, trips = 0, pairs = 0, singles = 0;
    for (int r = 0; r < 13; r++) {
        uint32_t b = 1u << r;
        if (count[r] == 4) quads |= b;
        else if (count[r] == 3) trips |= b;
        else if (count[r] == 2) pairs |= b;
        else if (count[r] == 1) singles |= b;
    }
    uint32_t all = quads | trips | pairs | singles;
    if (quads) {
        int q = top_bit(quads);
        return (7u << 20) | ((uint32_t)q << 4) | top_n(all & ~(1u << q), 1);
    }
    if (trips) {
        int t = top_bit(trips);
        uint32_t rest = (trips & ~(1u << t)) | pairs;
        if (rest) return (6u << 20) | ((uint32_t)t << 4) | (uint32_t)top_bit(rest);
    }
    int h = straight_high(all);
    if (h >= 0) return (4u << 20) | (uint32_t)h;
    if (trips) {
        int t = top_bit(trips);
        return (3u << 20) | ((uint32_t)t << 8) | top_n(all & ~(1u << t), 2);
    }
    if (__builtin_popcount(pairs) >= 2) {
        int p1 = top_bit(pairs), p2 = top_bit(pairs & ~(1u << p1));
        return (2u << 20) | ((uint32_t)p1 << 8) | ((uint32_t)p2 << 4) | top_n(all & ~(1u << p1) & ~(1u << p2), 1);
    }
    if (pairs) {
        int p = top_bit(pairs);
        return (1u << 20) | ((uint32_t)p << 12) | top_n(all & ~(1u << p), 3);
    }
    return top_n(all, 5);
}

int main(void) {
    int a, b, c, d;
    while (scanf("%d %d %d %d", &a, &b, &c, &d) == 4) {
        int deck[48], n = 0;
        for (int k = 0; k < 52; k++)
            if (k != a && k != b && k != c && k != d) deck[n++] = k;
        long win = 0, tie = 0, lose = 0;
        int h1[7] = {a, b}, h2[7] = {c, d};
        for (int i = 0; i < n; i++) { h1[2] = h2[2] = deck[i];
        for (int j = i + 1; j < n; j++) { h1[3] = h2[3] = deck[j];
        for (int k = j + 1; k < n; k++) { h1[4] = h2[4] = deck[k];
        for (int l = k + 1; l < n; l++) { h1[5] = h2[5] = deck[l];
        for (int m = l + 1; m < n; m++) { h1[6] = h2[6] = deck[m];
            uint32_t x = eval7(h1), y = eval7(h2);
            if (x > y) win++; else if (x == y) tie++; else lose++;
        }}}}}
        printf("%d %d %d %d %ld %ld %ld\n", a, b, c, d, win, tie, lose);
        fflush(stdout);
    }
    return 0;
}
