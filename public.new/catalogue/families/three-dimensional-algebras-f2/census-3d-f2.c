#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Bit 9*k+3*i+j is the coefficient of e_k in e_i e_j. */
enum { WORDS = 1 << 27, GL3 = 168, TENSOR_ORBITS = 116 };
static const unsigned stride[] = {9, 3, 1};
static uint32_t mask[3][3];

struct orbit {
    uint32_t representative;
    uint32_t size;
    int rank, border_lower, border_upper, koszul;
};

static uint32_t cycle(uint32_t t, int mode) {
    return ((t & (mask[mode][0] | mask[mode][1])) << stride[mode])
         | ((t & mask[mode][2]) >> (2*stride[mode]));
}

static uint32_t transvection(uint32_t t, int mode, int dual) {
    return t ^ (dual ? (t & mask[mode][1]) >> stride[mode]
                     : (t & mask[mode][0]) << stride[mode]);
}

static uint32_t cycle_all(uint32_t t) {
    return cycle(cycle(cycle(t, 0), 1), 2);
}

static uint32_t transvection_all(uint32_t t) {
    return transvection(transvection(transvection(t, 0, 0), 1, 1), 2, 1);
}

static size_t tensor_orbits(uint8_t *label, struct orbit *orbits) {
    uint32_t *queue = malloc((size_t)GL3 * GL3 * GL3 * sizeof *queue);
    if (!queue) exit(EXIT_FAILURE);
    size_t count = 0;
    memset(label, 255, WORDS);
    for (uint32_t root = 0; root < WORDS; ++root) {
        if (label[root] != 255) continue;
        assert(count < TENSOR_ORBITS);
        label[root] = count;
        queue[0] = root;
        uint32_t end = 1;
        for (uint32_t start = 0; start < end; ++start) {
            uint32_t t = queue[start];
            for (int mode = 0; mode < 3; ++mode) {
                uint32_t next[] = {cycle(t, mode), transvection(t, mode, 0)};
                for (int g = 0; g < 2; ++g) {
                    if (label[next[g]] == 255) {
                        label[next[g]] = count;
                        queue[end++] = next[g];
                    }
                }
            }
        }
        orbits[count++] = (struct orbit){.representative = root, .size = end, .rank = -1};
    }
    free(queue);
    return count;
}

static uint32_t pure(int a, int b, int c) {
    uint32_t t = 0;
    for (int i = 0; i < 3; ++i)
        for (int j = 0; j < 3; ++j)
            for (int k = 0; k < 3; ++k)
                if (((a >> i) & (b >> j) & (c >> k)) & 1)
                    t |= UINT32_C(1) << (9*i + 3*j + k);
    return t;
}

static void rank_orbits(const uint8_t *label, struct orbit *orbits, size_t count) {
    uint32_t simple[343];
    int number = 0;
    for (int a = 1; a <= 7; ++a)
        for (int b = 1; b <= 7; ++b)
            for (int c = 1; c <= 7; ++c)
                simple[number++] = pure(a, b, c);

    /* Quotient the Cayley graph by independent basis changes. From any
       orbit, adding a simple tensor to its representative sees all exit orbits. */
    size_t queue[TENSOR_ORBITS] = {0}, end = 1;
    orbits[0].rank = 0;
    for (size_t start = 0; start < end; ++start) {
        struct orbit here = orbits[queue[start]];
        for (int i = 0; i < number; ++i) {
            size_t next = label[here.representative ^ simple[i]];
            if (orbits[next].rank == -1) {
                orbits[next].rank = here.rank + 1;
                queue[end++] = next;
            }
        }
    }
    assert(end == count);

    const uint32_t expected[] = {1, 343, 43218, 2372286, 47506872, 83670048, 624960};
    const int expected_orbits[] = {1, 1, 4, 18, 44, 45, 3};
    uint32_t by_rank[7] = {0};
    int orbits_by_rank[7] = {0};
    for (size_t i = 0; i < count; ++i) {
        assert(orbits[i].rank >= 0 && orbits[i].rank <= 6);
        by_rank[orbits[i].rank] += orbits[i].size;
        ++orbits_by_rank[orbits[i].rank];
    }
    assert(memcmp(expected, by_rank, sizeof expected) == 0);
    assert(memcmp(expected_orbits, orbits_by_rank, sizeof expected_orbits) == 0);
}

static int binary_rank(uint32_t *rows, int height, int width) {
    int rank = 0;
    for (int j = 0; j < width; ++j) {
        uint32_t bit = UINT32_C(1) << j;
        int pivot = rank;
        while (pivot < height && !(rows[pivot] & bit)) ++pivot;
        if (pivot == height) continue;
        uint32_t chosen = rows[pivot];
        rows[pivot] = rows[rank];
        rows[rank++] = chosen;
        for (int i = rank; i < height; ++i)
            if (rows[i] & bit) rows[i] ^= chosen;
    }
    return rank;
}

