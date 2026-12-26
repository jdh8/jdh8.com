---
layout: post
title: 《煉獄逃殺》決賽起始點數與選牌模擬推論（2 至 3 位活人局）
category: 麻將
tags: 日本麻將 麻雀一番街 煉獄逃殺
---

假設決賽桌三人合計 100 萬點，對手甲帶字一色大四喜（下稱字四喜），對手乙帶國士無雙十三面（下稱國士）。當三家起始持點為 40 萬、40 萬、20 萬（依序為我、字四喜、國士）時，我帶國士奪冠率高達 86.25%，改帶筒子或索子大四喜（下稱筒四喜、索四喜，合稱數牌四喜）各僅 59.24%。一旦把兩位對手的點數互換成 40 萬、20 萬、40 萬，國士立刻掉到 49.85%，數牌四喜反倒升上 70.90%。

先界定本文前提。這裡談的**籌碼深度**指進決賽時的起始持點，與局間買牌用的商店籌碼無關。假設每位活人都從這四副牌裡選一副。我只討論自己四副大牌都已做好、這場只想拚決賽冠軍的情境，不談高分榜路線。

我在[前文]({{ site.baseurl }}{% post_url 2026-12-06-riichi-city-purgatory-survival %})從長期打點效率將數牌四喜排在 T0，但拚冠軍時起始點差與擊飛門檻會改寫攻守價值。實戰開打前我看不到對面帶什麼，其他玩家也未必只想拚冠軍，後文所有已知配對比較都屬於條件最佳回應，不宣稱均衡解。想直接查特定桌況，底下互動查表可以先篩選。

## 決賽牌組奪冠率查表

切換場上活人數量、對手牌組與起始萬點，就能檢視筒子大四喜、索子大四喜、字一色大四喜與國士十三面的奪冠率。各組配點中最高者及落差不到 0.2 個百分點的選項會一併標色，實戰上不必硬分高下。

