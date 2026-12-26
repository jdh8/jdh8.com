// rustc --edition 2021 -O sim.rs && ./sim > rates.csv
// ./sim --to-end > to-end.csv  (two humans, continue after the first human busts)
// Optional positional arguments: number of deals, seed.
// rustc --edition 2021 -O --target wasm32-unknown-unknown --crate-type cdylib -C strip=symbols sim.rs
// builds sim.wasm, which the lookup page runs on arbitrary starting scores.
#![allow(dead_code)]

use std::collections::BTreeMap;

const DRAWS: usize = 108 - 14;
const UNIT: i32 = 24; // One yakuman tsumo payment in thirds of 1,000 points.
// P/S/Z = big four winds, K = thirteen orphans, p/s/z = big three dragons,
// G = all green, x/y = double yakuman waiting on all pin/sou respectively.
const HANDS: &[u8; 10] = b"PSZKpszGxy";
const MIRROR: &[u8; 10] = b"SPZKspzGyx";
type Triple = [i32; 3];
type Seats = [usize; 3];
type Table = (usize, Triple, Seats); // humans, starting scores, hand indices

// Tiles: 1-9p, 1-9s, seven honors, 1m and 9m. Fixed hands take no tiles.
fn multiplier(hand: usize, tile: usize) -> i32 {
    let p = (tile < 9) as i32;
    let s = (9..18).contains(&tile) as i32;
    let z = (18..25).contains(&tile) as i32;
    match HANDS[hand] {
        b'P' => 4 * p,
        b'S' => 4 * s,
        b'Z' => 5 * z,
        b'K' => 2 * (tile >= 18 || tile % 9 == 0 || tile % 9 == 8) as i32,
        b'p' => 3 * p,
        b's' => 3 * s,
        b'z' => 4 * z,
        b'G' => s * if [10, 11, 12, 14, 16].contains(&tile) { 3 } else { 2 }, // 23468s
        b'x' => 2 * p,
        _ => 2 * s,
    }
}

// MT19937, so the deals match std::mt19937 in the original C++ program.
struct Rng {
    state: [u32; 624],
    index: usize,
}

impl Rng {
    fn new(seed: u32) -> Self {
        let mut state = [seed; 624];
        for i in 1..624 {
            let x = state[i - 1];
            state[i] = 1812433253u32.wrapping_mul(x ^ x >> 30).wrapping_add(i as u32);
        }
        Rng { state, index: 624 }
    }

    fn next(&mut self) -> u32 {
        if self.index == 624 {
            for i in 0..624 {
                let y = self.state[i] & 0x8000_0000 | self.state[(i + 1) % 624] & 0x7fff_ffff;
                self.state[i] = self.state[(i + 397) % 624] ^ y >> 1 ^ (y & 1) * 0x9908_b0df;
            }
            self.index = 0;
        }
        let mut y = self.state[self.index];
        self.index += 1;
        y ^= y >> 11;
        y ^= y << 7 & 0x9d2c_5680;
        y ^= y << 15 & 0xefc6_0000;
        y ^ y >> 18
    }

    // Rejection sampling keeps Fisher-Yates unbiased and portable.
    fn pick(&mut self, size: u32) -> usize {
        loop {
            let x = self.next();
            if x >= size.wrapping_neg() % size {
                return (x % size) as usize;
            }
        }
    }

    fn deal(&mut self) -> Deal {
        let mut order = [0, 1, 2];
        order.swap(2, self.pick(3));
        order.swap(1, self.pick(2));
        let mut wall = [0u8; 108];
        for (i, tile) in wall.iter_mut().enumerate() {
            *tile = i as u8 / 4;
        }
        for i in 0..DRAWS {
            wall.swap(i, i + self.pick(108 - i as u32));
        }
        Deal { order, wall: wall[..DRAWS].try_into().unwrap() }
    }
}

struct Deal {
    order: Seats,
    wall: [u8; DRAWS],
}

// Settle the whole draw (including both ron payments) before checking busts.
fn settle(score: &mut Triple, pay: &Triple, who: usize, a: usize, b: usize) {
    for opponent in [a, b] {
        if score[opponent] < 0 {
            continue;
        }
        let gain = if pay[who] != 0 { pay[who] } else { -4 * pay[opponent] };
        score[who] += gain;
        score[opponent] -= gain;
    }
}

type Pay = [Triple; 27];
fn payments(hand: Seats) -> Pay {
    let mut pay = [[0; 3]; 27];
    for (t, row) in pay.iter_mut().enumerate() {
        for i in 0..3 {
            row[i] = UNIT * multiplier(hand[i], t);
        }
    }
    pay
}