static int entry(uint32_t t, int mode, int a, int b, int c) {
    int position = a*stride[mode] + b*stride[(mode+1)%3] + c*stride[(mode+2)%3];
    return (t >> position) & 1;
}

static int has_invertible_slice(uint32_t t) {
    for (int mode = 0; mode < 3; ++mode)
        for (int coefficients = 1; coefficients < 8; ++coefficients) {
            uint32_t slice[3] = {0};
            for (int a = 0; a < 3; ++a)
                if ((coefficients >> a) & 1)
                    for (int b = 0; b < 3; ++b)
                        for (int c = 0; c < 3; ++c)
                            slice[b] ^= (uint32_t)entry(t,mode,a,b,c) << c;
            if (binary_rank(slice,3,3) == 3) return 1;
        }
    return 0;
}

static void border_bounds(struct orbit *o) {
    int maximum = 0, minimum = 3, koszul_maximum = 0;
    for (int mode = 0; mode < 3; ++mode) {
        uint32_t flat[3] = {0}, koszul[9] = {0};
        for (int a = 0; a < 3; ++a)
            for (int b = 0; b < 3; ++b)
                for (int c = 0; c < 3; ++c)
                    if (entry(o->representative, mode, a, b, c)) {
                        flat[a] |= UINT32_C(1) << (3*b+c);
                        for (int x = 0; x < 3; ++x)
                            if (x != a)
                                koszul[3*(3-a-x)+c] ^= UINT32_C(1) << (3*x+b);
                    }
        int r = binary_rank(flat, 3, 9);
        if (r < minimum) minimum = r;
        if (r > maximum) maximum = r;
        r = binary_rank(koszul, 9, 9);
        if (r > koszul_maximum) koszul_maximum = r;
    }
    o->koszul = koszul_maximum;
    if (minimum < 3) {
        o->border_lower = o->border_upper = maximum;
        return;
    }
    /* In this format the Koszul determinant defines the fourth secant
       over the algebraic closure, including in characteristic two.
       For rank at most six, a regular slice normalizes the remaining
       slices to a commuting pair. See finite-field-censuses.md. */
    if (koszul_maximum <= 6) {
        assert(o->rank == 3 || has_invertible_slice(o->representative));
        o->border_lower = o->border_upper = 3;
    } else {
        o->border_lower = o->border_upper = (koszul_maximum+1)/2;
    }
    assert(o->border_upper <= o->rank);
}

static void algebra_orbits(uint8_t *label, const struct orbit *orbits) {
    uint32_t queue[GL3], orbit_count = 0;
    unsigned long covering_count = 0;
    uint32_t counts[7][6][6] = {{{0}}};
    puts("algebra_code,orbit_size,tensor_equivalence_code,tr,br_lower,br_upper");
    for (uint32_t root = 0; root < WORDS; ++root) {
        if (label[root] & 128) continue;
        struct orbit tensor = orbits[label[root]];
        label[root] |= 128;
        queue[0] = root;
        uint32_t end = 1;
        for (uint32_t start = 0; start < end; ++start) {
            uint32_t t = queue[start];
            uint32_t next[] = {cycle_all(t), transvection_all(t)};
            for (int g = 0; g < 2; ++g)
                if (!(label[next[g]] & 128)) {
                    assert((label[next[g]] & 127) == (label[root] & 127));
                    assert(end < GL3);
                    label[next[g]] |= 128;
                    queue[end++] = next[g];
                }
        }
        assert(GL3 % end == 0);
        ++orbit_count;
        covering_count += end;
        ++counts[tensor.rank][tensor.border_lower][tensor.border_upper];
        printf("%07x,%u,%07x,%d,%d,%d\n", root, end, tensor.representative, tensor.rank,
               tensor.border_lower, tensor.border_upper);
    }
    assert(covering_count == WORDS && orbit_count == 801168);
    for (int r = 0; r <= 6; ++r)
        for (int b = 0; b <= 5; ++b)
            for (int u = b; u <= 5; ++u)
                if (counts[r][b][u])
                    fprintf(stderr,"%d %d %d: %u\n",r,b,u,counts[r][b][u]);
    fprintf(stderr,"Algebra classes: %u\n", orbit_count);
}

int main(void) {
    for (int mode = 0; mode < 3; ++mode)
        for (int pos = 0; pos < 27; ++pos)
            mask[mode][(pos/stride[mode])%3] |= UINT32_C(1) << pos;
    uint8_t *label = malloc(WORDS);
    if (!label) return EXIT_FAILURE;
    struct orbit orbits[TENSOR_ORBITS];
    size_t count = tensor_orbits(label, orbits);
    assert(count == TENSOR_ORBITS);
    rank_orbits(label, orbits, count);
    for (size_t i = 0; i < count; ++i) {
        border_bounds(&orbits[i]);
        assert(orbits[i].border_lower == orbits[i].border_upper);
    }
    algebra_orbits(label, orbits);
    free(label);
    return EXIT_SUCCESS;
}