<link rel="stylesheet" href="{{ site.baseurl }}/assets/purgatory-final/lookup.css">
<div id="purgatory-final" class="sans" hidden>
<div class="choices">
<label>場上活人<select id="pf-mode">
<option value="3">三活人局</option>
<option value="2">兩活人加死靈局</option>
</select></label>
{% for seat in (1..2) %}
<label{% if seat == 2 %} id="pf-b-label"{% endif %}>
{% if seat == 1 %}對手甲<select id="pf-first">{% else %}對手乙<select id="pf-second">{% endif %}
<option value="PSZK">四種活人牌等機率</option>
<option value="PS">筒索大四喜各半</option>
<option value="custom">採用自訂比例</option>
</select></label>
{% endfor %}
<label id="pf-ghost-label">死靈<select id="pf-ghost">
<option value="PSZKpszGxy">十種死靈牌等機率</option>
<option value="PSZKpszxy">排除綠一色，其餘九種死靈等機率</option>
<option value="pszGxy">六種非頂級等機率</option>
<option value="PSZK">四種頂級等機率</option>
</select></label>
</div>
<div id="pf-weights">
<div class="choices">
<label id="pf-k1-label">對手甲：四喜 ↔ 國士<input id="pf-k1" type="range" value="30"><span class="mix" id="pf-mix1"></span></label>
<label id="pf-k2-label">對手乙：四喜 ↔ 國士<input id="pf-k2" type="range" value="30"><span class="mix" id="pf-mix2"></span></label>
<label>四喜之中：數牌 ↔ 字牌<input id="pf-z" type="range" value="85"></label>
<label>數牌之中：筒子 ↔ 索子<input id="pf-s" type="range" value="50"></label>
</div>
<small>國士比例逐家設定，後兩條由自訂比例的對手共用，兩家各自獨立抽樣。</small>
</div>
<div id="pf-map-area">
<strong>各種點數下該選什麼牌</strong>
<small>以萬點為單位，左軸是自己、上軸是對手甲。三活人時對手乙拿餘數，均分請勾選下方的三家均分。兩活人時死靈固定 10 萬，兩位活人合計最多 100 萬。格子標記最佳牌組，點格看下方的詳細勝率，筒索接近且居冠時合標「數」，其他不分高下的組合標「≈」。</small>
<table class="map" id="pf-map" aria-label="各種點數下該選什麼牌"></table>
</div>
<div class="choices">
<label>自家 <output id="pf-me-out"></output><input id="pf-me" type="range" min="5" step="5"></label>
<label>對手甲 <output id="pf-a-out"></output><input id="pf-a" type="range" min="5" max="90" step="5"></label>
<div><span id="pf-b-title"></span> <span id="pf-b-points"></span></div>
<label id="pf-equal-label"><input type="checkbox" id="pf-equal"> 三家均分</label>
</div>
<label id="pf-end-label"><input type="checkbox" id="pf-end"> 改採續打假設（兩活人先後被死靈擊飛也從缺）</label>
<div id="pf-table" class="mj-scroll" aria-live="polite">
<table class="mj-matrix">
<caption>各配點奪冠率一覽</caption>
<thead><tr><th>我方手牌</th><th>自家</th><th>對手甲</th><th class="pf-last"></th></tr></thead>
<tbody id="pf-results">
{% assign choices = "筒四喜 索四喜 字四喜 國士" | split: " " %}
{% for choice in choices %}<tr><th scope="row">{{ choice }}</th><td></td><td></td><td></td></tr>
{% endfor %}
</tbody>
</table>
</div>
<strong>輸入實際點數現算</strong>
<small>點數不必落在 5 萬格點。沿用上方的活人數、對手牌組與續打假設，在瀏覽器裡現場重跑同一套模擬，最多 100 萬局，局數越多越準。</small>
<div class="choices">
<label>自家萬點<input id="pf-live-me" type="number" min="0" max="1000" step="0.1" required></label>
<label>對手甲萬點<input id="pf-live-a" type="number" min="0" max="1000" step="0.1" required></label>
<label id="pf-live-b-label">對手乙萬點<input id="pf-live-b" type="number" min="0" max="1000" step="0.1" required></label>
<button type="button" id="pf-run">開始現算</button>
</div>
<div id="pf-live-table" class="mj-scroll" aria-live="polite" hidden>
<table class="mj-matrix">
<caption id="pf-live-status"></caption>
<thead><tr><th>我方手牌</th><th>自家</th><th>對手甲</th><th class="pf-last"></th></tr></thead>
<tbody id="pf-live-results">
{% for choice in choices %}<tr><th scope="row">{{ choice }}</th><td></td><td></td><td></td></tr>
{% endfor %}
</tbody>
</table>
</div>
</div>
<p id="pf-error" hidden>圖表資料載入失敗，請改由文末下載 CSV 檔查閱。</p>
<noscript>請改由文末下載 CSV 檔查閱。</noscript>
<script type="module" src="{{ site.baseurl }}/assets/purgatory-final/lookup.js"></script>

## 字四喜配國士，點差決定守成或追分

全桌 100 萬點，對手為字四喜與國士，下表按「我／字四喜／國士」萬點列出。

<div class="mj-scroll">
<table class="mj-matrix">
<thead><tr><th scope="col">我方／字四喜／國士<span class="mj-sub">萬點</span></th><th scope="col">筒四喜</th><th scope="col">索四喜</th><th scope="col">字四喜</th><th scope="col">國士</th></tr></thead>
<tbody>
<tr><th scope="row">20／60／20</th><td>29.02%</td><td>29.02%</td><td>0.40%</td><td class="mj-win">46.61%</td></tr>
<tr><th scope="row">35／30／35</th><td class="mj-win">60.66%</td><td class="mj-win">60.66%</td><td>0.25%</td><td>49.62%</td></tr>
<tr><th scope="row">35／35／30</th><td>58.04%</td><td>58.04%</td><td>0.40%</td><td class="mj-win">62.03%</td></tr>
<tr><th scope="row">40／20／40</th><td class="mj-win">70.90%</td><td class="mj-win">70.90%</td><td>0.22%</td><td>49.85%</td></tr>
<tr><th scope="row">40／40／20</th><td>59.24%</td><td>59.24%</td><td>1.55%</td><td class="mj-win">86.25%</td></tr>
<tr><th scope="row">60／20／20</th><td>83.66%</td><td>83.66%</td><td>4.39%</td><td class="mj-win">99.03%</td></tr>
<tr><th scope="row">三家均分</th><td class="mj-win">57.17%</td><td class="mj-win">57.17%</td><td>0.25%</td><td>49.47%</td></tr>
</tbody>
</table>
</div>

