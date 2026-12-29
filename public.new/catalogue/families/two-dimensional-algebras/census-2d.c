#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

/* Field integers encode coefficients of 1,t,t^2 from least significant. */
enum { MAX_Q = 9, MAX_HALF = 6561, MAX_ORBIT = 5760 };
struct field {
    unsigned q, p, degree;
    unsigned modulus[3];  /* Low coefficients of the monic modulus */
};

static struct field field;
static unsigned q, place[9], addition[MAX_Q][MAX_Q], product[MAX_Q][MAX_Q];
static unsigned opposite[MAX_Q], inverse[MAX_Q];
static uint32_t images[3][2][MAX_HALF];

static unsigned encode_polynomial(const unsigned *v) {
    unsigned result = 0;
    for (unsigned i = field.degree; i-- > 0;) result = result*field.p + v[i];
    return result;
}

static void make_field(void) {
    q = field.q;
    unsigned p = field.p;
    for (unsigned a = 0; a < q; ++a)
        for (unsigned b = 0; b < q; ++b) {
            unsigned va[3] = {0}, vb[3] = {0}, plus[3] = {0}, times[5] = {0};
            unsigned x = a, y = b;
            for (unsigned k = 0; k < field.degree; ++k) {
                va[k] = x % p; x /= p;
                vb[k] = y % p; y /= p;
                plus[k] = (va[k]+vb[k]) % p;
            }
            addition[a][b] = encode_polynomial(plus);
            if (!addition[a][b]) opposite[a] = b;
            for (unsigned i = 0; i < field.degree; ++i)
                for (unsigned j = 0; j < field.degree; ++j)
                    times[i+j] = (times[i+j]+va[i]*vb[j]) % p;
            for (unsigned deg = 2*field.degree-1; deg-- > field.degree;)
                for (unsigned j = 0; j < field.degree; ++j) {
                    unsigned *term = &times[deg-field.degree+j];
                    *term = (*term+p*p-times[deg]*field.modulus[j]) % p;
                }
            product[a][b] = encode_polynomial(times);
            if (product[a][b] == 1) inverse[a] = b;
        }
    place[0] = 1;
    for (unsigned i = 1; i <= 8; ++i) place[i] = place[i-1]*q;
    for (unsigned a = 1; a < q; ++a) assert(product[a][inverse[a]] == 1);
}

static unsigned primitive(void) {
    for (unsigned a = 1; a < q; ++a) {
        unsigned b = a, order = 1;
        while (b != 1) {
            b = product[b][a];
            ++order;
            assert(order < q);
        }
        if (order == q-1) return a;
    }
    abort();
}

static void decode(unsigned index, unsigned t[8], unsigned length) {
    for (unsigned i = 0; i < length; ++i) {
        t[i] = index % q;
        index /= q;
    }
}

/* Encode each contribution in eight nibbles for odd fields.
   In characteristic two, base-q digits combine directly by XOR. */
static void make_action(void) {
    unsigned root = primitive(), neg = opposite[1];
    const unsigned matrices[3][2][2][2] = {
        {{{1,1},{0,1}},{{1,neg},{0,1}}},
        {{{1,0},{1,1}},{{1,0},{neg,1}}},
        {{{root,0},{0,1}},{{inverse[root],0},{0,1}}}
    };
    for (unsigned h = 0; h < 3; ++h) {
        unsigned coefficients[8][8];
        for (unsigned a = 0; a < 2; ++a)
            for (unsigned b = 0; b < 2; ++b)
                for (unsigned c = 0; c < 2; ++c)
                    for (unsigned i = 0; i < 2; ++i)
                        for (unsigned j = 0; j < 2; ++j)
                            for (unsigned k = 0; k < 2; ++k) {
                                unsigned l = matrices[h][0][a][i];
                                unsigned r = product[matrices[h][1][j][b]][matrices[h][1][k][c]];
                                coefficients[4*a+2*b+c][4*i+2*j+k] = product[l][r];
                            }
        for (unsigned half = 0; half < 2; ++half)
            for (unsigned word = 0; word < place[4]; ++word) {
                unsigned digits[8];
                decode(word, digits, 4);
                uint32_t code = 0;
                for (unsigned row = 0; row < 8; ++row) {
                    unsigned y = 0;
                    for (unsigned j = 0; j < 4; ++j)
                        y = addition[y][product[coefficients[row][j+4*half]][digits[j]]];
                    code += field.p == 2 ? y*place[row] : (uint32_t)y << (4*row);
                }
                images[h][half][word] = code;
            }
    }
}

