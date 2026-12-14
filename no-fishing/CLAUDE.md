# 禁止垂釣！（No Fishing）

3D 第一人稱潛行釣魚遊戲。玩家偷偷進入石門水庫釣魚，躲避巡邏的管理員，把漁獲帶回停車場撤離換錢。

## 專案鐵則

1. **不連任何外部網站。** three.js 內嵌在成品裡，執行時零外部請求，離線可玩。不要改成 CDN。
2. **不要把 three.js 升級成 ES 模組版。** 成品必須是雙擊就能開的單一 HTML，ES 模組在 `file://` 下會被瀏覽器擋掉。
3. 改完一定要跑 `python3 build.py --debug && node test/smoke.js`，確認零 JS 錯誤。

## 檔案

```
src.html          唯一的原始碼（約 2400 行，HTML + CSS + JS 都在裡面）
libs/three.min.js three.js r128，取自 npm 官方套件 three@0.128.0
build.py          把兩者合成 no-fishing.html
test/smoke.js     Playwright 冒煙測試
no-fishing.html   建置產物（可直接雙擊開）
```

### 建置

```bash
python3 build.py            # → no-fishing.html
python3 build.py --debug    # 另外產生 debug.html，多一個 window.__dbg 測試掛鉤
```

`src.html` 裡的 `/*__THREE__*/` 是函式庫的插入點，不要刪掉。

### 函式庫來源

three.js r128（0.128.0），MIT 授權，來自 npm 官方套件。可用 `npm pack three@0.128.0` 自行核對，SHA-256 開頭 `9274bbce`。選 r128 是因為它用傳統 `<script>` 就能載入。

## 程式架構

`src.html` 的 `<script>` 由上而下分成這些區塊：

| 區塊 | 內容 |
|---|---|
| `CONFIG` | 所有手感數值集中在這裡：移動、跳躍、視角、鏡頭、地圖邊界、布娃娃 |
| `WATERS` / `inWater` / `waterDepth01` / `pushOutWater` | 三塊水域的幾何與判定 |
| `World` | 場景建置：地面、道路、水域、大壩、公園樹林、蘆葦、告示牌、建築。產出 `obstacles`（擋路）與 `covers`（擋視線不擋路） |
| `makeDoll(pal)` | 角色模型與動作。誇張滑稽的走跑跳，加上 11 質點 Verlet 布娃娃。傳 `pal` 可換配色與帽子 |
| `ITEMS` / `inventory` | 道具表與物品欄。加新道具只要往 `ITEMS` 加一筆 |
| 第二階段 | 場景道具、拾取、投擲物理、聲音事件（`sounds` 陣列） |
| 第三階段 `WD` / `ZONES` / `stepWarden` | 管理員 AI：巡邏／懷疑／追逐狀態機，視線錐＋聽覺 |
| 第六階段 `ANGLERS` / `stepAngler` | AI 釣客：自己釣魚、被追會逃、可被陷害 |
| 第五階段 `SAVE` / `ESC` / `showSettle` / `SHOP` | 永久資產、撤離、結算、商店 |
| 第四階段 `SPECIES` / `FS` / `stepFishing` | 釣魚：蓄力拋竿、等待、提竿、收線張力小遊戲 |
| `player` / `collide` | 玩家狀態與碰撞 |
| 輸入 / UI / 主迴圈 | 鍵鼠、觸控、HUD、`update()` |

### 關鍵設計

- **聲音事件**是串起各系統的核心。`addSound(x,y,z,radius,color,show)` 把事件推進 `sounds` 陣列，管理員每幀掃描這個陣列決定要不要去查看。腳步聲、投擲物落地、拋竿水花、收線掙扎都走這條路。`show=false` 代表不畫出黃圈（腳步聲用）。
- **三位管理員各有巡邏分區**（`ZONES`），但進入追擊後不受分區限制。偵測對象包含玩家和所有 AI 釣客，誰最顯眼追誰。
- **`World.covers`（蘆葦）擋視線但不擋路**，是潛行的關鍵。`sightBlocked()` 同時檢查 `obstacles` 和 `covers`。
- **魚的稀有度看 `waterDepth01()`**，離水域中心越近越稀有。所以拋得越遠越好。
- 布娃娃用世界座標的獨立網格（`rd`），動畫骨架用另一組（`holder`），同時只顯示一組。

### 常用的調整點

```js
CONFIG.player.walkSpeed / runSpeed / jumpVel / airControl / landRecover
CONFIG.camera.fov / tpDist / tpHeight
WD.visRange / visHalf / walk / run / catchDist / susUp / susDown / loseTime
ITEMS.<id>.noise / bounce / value
SPECIES[].v / fight / depth        // 魚價、掙扎強度、偏好水深
SHOP[].cost
STRAIGHT_T / THROW_QUICK / THROW_AIM
```

## 操作

WASD 移動、滑鼠轉視角（鎖定失效時按住左鍵拖曳，方向鍵也可以）、Shift 跑、Ctrl 蹲、Space 跳、
E 撿道具／在車旁按住撤離、F 釣魚（蓄力→拋竿→提竿→收線）、左鍵丟道具、右鍵按住瞄準、
1～7 切物品欄、V 切視角、K 測試倒地。手機有虛擬搖桿與功能鍵。

## 目前進度

企劃六階段都有可玩的版本：

- 第一階段 場景與第一人稱控制器 — 完成
- 第二階段 道具拾取與投擲 — 完成
- 第三階段 管理員 AI — 完成（三位，分區巡邏）
- 第四階段 釣魚系統 — 完成（六種魚，重量與價值浮動）
- 第五階段 撤離、結算、商店、永久資產 — 完成
- 第六階段 多人連線 — **改做單機 AI 釣客**，真正的連線還沒做

### 已知待辦

- 全遊戲沒有音效與背景音樂
- 第三人稱鏡頭沒有碰撞，會穿進樹裡
- 第一人稱手持物是相機子物件，靠近物體會穿模
- 商店的「碳纖維釣竿」買了只是旗標，還沒有實際效果
- 多場景（森林湖泊、海岸）還沒做
- 真正的多人連線沒做。要做的話評估過四條路：artifact 內建連線、區域網路 Node 伺服器、雲端即時服務、以及目前採用的單機 AI 對手