40/40/20 與 40/20/40 翻轉的關鍵在國士同聽。當我選國士時，七種字牌全被兩副國士涵蓋，字家榮和不到任何人。字家只要摸切六種老頭牌 {% include mj.liquid tiles="19m19p19s" %}，就會被兩家國士一炮雙響，我跟對手各收 64,000 點，字家瞬間掉 128,000 點。就算字家自己自摸，兩家國士各付 40,000 點，我們彼此的點差依然不動。

因此**兩副國士之間的點差只由國士自摸改變**。問題是國士倍率偏低，三人桌自摸一次只拉開 48,000 點，進單挑更剩 32,000 點。40/40/20 我領先國士 20 萬，帶國士先聯手打飛字家就很容易守住優勢。

換成 40/20/40 時，字家本來就容易先飛，帶國士跟對手 40 萬平手慢慢摸只有五五波。改帶數牌四喜雖然讓字家能榮和我，卻能狙擊國士摸切的中張，單次榮和 128,000 點就能拉開 256,000 點差距。但**切勿泛化成凡我跟國士同分就轉數牌**，像 20/60/20 我也跟國士同為 20 萬，字家高居 60 萬時仍該帶國士。

攤開模擬的 5 萬點格點，我持 **20、30、40、50 萬**時，國士對手點數分別在 **25、25、30、35 萬**以內皆以國士優先，再高才轉帶數牌四喜。這條分界僅適用 5 萬格點。

## 字四喜配索四喜，跟著領先者調整牌組

對手換為字四喜與索四喜，點數依「我／字四喜／索四喜」排列。三位活人的牌桌沒有死靈與綠一色，筒四喜與索四喜完全對稱，以下結論把筒索對調皆成立。

<div class="mj-scroll">
<table class="mj-matrix">
<thead><tr><th scope="col">我方／字四喜／索四喜<span class="mj-sub">萬點</span></th><th scope="col">筒四喜</th><th scope="col">索四喜</th><th scope="col">字四喜</th><th scope="col">國士</th></tr></thead>
<tbody>
<tr><th scope="row">15／20／65</th><td>10.33%</td><td>6.09%</td><td class="mj-win">11.84%</td><td>7.93%</td></tr>
<tr><th scope="row">40／10／50</th><td class="mj-win">39.76%</td><td>34.49%</td><td>36.33%</td><td>14.87%</td></tr>
<tr><th scope="row">60／20／20</th><td>70.47%</td><td class="mj-win">75.86%</td><td>67.23%</td><td>54.53%</td></tr>
<tr><th scope="row">20／60／20</th><td>19.73%</td><td>21.95%</td><td>11.22%</td><td class="mj-win">50.28%</td></tr>
<tr><th scope="row">三家均分</th><td>36.17%</td><td>36.29%</td><td>31.92%</td><td class="mj-win">36.52%</td></tr>
</tbody>
</table>
</div>

這張表剛好收齊四副牌各自出頭的劇本。15/20/65 大逆風時，我帶字四喜 11.84% 略勝筒四喜 10.33%，既避開低點字家直擊，又保留單次 160,000 點狙擊領先者的空間。40/10/50 小落後帶筒四喜保有追分路線，60/20/20 大領先則改跟索四喜同聽防直擊，75.86% 壓過筒四喜 70.47%。

20/60/20 字家領跑時，帶國士 50.28% 遠勝索四喜 21.95%。注意這裡**字家照樣能榮和索四喜**，國士只是讓自己不放槍給字家，並持續打擊他的老頭牌。三家均分時國士與數牌四喜只差零點幾個百分點，實戰不用硬分。

放大到 171 組非均分 5 萬格點，字家 **35 萬以上（共 78 格）**全由國士居首，最小領先至少 1.21 個百分點。字家 **25 萬以下（共 80 格）**時，國士則一格都拿不到第一。若兩位對手全帶字四喜，含均分在內的 **172 格**全是國士奪冠率最高，三家均分達 99.49%，數牌四喜各僅 36.17%。

## 盲選推演，三家均分的期望門檻

