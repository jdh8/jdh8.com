const root = document.getElementById("purgatory-final");
const field = id => root.querySelector("#pf-" + id);
const hands = "PSZK";
const names = {
    P: "筒子大四喜", S: "索子大四喜", Z: "字一色大四喜", K: "國士十三面",
    p: "大三元筒子", s: "大三元索子", z: "大三元字一色", G: "綠一色索子",
    x: "筒子純九或同門雙倍四暗單", y: "索子純九或同門雙倍四暗單",
};
const mode = field("mode");
const me = field("me");
const a = field("a");
const map = field("map");
const results = field("results");
const even = field("equal");
const equal = "100/3";
const symbols = {P: "筒", S: "索", Z: "字", K: "國", PS: "數"};

async function load(file) {
    const response = await fetch(new URL(file, import.meta.url));
    if (!response.ok) throw new Error(response.statusText);
    const lines = (await response.text()).trim().split(/\r?\n/);
    const data = new Map();
    for (const line of lines.slice(1)) {
        const row = line.split(",");
        data.set(row.slice(0, 6).join(), row.slice(6).map(Number));
    }
    return data;
}

// A selected hand, a uniform set of hands, or the reader's nested splits:
// kokushi against the rest, then honours against suits, then pin against sou.
function distribution(selection, k) {
    if (selection !== "custom")
        return Array.from(selection, h => [h, 1 / selection.length]);
    const share = id => field(id).value / 100;
    const rest = 1 - share(k), suits = rest * (1 - share("z"));
    return [["P", suits * (1 - share("s"))], ["S", suits * share("s")],
        ["Z", rest * share("z")], ["K", share(k)]].filter(([, w]) => w);
}

function showMix(id, mix) {
    field(id).replaceChildren(...mix.map(([hand, weight]) => {
        const chip = document.createElement("span");
        chip.dataset.best = hand;
        chip.textContent = symbols[hand] + " " + Math.round(weight * 100) + "%";
        return chip;
    }));
}

function switchMode() {
    const two = mode.value === "2";
    field("end-label").hidden = field("ghost-label").hidden = !two;
    field("b-label").hidden = field("equal-label").hidden = field("live-b-label").hidden = two;
    if (two) even.checked = false;
    field("b-title").textContent = two ? "死靈" : "對手乙";
    // The ghost always holds 100,000, so two humans may share the whole million.
    me.max = a.max = two ? 95 : 90;
    me.value = a.value = field("live-me").value = field("live-a").value = two ? 45 : 40;
    field("live-b").value = 20;
}

// The same ordered table also gives A's chance after exchanging A and me.
// The remainder belongs to B (three humans) or is the vacancy probability.
function odds(data, first, second, mine, theirs) {
    const other = mine === equal ? equal : mode.value === "2" ? 10 : 100 - mine - theirs;
    const out = Array.from(hands, () => [0, 0, 0]);
    for (const [x, px] of first) {
        for (const [y, py] of second) {
            const win = data.get([mode.value, mine, theirs, other, x, y].join());
            out.forEach((r, i) => {
                const opposite = data.get([mode.value, theirs, mine, other, hands[i], y].join());
                const rival = opposite[hands.indexOf(x)];
                r[0] += px * py * win[i];
                r[1] += px * py * rival;
                r[2] += px * py * Math.max(0, 100 - win[i] - rival);
            });
        }
    }
    return out;
}

function leaders(rows) {
    const best = Math.max(...rows.map(r => r[0]));
    return Array.from(hands).filter((_, i) => best - rows[i][0] < 0.2 - 1e-9).join("");
}

function drawMap(evaluate) {
    const max = +me.max;
    map.replaceChildren();
    function header(row, text) {
        const th = document.createElement("th");
        th.textContent = text;
        row.append(th);
    }
    const top = map.insertRow();
    header(top, "萬");
    for (let j = 5; j <= max; j += 5) header(top, j);
    for (let i = 5; i <= max; i += 5) {
        const row = map.insertRow();
        header(row, i);
        for (let j = 5; i + j <= max + 5; j += 5) {
            const td = row.insertCell();
            const best = leaders(evaluate(i, j));
            td.dataset.best = best;
            td.textContent = symbols[best] || "≈";
            td.title = [i, j, max > 90 ? 10 : 100 - i - j].join("／") + " 萬 · " +
                Array.from(best, h => names[h]).join("、");
            td.addEventListener("click", () => {
                even.checked = false;
                me.value = i;
                a.value = j;
                render(false);
            });
        }
    }
}