// Stop when fewer than two of the first 'seats' players remain.
fn play(d: &Deal, seats: usize, mut score: Triple, pay: &Pay) -> Triple {
    let [mut who, mut a, mut b] = d.order;
    for &tile in &d.wall {
        settle(&mut score, &pay[tile as usize], who, a, b);
        if score[0] < 0 || score[1] < 0 || score[2] < 0 {
            let remaining = (score[0] >= 0) as usize
                + (score[1] >= 0) as usize
                + (seats == 3 && score[2] >= 0) as usize;
            if remaining < 2 {
                break;
            }
        }
        if score[a] < 0 {
            (a, b) = (b, a);
        }
        (who, a, b) = (a, b, who);
    }
    score
}

// Split six units of credit among the top surviving humans. No survivor,
// no champion. A ghost never receives credit, even with the highest score.
fn credit(humans: usize, score: Triple) -> Triple {
    let best = *score[..humans].iter().max().unwrap();
    let mut result = [0; 3];
    if best < 0 {
        return result;
    }
    let share = 6 / score[..humans].iter().filter(|&&s| s == best).count() as i32;
    for i in 0..humans {
        if score[i] == best {
            result[i] = share;
        }
    }
    result
}

type Counts = [i64; 3];
fn simulate(&(humans, scores, hand): &Table, deals: &[Deal], to_end: bool) -> Counts {
    let pay = payments(hand);
    let mut counts = [0; 3];
    for d in deals {
        let won = credit(humans, play(d, if to_end { 3 } else { humans }, scores, &pay));
        for i in 0..humans {
            counts[i] += won[i] as i64;
        }
    }
    counts
}

// Exchange seats and simultaneously exchange pin/sou when possible.
// The all-green ghost breaks suit symmetry. Never exchange a ghost and a human.
fn equivalent(&(humans, scores, hand): &Table, mut visit: impl FnMut(Table, Seats)) {
    const ORDERS: [Seats; 6] =
        [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]];
    let orders = if humans == 3 { &ORDERS[..] } else { &[[0, 1, 2], [1, 0, 2]] };
    for &order in orders {
        let h = order.map(|i| hand[i]);
        let s = order.map(|i| scores[i]);
        visit((humans, s, h), order);
        if HANDS[hand[2]] != b'G' {
            let m = h.map(|i| HANDS.iter().position(|&c| c == MIRROR[i]).unwrap());
            visit((humans, s, m), order);
        }
    }
}

fn grid(to_end: bool, mut visit: impl FnMut(usize, Triple)) {
    // A step of 150 is 50,000 points. Include exact thirds as an extra row.
    if !to_end {
        for me in (150..2850).step_by(150) {
            for a in (150..3000 - me).step_by(150) {
                visit(3, [me, a, 3000 - me - a]);
            }
        }
        visit(3, [1000, 1000, 1000]);
    }
    // The ghost always starts with 100,000. The two humans share at most a million.
    for me in (150..3000).step_by(150) {
        for a in (150..=3000 - me).step_by(150) {
            visit(2, [me, a, 300]);
        }
    }
}

fn test() {
    let expected = [36, 36, 35, 26, 27, 27, 28, 23, 18, 18];
    for (i, sum) in expected.into_iter().enumerate() {
        assert_eq!((0..27).map(|t| multiplier(i, t)).sum::<i32>(), sum);
    }
    let mut rng = Rng::new(5489); // The 10000th output of a default std::mt19937.
    assert_eq!((0..10000).map(|_| rng.next()).last(), Some(4123659995));
    let pay = payments([0, 2, 3]);
    let mut s = [300, 1500, 1200];
    settle(&mut s, &pay[18], 0, 1, 2); // P discards an honor to Z and K.
    assert_eq!(s, [-372, 1980, 1392]);
    settle(&mut s, &pay[18], 2, 0, 1); // K keeps it, busted P pays nothing.
    assert_eq!(s, [-372, 1932, 1440]);
    assert_eq!(credit(2, [100, 100, 2800]), [3, 3, 0]);
    assert_eq!(credit(2, [-10, -50, 3060]), [0; 3]);
    assert_eq!(credit(2, [0, -50, 3050]), [6, 0, 0]);
    assert_eq!(credit(3, [1000, 1000, 1000]), [2, 2, 2]);
    let d = Deal { order: [0, 1, 2], wall: [18; DRAWS] };
    assert_eq!(play(&d, 2, [300, 2400, 300], &pay), [-372, 2880, 492]);
    let sweep = Deal { order: [2, 0, 1], wall: [18; DRAWS] };
    assert_eq!(credit(2, play(&sweep, 2, [24, 24, 2952], &pay)), [0; 3]);
    // After P busts, S and the ghost K alternate. Only K can win on honors.
    let duel = payments([0, 1, 3]);
    assert_eq!(play(&d, 2, [150, 2550, 300], &duel), [-42, 2550, 492]);
    assert_eq!(credit(2, play(&d, 3, [150, 2550, 300], &duel)), [0; 3]);
}