實戰看不到對面牌組，只能依流行度算期望值。這裡鎖定三家精確均分，假設兩對手選牌獨立同分布，且筒索各佔數牌總占比的一半。把 16 種有序配對按機率乘積加權後，固定數牌合計占比並調整字四喜占比（剩餘歸國士），用二分法即可找出國士與數牌四喜打平的字家門檻。

<div class="mj-scroll">
<table class="mj-matrix">
<caption>國士追上數牌四喜的字四喜占比</caption>
<thead><tr><th scope="col">數牌四喜合計</th><th scope="col">字四喜臨界</th></tr></thead>
<tbody>
<tr><th scope="row">0%</th><td>48.6%</td></tr>
<tr><th scope="row">10%</th><td>47.2%</td></tr>
<tr><th scope="row">20%</th><td>45.9%</td></tr>
<tr><th scope="row">30%</th><td>44.5%</td></tr>
<tr><th scope="row">40%</th><td>43.2%</td></tr>
<tr><th scope="row">50%</th><td>41.8%</td></tr>
</tbody>
</table>
</div>

場上數牌合計占比越高，字四喜的臨界門檻越低。預估字家比例高於門檻偏向國士，低於門檻則偏向數牌四喜。

補兩組表外算例更有感。若數牌合計 10%、字四喜 60%、國士 30%，我選國士的期望奪冠率達 **61.79%**，高於數牌四喜的 **47.96%**。若完全沒有環境資訊，以四副牌各 **25% 等機率基準**推算，筒四喜或索四喜各為 **43.56%**，國士 **27.59%**，字四喜 **18.62%**。這純屬假設分布下的條件期望，不能當成實測流行率，也不能直接套進不均分牌桌。

## 兩活人與死靈，十萬點照樣左右冠軍

決賽桌若只剩兩位活人，第三席會補上剛出局玩家的鏡像死靈，固定手持 10 萬點參戰且沒有奪冠資格。兩位活人的合計點數並不固定，最多 **100 萬點**；上方查表涵蓋合計 **10 萬至 100 萬點**之間的所有 5 萬格點，下表舉的例子皆為兩位活人合計 **90 萬點**。

<div class="mj-scroll">
<table class="mj-matrix">
<thead><tr><th scope="col">我方／對手<span class="mj-sub">萬點</span></th><th scope="col">對手</th><th scope="col">死靈</th><th scope="col">筒四喜</th><th scope="col">索四喜</th><th scope="col">字四喜</th><th scope="col">國士</th></tr></thead>
<tbody>
<tr><th scope="row">20／70</th><td>字四喜</td><td>字四喜</td><td>20.77%</td><td>20.77%</td><td>9.72%</td><td class="mj-win">93.12%</td></tr>
<tr><th scope="row">30／60</th><td>索四喜</td><td>字四喜</td><td>27.42%</td><td>19.76%</td><td class="mj-win">30.43%</td><td>9.45%</td></tr>
<tr><th scope="row">60／30</th><td>索四喜</td><td>字四喜</td><td>72.57%</td><td class="mj-win">80.23%</td><td>69.37%</td><td>33.82%</td></tr>
<tr><th scope="row">45／45</th><td>索四喜</td><td>筒純九</td><td>45.45%</td><td class="mj-win">50.00%</td><td>43.79%</td><td>5.05%</td></tr>
<tr><th scope="row">45／45</th><td>索四喜</td><td>索純九</td><td class="mj-win">54.55%</td><td>50.00%</td><td>48.12%</td><td>8.83%</td></tr>
<tr><th scope="row">45／45</th><td>國士</td><td>字四喜</td><td class="mj-win">81.31%</td><td class="mj-win">81.31%</td><td>0.21%</td><td>50.00%</td></tr>
<tr><th scope="row">65／25</th><td>國士</td><td>字四喜</td><td>92.49%</td><td>92.49%</td><td>3.81%</td><td class="mj-win">99.29%</td></tr>
<tr><th scope="row">45／45</th><td>國士</td><td>綠一色</td><td class="mj-win">93.84%</td><td>91.14%</td><td>1.94%</td><td>50.00%</td></tr>
</tbody>
</table>
</div>

