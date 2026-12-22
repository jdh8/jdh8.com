// g++ -std=c++17 -O3 -fopenmp sim.cpp -o sim && ./sim > rates.csv
// ./sim --to-end > to-end.csv  (two humans, continue after the first human busts)
// Optional positional arguments: number of deals, seed. OpenMP is optional.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <map>
#include <random>
#include <string>
#include <string_view>
#include <tuple>
#include <vector>

using namespace std;

constexpr int draws = 108 - 14;
constexpr int unit = 24; // One yakuman tsumo payment in thirds of 1,000 points.
// P/S/Z = big four winds, K = thirteen orphans, p/s/z = big three dragons,
// G = all green, x/y = double yakuman waiting on all pin/sou respectively.
constexpr string_view hands = "PSZKpszGxy";
constexpr char mirror[] = "SPZKspzGyx";
using Triple = array<int, 3>;
using Table = tuple<int, Triple, Triple>; // humans, starting scores, hand indices

// Tiles: 1-9p, 1-9s, seven honors, 1m and 9m. Fixed hands take no tiles.
constexpr int multiplier(int hand, int tile) {
    bool p = tile < 9, s = tile >= 9 && tile < 18, z = tile >= 18 && tile < 25;
    switch (hands[hand]) {
    case 'P': return 4 * p;
    case 'S': return 4 * s;
    case 'Z': return 5 * z;
    case 'K': return 2 * (tile >= 18 || tile % 9 == 0 || tile % 9 == 8);
    case 'p': return 3 * p;
    case 's': return 3 * s;
    case 'z': return 4 * z;
    case 'G': // 23468s
        if (!s) return 0;
        return tile == 10 || tile == 11 || tile == 12 || tile == 14 || tile == 16 ? 3 : 2;
    case 'x': return 2 * p;
    case 'y': return 2 * s;
    default: abort();
    }
}

struct Deal {
    Triple order;
    array<unsigned char, draws> wall;
};

vector<Deal> sample(int n, unsigned seed) {
    mt19937 rng(seed);
    // Rejection sampling keeps Fisher-Yates unbiased and portable.
    auto pick = [&](uint32_t size) {
        uint32_t x;
        do x = rng(); while (x < -size % size);
        return x % size;
    };
    vector<Deal> deals(n);
    for (auto& d : deals) {
        d.order = {0, 1, 2};
        swap(d.order[2], d.order[pick(3)]);
        swap(d.order[1], d.order[pick(2)]);
        array<unsigned char, 108> wall;
        for (int i = 0; i < 108; ++i) wall[i] = i / 4;
        for (int i = 0; i < draws; ++i) {
            swap(wall[i], wall[i + pick(108 - i)]);
            d.wall[i] = wall[i];
        }
    }
    return deals;
}

// Settle the whole draw (including both ron payments) before checking busts.
inline void settle(Triple& score, const Triple& pay, int who, int a, int b) {
    auto transfer = [&](int opponent) {
        if (score[opponent] < 0) return;
        int gain = pay[who] ? pay[who] : -4 * pay[opponent];
        score[who] += gain;
        score[opponent] -= gain;
    };
    transfer(a);
    transfer(b);
}

using Pay = array<Triple, 27>;
Pay payments(Triple hand) {
    Pay pay;
    for (int t = 0; t < 27; ++t)
        for (int i = 0; i < 3; ++i) pay[t][i] = unit * multiplier(hand[i], t);
    return pay;
}

// Stop when fewer than two of the first 'seats' players remain.
Triple play(const Deal& d, int seats, Triple score, const Pay& pay) {
    auto [who, a, b] = d.order;
    for (int tile : d.wall) {
        settle(score, pay[tile], who, a, b);
        if (score[0] < 0 || score[1] < 0 || score[2] < 0) {
            int remaining = (score[0] >= 0) + (score[1] >= 0) +
                            (seats == 3 && score[2] >= 0);
            if (remaining < 2) break;
        }
        if (score[a] < 0) swap(a, b);
        tie(who, a, b) = make_tuple(a, b, who);
    }
    return score;
}

// Split six units of credit among the top surviving humans. No survivor,
// no champion. A ghost never receives credit, even with the highest score.
Triple credit(int humans, Triple score) {
    int best = *max_element(score.begin(), score.begin() + humans);
    if (best < 0) return {};
    int share = 6 / count(score.begin(), score.begin() + humans, best);
    Triple result{};
    for (int i = 0; i < humans; ++i)
        if (score[i] == best) result[i] = share;
    return result;
}

using Counts = array<int64_t, 3>;
Counts simulate(const Table& table, const vector<Deal>& deals, bool to_end) {
    auto [humans, scores, hand] = table;
    Pay pay = payments(hand);
    Counts counts{};
    for (auto& d : deals) {
        auto won = credit(humans, play(d, to_end ? 3 : humans, scores, pay));
        for (int i = 0; i < humans; ++i) counts[i] += won[i];
    }
    return counts;
}