function show(body, rows, two) {
    const best = leaders(rows);
    for (const [i, rates] of rows.entries()) {
        const cells = body.rows[i].cells;
        for (const [j, rate] of rates.entries()) {
            const cell = cells[j + 1];
            cell.classList.toggle("mj-win", j === 0 && best.includes(hands[i]));
            const value = two ? rate.toFixed(5).replace(/0{1,3}$/, "") : rate.toFixed(2);
            cell.textContent = value + "%";
        }
    }
}

// Any change to the table stops a running simulation and hides its stale result.
let worker;
function stop() {
    worker?.terminate();
    worker = null;
    field("live-table").hidden = true;
    field("run").textContent = "開始現算";
}

function simulate(first, second) {
    const two = mode.value === "2";
    const inputs = ["me", "a", "b"].slice(0, two ? 2 : 3).map(id => field("live-" + id));
    const points = inputs.map(input => +input.value);
    inputs[1].setCustomValidity(two && points[0] + points[1] > 100 ? "兩位活人合計最多 100 萬" : "");
    if (!inputs.every(input => input.reportValidity())) return;
    const status = field("live-status");
    status.textContent = "載入中";
    field("live-table").hidden = false;
    field("live-table").querySelectorAll("td").forEach(td => td.textContent = "");
    field("run").textContent = "停止";
    worker = new Worker(new URL("sim-worker.js", import.meta.url));
    worker.onerror = () => status.textContent = "模擬程式載入失敗";
    worker.onmessage = ({data: {done, total, rows}}) => {
        show(field("live-results"), rows, two);
        // 95% bound for one rate: 1.96 × 50 / √n percentage points.
        status.textContent = points.concat(two ? 10 : []).join("／") + " 萬 · 已模擬 " + done / 1e4 +
            " 萬局，誤差約 ±" + (98 / Math.sqrt(done)).toFixed(2) + " 個百分點";
        if (done === total) field("run").textContent = "開始現算";
    };
    // Scores are in thirds of 1,000 points, as in sim.rs.
    worker.postMessage({humans: +mode.value, toEnd: two && field("end").checked,
        scores: points.concat(10).slice(0, 3).map(p => Math.round(p * 30)), first, second});
}

let standard, extended;
function render(redraw = true) {
    const two = mode.value === "2";
    const x = field("first").value;
    const y = field(two ? "ghost" : "second").value;
    const toEnd = two && field("end").checked;
    const mine = even.checked ? equal : me.value;
    const theirs = even.checked ? equal : a.value;
    const wan = n => even.checked ? "均分" : n + " 萬";
    me.disabled = a.disabled = even.checked;
    field("me-out").textContent = wan(mine);
    field("a-out").textContent = wan(theirs);
    field("b-points").textContent = wan(two ? 10 : 100 - mine - theirs);
    for (const th of root.querySelectorAll(".pf-last"))
        th.textContent = two ? (toEnd ? "冠軍從缺" : "同時擊飛") : "對手乙";
    field("k1-label").hidden = x !== "custom";
    field("k2-label").hidden = y !== "custom";
    field("weights").hidden = x !== "custom" && y !== "custom";
    const first = distribution(x, "k1"), second = distribution(y, "k2");
    showMix("mix1", first);
    showMix("mix2", second);
    const data = toEnd ? extended : standard;
    const evaluate = (mine, theirs) => odds(data, first, second, mine, theirs);
    show(results, evaluate(mine, theirs), two);
    if (redraw) drawMap(evaluate);
    map.querySelector(".current")?.classList.remove("current");
    if (!even.checked) map.rows[mine / 5].cells[theirs / 5].classList.add("current");
}

try {
    [standard, extended] = await Promise.all([load("rates.csv"), load("to-end.csv")]);
    for (const id of ["first", "second", "ghost"]) {
        const select = field(id);
        for (const [hand, name] of Object.entries(names)) {
            if (id === "ghost" || hands.includes(hand)) select.add(new Option(name, hand));
        }
    }
    field("first").value = "Z";
    field("second").value = "S";
    switchMode();
    render();
    root.addEventListener("input", ({target}) => {
        stop();
        if (target.type === "number") return;
        if (target === mode) switchMode();
        // Fixed scales: whichever slider moves pushes the other back under the total.
        const total = +me.max + 5;
        if (target === me) a.value = Math.min(a.value, total - me.value);
        if (target === a) me.value = Math.min(me.value, total - a.value);
        render(![me, a, even].includes(target));
    });
    field("run").addEventListener("click", () => {
        if (worker) return stop();
        const two = mode.value === "2";
        simulate(distribution(field("first").value, "k1"),
            distribution(field(two ? "ghost" : "second").value, "k2"));
    });
    root.hidden = false;
} catch (error) {
    console.error(error);
    document.getElementById("pf-error").hidden = false;
}