只要活人對手帶字四喜，**190 種點數乘上 10 種死靈共 1,900 格**全數選國士最高，領先最少的一格仍勝過次佳選擇 **0.56 個百分點**（我 95 萬、對手 5 萬、死靈帶筒子純正九蓮）；就算我 20 萬、對手 70 萬、死靈同為字四喜，國士仍有 **93.12%**。活人對手換索四喜配字家死靈時，落後追分可考慮字四喜拚爆發，領先則偏向同聽索四喜防直擊。活人對手帶國士配字家死靈時，平手帶數牌四喜壓制，我 65 萬大幅領先對手的 25 萬則改選國士 99.29% 較容易守住優勢。

別輕看倍率低的 10 萬點死靈。活人 45 萬平手、對手帶索四喜時，死靈為筒子純正九蓮我帶筒四喜僅 **45.45%**，死靈換成索子純正九蓮就升到 **54.55%**（兩種情況同帶索四喜皆 50.00%）。差別在於死靈把牌切給誰。我選筒四喜時，筒子純正九蓮死靈會自摸筒子，卻會把索子切給對手。反過來死靈若是索子純正九蓮，就會自摸索子、把筒子切給我，光靠十萬點就拉出九個百分點落差。

### 死靈綠一色導致筒索不對稱的原因

同為活人各 45 萬、對手帶國士，這桌筒索並不對稱。十萬死靈可能帶綠一色，聽整門索子卻沒相應筒子版本，這是十種等權死靈裡筒索不對稱的來源。撞上綠一色死靈，它摸到中張索子就自己和走，摸到中張筒子會切出來給我的筒四喜榮和。這時實算我帶筒四喜 93.83770%，索四喜 91.13865%，差約 2.70 個百分點。其他九種死靈若彼此等權，筒索互換的差額相消。若綠一色出現率 <var>g</var>（0 到 1）、其餘九種均分剩餘機率，這桌我帶筒較索多約 **2.70 × <var>g</var> 個百分點**，十種等權下只剩約 0.27 個百分點，原理僅限這桌。

再補兩組表外的兩活人盲選算例，假設活人對手四副牌等機率、死靈十種牌型等機率且獨立。我 10 萬對上對手 80 萬時，國士 **15.94%**，筒四喜 **14.24%**，索四喜 **14.15%**。來到 45 萬平手時，筒四喜 **61.41%**，索四喜 **61.18%**，國士 **42.07%**。這組盲選裡筒與索的細微落差只因綠一色在索子，打破了鏡像對稱，因此這裡筒索不能對調。

## 模擬方法、誤差與程式碼說明

以上數據皆由 Rust 程式以蒙地卡羅法跑出，僅使用標準函式庫，並會自動用上所有 CPU 核心。這支程式最初以 C++17 撰寫，改寫為 Rust 後沿用同一個亂數產生器（MT19937）與種子，原有每一列數據逐位元組不變，此次僅新增兩活人的格點。各桌況共用同一批 100 萬副隨機洗牌與座次，固定隨機種子 20261222，運算時套用換座與筒索互換對稱加速，場上出現綠一色便不交換筒索。輸出 CSV 點數單位皆為萬點，100/3 表示三家精確均分，末四欄依序記錄 P、S、Z、K 奪冠百分率。百萬局下單一欄位的近似 95% 抽樣誤差最多約 ±0.10 個百分點，不保證整張表同時全落在範圍內。

至於查表區的「輸入實際點數現算」，是把同一份 Rust 程式編譯成 WebAssembly 在瀏覽器裡執行，同樣使用這個種子與同一批牌局，最多跑 **100 萬局**。不過現算不做換座與筒索互換平均，因此理論上完全相等的數字（例如兩家條件對稱時的 **50.00%**，或筒四喜與索四喜應同值的情況）在現算裡會有抽樣誤差範圍內的小出入，落在 5 萬格點時也可能與查表略有差距。

程式內建 10 種代碼，活人限用前四種，死靈十種都有可能。

- **P、S** 分別代表筒子與索子大四喜（皆為 9 面 4 倍）。
- **Z** 代表字一色大四喜（7 面 5 倍），**K** 代表國士無雙十三面（13 面 2 倍）。
- **p、s** 分別代表筒子與索子大三元（各 9 面 3 倍），**z** 為字一色大三元（7 面 4 倍）。
- **G** 為索子綠一色（聽二三四六八索為 3 倍，其餘索子為 2 倍）。
- **x、y** 代表聽整門筒子或索子的純正九蓮寶燈，或同聽同倍的四暗刻單騎（皆為 9 面 2 倍）。

