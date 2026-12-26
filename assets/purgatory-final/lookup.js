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
    field("b-label").hidden = field("map-area").hidden = a.hidden = field("equal-label").hidden = two;
    if (two) even.checked = false;
    field("b-title").textContent = two ? "死靈" : "對手乙";
    me.max = two ? 85 : 90;
    me.value = two ? 45 : 40;
    a.value = 40;
}

// The same ordered table also gives A's chance after exchanging A and me.
// The remainder belongs to B (three humans) or is the vacancy probability.
function odds(data, first, second, mine, theirs) {
    const other = mine === equal ? equal : 100 - mine - theirs;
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
    map.replaceChildren();
    function header(row, text) {
        const th = document.createElement("th");
        th.textContent = text;
        row.append(th);
    }
    const top = map.insertRow();
    header(top, "萬");
    for (let j = 5; j <= 90; j += 5) header(top, j);
    for (let i = 5; i <= 90; i += 5) {
        const row = map.insertRow();
        header(row, i);
        for (let j = 5; i + j < 100; j += 5) {
            const td = row.insertCell();
            const best = leaders(evaluate(i, j));
            td.dataset.best = best;
            td.textContent = symbols[best] || "≈";
            td.title = [i, j, 100 - i - j].join("／") + " 萬 · " +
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

let standard, extended;
function render(redraw = true) {
    const two = mode.value === "2";
    const x = field("first").value;
    const y = field(two ? "ghost" : "second").value;
    const toEnd = two && field("end").checked;
    const mine = even.checked ? equal : me.value;
    const theirs = even.checked ? equal : two ? 90 - mine : a.value;
    const wan = n => even.checked ? "均分" : n + " 萬";
    me.disabled = a.disabled = even.checked;
    field("me-out").textContent = wan(mine);
    field("a-out").textContent = wan(theirs);
    field("b-points").textContent = wan(100 - mine - theirs);
    field("last").textContent = two ? (toEnd ? "冠軍從缺" : "同時擊飛") : "對手乙";
    field("k1-label").hidden = x !== "custom";
    field("k2-label").hidden = y !== "custom";
    field("weights").hidden = x !== "custom" && y !== "custom";
    const first = distribution(x, "k1"), second = distribution(y, "k2");
    showMix("mix1", first);
    showMix("mix2", second);
    const data = toEnd ? extended : standard;
    const evaluate = (mine, theirs) => odds(data, first, second, mine, theirs);
    const rows = evaluate(mine, theirs);
    const best = leaders(rows);
    for (const [i, rates] of rows.entries()) {
        const cells = results.rows[i].cells;
        for (const [j, rate] of rates.entries()) {
            const cell = cells[j + 1];
            cell.classList.toggle("mj-win", j === 0 && best.includes(hands[i]));
            const value = two ? rate.toFixed(5).replace(/0{1,3}$/, "") : rate.toFixed(2);
            cell.textContent = value + "%";
        }
    }
    if (two) return;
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
        if (target === mode) switchMode();
        // Fixed scales: whichever slider moves pushes the other back under the total.
        if (target === me) a.value = Math.min(a.value, 95 - me.value);
        if (target === a) me.value = Math.min(me.value, 95 - a.value);
        render(![me, a, even].includes(target));
    });
    root.hidden = false;
} catch (error) {
    console.error(error);
    document.getElementById("pf-error").hidden = false;
}