fn main() {
    use std::sync::atomic::{AtomicUsize, Ordering};
    test();
    let mut args: Vec<String> = std::env::args().skip(1).collect();
    let to_end = args.first().is_some_and(|a| a == "--to-end");
    if to_end {
        args.remove(0);
    }
    let n: usize = args.first().map_or(1000000, |a| a.parse().expect("number of deals"));
    assert!(n > 0);
    let mut rng = Rng::new(args.get(1).map_or(20261222, |a| a.parse().expect("seed")));
    let deals: Vec<Deal> = (0..n).map(|_| rng.deal()).collect();
    let mut jobs = Vec::new();
    grid(to_end, |humans, scores| {
        for a in 0..4 {
            for b in 0..4 {
                for c in 0..if humans == 3 { 4 } else { 10 } {
                    let table = (humans, scores, [a, b, c]);
                    let mut first = table;
                    equivalent(&table, |t, _| first = first.min(t));
                    if first == table {
                        jobs.push(table);
                    }
                }
            }
        }
    });
    let next = AtomicUsize::new(0);
    let threads = std::thread::available_parallelism().map_or(1, |n| n.get());
    let mut wins = vec![[0; 3]; jobs.len()];
    std::thread::scope(|scope| {
        let workers: Vec<_> = (0..threads)
            .map(|_| {
                scope.spawn(|| {
                    let mut done = Vec::new();
                    loop {
                        let i = next.fetch_add(1, Ordering::Relaxed);
                        let Some(job) = jobs.get(i) else { break };
                        done.push((i, simulate(job, &deals, to_end)));
                    }
                    done
                })
            })
            .collect();
        for worker in workers {
            for (i, counts) in worker.join().unwrap() {
                wins[i] = counts;
            }
        }
    });

    // Average interchangeable hands/seats so exact ties stay exact.
    let mut results = BTreeMap::<Table, (i64, i64)>::new();
    for (job, counts) in jobs.iter().zip(&wins) {
        equivalent(job, |t, order| {
            let (won, total) = results.entry(t).or_default();
            *won += counts[order[0]];
            *total += 6 * n as i64;
        });
    }

    // At one million deals, retain half-wins so the two human rates
    // sum to exactly 100% minus the probability of no champion.
    let mut out = String::from("humans,me,a,b,hand_a,hand_b,P,S,Z,K\n");
    grid(to_end, |humans, scores| {
        for a in 0..4 {
            for b in 0..if humans == 3 { 4 } else { 10 } {
                out += &humans.to_string();
                for s in scores {
                    out += &if s == 1000 { ",100/3".into() } else { format!(",{}", s / 30) };
                }
                out += &format!(",{},{}", HANDS[a] as char, HANDS[b] as char);
                for i in 0..4 {
                    let (won, total) = results[&(humans, scores, [i, a, b])];
                    out += &format!(",{:.5}", 100. * won as f64 / total as f64);
                }
                out.push('\n');
            }
        }
    });
    print!("{out}");
}

// WebAssembly interface: deal(n) draws the next n deals of the seeded stream,
// run(...) plays them at one table, and won(seat) reads each seat's credit.
#[cfg(target_arch = "wasm32")]
mod wasm {
    use super::*;
    use std::sync::Mutex;

    static STATE: Mutex<(Option<Rng>, Vec<Deal>, Counts)> = Mutex::new((None, Vec::new(), [0; 3]));

    #[no_mangle]
    pub extern "C" fn deal(n: usize) {
        let mut guard = STATE.lock().unwrap();
        let (rng, deals, _) = &mut *guard;
        let rng = rng.get_or_insert_with(|| Rng::new(20261222));
        *deals = (0..n).map(|_| rng.deal()).collect();
    }

    // Scores are in thirds of 1,000 points. Hands index "PSZKpszGxy".
    #[no_mangle]
    pub extern "C" fn run(
        humans: usize, to_end: bool,
        s0: i32, s1: i32, s2: i32, h0: usize, h1: usize, h2: usize,
    ) {
        let mut guard = STATE.lock().unwrap();
        let (_, deals, counts) = &mut *guard;
        *counts = simulate(&(humans, [s0, s1, s2], [h0, h1, h2]), deals, to_end);
    }

    #[no_mangle]
    pub extern "C" fn won(seat: usize) -> f64 {
        STATE.lock().unwrap().2[seat] as f64
    }
}