起手與計分採以下設定。

- 每家 13 張手牌鎖死且不從牌山扣除，牌山由 27 種牌各 4 張共 108 張不放回抽出，保留 14 張王牌，單局最多摸打 94 張。
- 開局座次隨機，依原順序跳過已擊飛者輪流行動，摸進聽牌即自摸，否則摸切，見和必和並允許一炮雙響。
- 以每倍為基準，自摸向每位仍在桌上的對手各收 8,000 點，榮和向放槍者收 32,000 點。
- 所有和牌皆足額付清且允許扣至負分，同一張牌引發的和牌全數結清後再統一判定負分擊飛，恰好 0 點仍留桌。

結算規則皆屬依實戰觀察推測的模擬假設，並無官方確認。牌牆摸完後比較未出局活人點數，同分平分冠軍。主模型推測場上只剩最後一位活人時便直接記其奪冠，若同一張牌讓兩位活人同時被死靈擊飛則算冠軍從缺，兩活人奪冠率相加略低於 100% 的缺口即同時擊飛的模擬估計。從缺率隨兩位活人的點數變淺而急遽升高。合計 90 萬點（本文表格所舉深度）的最大從缺出現在兩活人各 45 萬皆帶字四喜、死靈帶數牌四喜時，兩位活人各得 **49.93535%**，從缺率 **0.1293%**（每百萬局 **1,293 局**）；全表最大從缺則出現在兩活人各只有 5 萬、三家（含 10 萬死靈）全帶字四喜時，兩位活人各得 **45.69235%**，從缺率 **8.6153%**（每百萬局 **86,153 局**）。整體而言，兩活人合計 80 萬點以上時各格從缺率都在 **0.17%** 以下，合計 35 萬點以上也都在 **0.75%** 以下，合計 30 萬點以下的短碼對稱桌才會升至 **3%** 上下乃至上述的 **8.6%**。實戰若改按座次決定擊飛先後，對任一格的影響不會超過該格自己的從缺率，因此深碼桌（如合計 90 萬點）的結論幾乎不受這個假設影響，但兩家都只剩幾萬點的短碼桌排名對此敏感，查表數字只能當參考。

不過實戰只剩一活一死靈時可能還會繼續打完，程式因此另備 `--to-end` 選項測試另一種推測。該模式下死靈同樣不能奪冠，但會打到牌牆摸完或全桌只餘一席才結束，兩位活人先後被擊飛亦算冠軍從缺。以我 50 萬、對手索四喜 40 萬、死靈筒四喜 10 萬為例，主模型下我帶索四喜 61.91% 略勝筒四喜 61.17%，改跑 `--to-end` 後索四喜掉到 57.75%，筒四喜維持 61.16%，最佳選擇確實會翻轉。底下提供完整程式碼、編譯指令與數據檔案供檢驗與重現。

- [模擬程式（Rust）]({{ site.baseurl }}/assets/purgatory-final/sim.rs)
- [奪冠率主表（CSV）]({{ site.baseurl }}/assets/purgatory-final/rates.csv)
- [奪冠率表（續打兩活人皆飛也從缺，CSV）]({{ site.baseurl }}/assets/purgatory-final/to-end.csv)
- [下載 analyze.py（Python CSV 數據檢核與盲選門檻計算程式）]({{ site.baseurl }}/assets/purgatory-final/analyze.py)
- [網頁互動查表原始碼（JS）]({{ site.baseurl }}/assets/purgatory-final/lookup.js)

只需要 Rust 編譯器 `rustc`，不需 Cargo 或任何外部套件，編譯執行即可重現兩張表格。最後一行則會把同一份原始碼編譯成網頁現算用的 `sim.wasm`（需先安裝 `wasm32-unknown-unknown` 目標）。

```sh
rustc --edition 2021 -O sim.rs -o sim
./sim > rates.csv
./sim --to-end > to-end.csv
python3 analyze.py
rustc --edition 2021 -O --target wasm32-unknown-unknown --crate-type cdylib -C strip=symbols sim.rs
```