// Exchange seats and simultaneously exchange pin/sou when possible.
// The all-green ghost breaks suit symmetry. Never exchange a ghost and a human.
template<class F>
void equivalent(Table table, F visit) {
    auto [humans, scores, hand] = table;
    Triple order{0, 1, 2};
    do {
        auto permute = [&](Triple x) -> Triple {
            return {x[order[0]], x[order[1]], x[order[2]]};
        };
        auto h = permute(hand);
        visit(Table{humans, permute(scores), h}, order);
        if (hands[hand[2]] != 'G') {
            for (auto& i : h) i = int(hands.find(mirror[i]));
            visit(Table{humans, permute(scores), h}, order);
        }
    } while (next_permutation(order.begin(), order.begin() + humans));
}

template<class F>
void grid(bool to_end, F visit) {
    // A step of 150 is 50,000 points. Include exact thirds as an extra row.
    if (!to_end) {
        for (int me = 150; me < 2850; me += 150)
            for (int a = 150; a < 3000 - me; a += 150)
                visit(3, Triple{me, a, 3000 - me - a});
        visit(3, Triple{1000, 1000, 1000});
    }
    for (int me = 150; me < 2700; me += 150)
        visit(2, Triple{me, 2700 - me, 300});
}

void test() {
    const int expected[] = {36, 36, 35, 26, 27, 27, 28, 23, 18, 18};
    for (int i = 0; i < 10; ++i) {
        int sum = 0;
        for (int t = 0; t < 27; ++t) sum += multiplier(i, t);
        assert(sum == expected[i]);
    }
    auto pay = payments({0, 2, 3});
    Triple s{300, 1500, 1200};
    settle(s, pay[18], 0, 1, 2); // P discards an honor to Z and K.
    assert((s == Triple{-372, 1980, 1392}));
    settle(s, pay[18], 2, 0, 1); // K keeps it, busted P pays nothing.
    assert((s == Triple{-372, 1932, 1440}));
    assert((credit(2, {100, 100, 2800}) == Triple{3, 3, 0}));
    assert((credit(2, {-10, -50, 3060}) == Triple{}));
    assert((credit(2, {0, -50, 3050}) == Triple{6, 0, 0}));
    assert((credit(3, {1000, 1000, 1000}) == Triple{2, 2, 2}));
    Deal d{{0, 1, 2}, {}};
    d.wall.fill(18);
    assert((play(d, 2, {300, 2400, 300}, pay) == Triple{-372, 2880, 492}));
    Deal sweep = d;
    sweep.order = {2, 0, 1};
    assert((credit(2, play(sweep, 2, {24, 24, 2952}, pay)) == Triple{}));
    // After P busts, S and the ghost K alternate. Only K can win on honors.
    auto duel = payments({0, 1, 3});
    assert((play(d, 2, {150, 2550, 300}, duel) == Triple{-42, 2550, 492}));
    assert((credit(2, play(d, 3, {150, 2550, 300}, duel)) == Triple{}));
}

int main(int argc, char** argv) {
    test();
    bool to_end = argc > 1 && string_view(argv[1]) == "--to-end";
    int arg = to_end ? 2 : 1;
    int n = argc > arg ? stoi(argv[arg]) : 1000000;
    if (n < 1) return 1;
    auto deals = sample(n, argc > arg + 1 ? stoul(argv[arg + 1]) : 20261222);
    vector<Table> jobs;
    grid(to_end, [&](int humans, Triple scores) {
        for (int a = 0; a < 4; ++a)
            for (int b = 0; b < 4; ++b)
                for (int c = 0; c < (humans == 3 ? 4 : 10); ++c) {
                    Table table{humans, scores, {a, b, c}};
                    Table first = table;
                    equivalent(table, [&](Table t, Triple) { first = min(first, t); });
                    if (first == table) jobs.push_back(table);
                }
    });
    vector<Counts> wins(jobs.size());
    #pragma omp parallel for schedule(dynamic)
    for (int i = 0; i < int(jobs.size()); ++i) wins[i] = simulate(jobs[i], deals, to_end);

    // Average interchangeable hands/seats so exact ties stay exact.
    map<Table, pair<int64_t, int64_t>> results;
    for (size_t j = 0; j < jobs.size(); ++j)
        equivalent(jobs[j], [&](Table t, Triple order) {
            auto& [won, total] = results[t];
            won += wins[j][order[0]];
            total += 6LL * n;
        });

    // At one million deals, retain half-wins so the two human rates
    // sum to exactly 100% minus the probability of no champion.
    cout << "humans,me,a,b,hand_a,hand_b,P,S,Z,K\n" << fixed << setprecision(5);
    grid(to_end, [&](int humans, Triple scores) {
        for (int a = 0; a < 4; ++a)
            for (int b = 0; b < (humans == 3 ? 4 : 10); ++b) {
                cout << humans;
                for (int s : scores) {
                    if (s == 1000) cout << ",100/3";
                    else cout << ',' << s / 30; // 10,000 points
                }
                cout << ',' << hands[a] << ',' << hands[b];
                for (int i = 0; i < 4; ++i) {
                    auto [won, total] = results.at({humans, scores, {i, a, b}});
                    cout << ',' << 100. * won / total;
                }
                cout << '\n';
            }
    });
}
