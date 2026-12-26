// Runs sim.wasm (built from sim.rs) on one table and reports running win rates.
const ready = fetch("sim.wasm").then(r => r.arrayBuffer()).then(WebAssembly.instantiate);
const hands = "PSZKpszGxy";
const total = 1e6, chunk = 1e4;

onmessage = async ({data: {humans, toEnd, scores, first, second}}) => {
    const {deal, run, won} = (await ready).instance.exports;
    const rows = Array.from("PSZK", () => [0, 0, 0]);
    for (let done = chunk; done <= total; done += chunk) {
        deal(chunk);
        for (const [i, row] of rows.entries()) {
            for (const [x, px] of first) {
                for (const [y, py] of second) {
                    run(humans, toEnd, ...scores, i, hands.indexOf(x), hands.indexOf(y));
                    // The last column is B (three humans) or the vacancy.
                    const last = humans === 3 ? won(2) : 6 * chunk - won(0) - won(1);
                    [won(0), won(1), last].forEach((n, j) => row[j] += px * py * n);
                }
            }
        }
        postMessage({done, total, rows: rows.map(r => r.map(n => n / (.06 * done)))});
    }
};