static unsigned move(unsigned g, unsigned x) {
    unsigned lo = images[g][0][x % place[4]];
    unsigned hi = images[g][1][x / place[4]];
    if (field.p == 2) return lo ^ hi;
    unsigned result = 0;
    for (unsigned i = 0; i < 8; ++i) {
        result += place[i] * addition[lo & 15][hi & 15];
        lo >>= 4;
        hi >>= 4;
    }
    return result;
}

static unsigned nonzero_minor(unsigned a, unsigned b, unsigned c, unsigned d) {
    return product[a][d] != product[b][c];
}

static unsigned flattening_rank(const unsigned t[8], unsigned mode) {
    unsigned rows[2][4];
    for (unsigned a = 0; a < 2; ++a)
        for (unsigned b = 0; b < 2; ++b)
            for (unsigned c = 0; c < 2; ++c) {
                unsigned index[] = {a,b,c};
                rows[index[mode]][2*index[(mode+1)%3]+index[(mode+2)%3]] = t[4*a+2*b+c];
            }
    for (unsigned i = 0; i < 4; ++i)
        for (unsigned j = i+1; j < 4; ++j)
            if (nonzero_minor(rows[0][i],rows[0][j],rows[1][i],rows[1][j])) return 2;
    return 1;
}

static unsigned tensor_rank(unsigned code, const unsigned t[8]) {
    if (!code) return 0;
    unsigned a = flattening_rank(t,0), b = flattening_rank(t,1), c = flattening_rank(t,2);
    if (a+b+c < 6) return a == 2 || b == 2 || c == 2 ? 2 : 1;
    unsigned roots = 0;
    for (unsigned x = 0; x <= q; ++x) {
        unsigned m[4];
        for (unsigned i = 0; i < 4; ++i)
            m[i] = x == q ? t[4+i] : addition[t[i]][product[x][t[4+i]]];
        roots += !nonzero_minor(m[0],m[1],m[2],m[3]);
    }
    assert(roots <= 2);
    return roots == 2 ? 2 : 3;
}

static int add_if_new(uint8_t *seen, unsigned word) {
    uint8_t *cell = &seen[word >> 3], bit = 1U << (word & 7);
    if (*cell & bit) return 0;
    *cell |= bit;
    return 1;
}

static void census(void) {
    make_field();
    make_action();
    uint8_t *seen = calloc((place[8]+7)/8, 1);
    if (!seen) exit(EXIT_FAILURE);
    unsigned queue[MAX_ORBIT], counts[4] = {0}, total = 0, cover = 0;
    unsigned group_order = (q*q-1)*(q*q-q);
    for (unsigned rep = 0; rep < place[8]; ++rep) {
        if (!add_if_new(seen, rep)) continue;
        unsigned coefficients[8];
        decode(rep, coefficients, 8);
        unsigned rank = tensor_rank(rep, coefficients);
        queue[0] = rep;
        unsigned end = 1;
        for (unsigned start = 0; start < end; ++start)
            for (unsigned g = 0; g < 3; ++g) {
                unsigned next = move(g, queue[start]);
                if (add_if_new(seen, next)) {
                    assert(end < group_order && end < MAX_ORBIT);
                    queue[end++] = next;
                }
            }
        assert(group_order % end == 0);
        ++counts[rank];
        ++total;
        cover += end;
        printf("%u,", q);
        for (unsigned i = 0; i < 8; ++i) putchar('0'+coefficients[i]);
        printf(",%u,%u,%u\n", rank, rank < 2 ? rank : 2, end);
    }
    assert(cover == place[8]);
    assert(total == q*q*q*q+q*q*q+4*q*q+(field.p == 2 ? 3 : 4)*q+(field.p < 5 ? 6 : 7));
    fprintf(stderr, "F%u: %u %u %u %u. Total %u\n", q, counts[0], counts[1], counts[2], counts[3], total);
    free(seen);
}

int main(void) {
    const struct field fields[] = {{2,2,1,{0}},{3,3,1,{0}},{4,2,2,{1,1}},
        {5,5,1,{0}},{7,7,1,{0}},{8,2,3,{1,1,0}},{9,3,2,{1,0}}};
    puts("q,code,tr,br,orbit_size");
    for (unsigned i = 0; i < sizeof fields/sizeof fields[0]; ++i) {
        field = fields[i];
        census();
    }
    return EXIT_SUCCESS;
}
