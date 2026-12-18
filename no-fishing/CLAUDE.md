# 禁止垂釣！（No Fishing）

3D 第一人稱潛行釣魚遊戲，核心玩法是「搜打撤」：搜（釣魚、撿值錢道具）、打（用道具攻擊 AI 釣客或管理員）、撤（帶著東西逃離）。關卡是三張用地形編輯器畫的地圖：簡單　水庫、中等　濕地、微複雜　河流（檔名 beginner／easy／complex）。原版寫死在程式裡的石門水庫已經從選關拿掉，`makeReservoirWorld` 只在開場墊底用，地圖圖片解碼完就換成第一關。

## 專案鐵則

1. **不連任何外部網站。** three.js 內嵌在成品裡，執行時零外部請求，離線可玩。不要改成 CDN。
2. **不要把 three.js 升級成 ES 模組版。** 成品必須是雙擊就能開的單一 HTML，ES 模組在 `file://` 下會被瀏覽器擋掉。
3. **測試時一律靜音。** 用 `debug.html` 測（建置時已強制靜音），不要拿正式版 `no-fishing.html` 自動測試。
4. 改完一定要跑 `python3 build.py --debug && node test/smoke.js`，確認零 JS 錯誤。

## 檔案

```
src.html          唯一的原始碼（HTML + CSS + JS 都在裡面）
libs/three.min.js three.js r128，取自 npm 官方套件 three@0.128.0
maps/*.json       地形編輯器匯出的地圖（beginner／easy／complex），建置時塞進成品
build.py          把以上合成 no-fishing.html
test/smoke.js     Playwright 冒煙測試
no-fishing.html   建置產物（可直接雙擊開）
vercel.json       Vercel 網站設定：/ 打開遊戲、安全標頭（只能載入自己的內容，不能連外）
.vercelignore     網站上只放 no-fishing.html，原始碼、地圖、測試、說明都不公開
```

### 建置

```bash
python3 build.py            # → no-fishing.html
python3 build.py --debug    # 另外產生 debug.html，多一個 window.__dbg 測試掛鉤
                            # __dbg.ev('程式碼') 可在遊戲內部作用域執行，用來測試內部函式
```

`src.html` 裡的 `/*__THREE__*/` 是函式庫的插入點、`/*__MAPS__*/{}` 是地圖的插入點，都不要刪掉。新增地圖：把 JSON 放進 `maps/`、在 `build.py` 的 `MAP_FILES` 加名字、在 `LEVELS` 加一筆帶 `map:'名字'` 的關卡。

### 函式庫來源

three.js r128（0.128.0），MIT 授權，來自 npm 官方套件。可用 `npm pack three@0.128.0` 自行核對，SHA-256 開頭 `9274bbce`。選 r128 是因為它用傳統 `<script>` 就能載入。

## 程式架構

`src.html` 的 `<script>` 由上而下分成這些區塊：

| 區塊 | 內容 |
|---|---|
| `CONFIG` | 所有手感數值集中在這裡：移動、跳躍、視角、鏡頭、地圖邊界、布娃娃 |
| `SFX` | 音效模組，全部用 Web Audio 即時合成，沒有音檔 |
| `LP` | 低面數模型工具組，和地形編輯器同一套（`MODELS` 樹木灌木、`PBUILD` 橋／建築／瞭望台等物件），包在自己的作用域 |
| `WATERS` / `GRID` / `inWater` / `waterDepth01` / `pushOutWater` / `BOXES` | 水域判定。原版用橢圓 `WATERS`；編輯器地圖用 `GRID`（0.5 公尺一格的距離場：`sw` 真正的水、`sk` 扣掉橋／碼頭／大壩後走不過去的水）。`BOXES` 是方形碰撞（建築、圍欄、長椅、車），`pushOutWater` 會一起處理 |
| `World` | 場景建置。`makeReservoirWorld` 是原版石門水庫；`makeMapWorld(root,L)` 讀編輯器地圖：地面貼圖（`composeGround`）、水面、植物 InstancedMesh、物件（`mergeGroup` 依材質合併成少數網格）、邊界圍欄、`core`（圍欄圍起來的範圍）。都產出 `obstacles`（擋路）、`covers`（擋視線不擋路）、`solids`（鏡頭射線）、`trees`、`blocks`、`labels`；編輯器地圖另有 `escapes`、`spawn`、`zones`（禁區） |
| `setLevel(id)` | 換關卡：拆掉 `WORLD_ROOT`、重建世界、`buildNav()`、`genZones()`、撤離點、`buildShore()`、`initExplore()`。`startRun` 會先呼叫它 |
| `NAV` / `navStep` / `navPath` | 編輯器地圖的尋路（2 公尺格子 BFS，水、建築、樹不能走）。`moveWarden` 每幀先問 `navStep`，直線走得通就直走；卡住一秒會改走格子路線 |
| `SHORE` / `shorePick` / `shoreDist` | 岸邊釣點（釣客、湖邊值錢道具）與離水距離（環境水聲），兩種水域都通用 |
| `makeDoll(pal)` | 角色模型與動作。誇張滑稽的走跑跳，加上 11 質點 Verlet 布娃娃。傳 `pal` 可換配色與帽子 |
| `ITEMS` / `inventory` / `LOOT_TABLE` | 道具表與物品欄。`kind:'atk'` 攻擊道具、`kind:'loot'` 值錢道具（`rare` 會發光）。`LOOT_TABLE` 是值錢道具的出現權重。加新道具往 `ITEMS` 加一筆，要進圖鑑記得給 `kind` 和 `desc` |
| 第二階段 | 場景道具、拾取、投擲物理、聲音事件（`sounds` 陣列） |
| 第三階段 `WD` / `ZONES` / `stepWarden` | 管理員 AI：巡邏／懷疑／追逐狀態機，視線錐＋聽覺 |
| 警戒階段 `AL` / `ALT` / `DOG` / `DRN` | 一局內的壓力：平靜 → 管理員 → 警犬 → 無人機 → 撤離點關閉 |
| 第六階段 `ANGLER_DEFS` / `NPC` / `stepAngler` | 六個 AI 釣客，各有個性：釣魚、撿寶、丟人、記仇、躲管理員、撤離 |
| 第五階段 `SAVE` / `GEAR` / `RODS` / `ESC` / `showSettle` | 存檔（含舊存檔升級 `fixSave`）、可升級裝備、魚竿、圖鑑紀錄、探索格子、照明、魚箱、撤離與結算 |
| 第四階段 `SPECIES` / `FS` / `stepFishing` | 釣魚：蓄力拋竿、等待、提竿、收線張力小遊戲 |
| `player` / `collide` | 玩家狀態與碰撞 |
| 輸入 / UI | 鍵鼠、觸控、HUD |
| 主畫面 `LEVELS` / `renderMenu` / `drawMap` / `MENU3D` | 開始遊戲（選關）、圖鑑、更換魚竿、升級道具、探索地圖（下拉選單切換每個關卡，`setLevel` 後重畫）、設定、操作說明、製作名單、離開遊戲。`MENU3D` 是主畫面背景的獨立 3D 場景，主畫面開著時 `frame()` 改畫它 |
| 主畫面小劇場（`MENU3D` 內） | 小人用 `makeDoll` 站在碼頭釣魚：待機動作（東張西望、打瞌睡、伸懶腰）、點他拉竿釣東西、點牌子心虛、對話框（`say`，寬度跟著字）。`stepStory` 劇情：管理員從右前方入口 `IN` 走來 → 小人嚇跳逃走 → 紅帽子釣客來釣魚 → 被抓變布娃娃、被拖走 → 主角走回來。鈴鐺 `ringBell` 每敲一下劇情早 4 秒。測試用 `MENU3D.story()` 馬上開演、`MENU3D.phase()` 看進度 |
| 裝備外觀 `dressUp` / `refreshLook` | 升級了什麼角色身上就看得到：背包（背後，越升越大）、魚箱（紅色保冷箱）、照明（Lv1 手電筒夾胸前、Lv2 頭燈、Lv3 強光頭燈）、迷彩外套、軟底鞋。`makeDoll` 的 `D.look` 是掛點；主畫面小人用同一套。`refreshLook()` 在 `renderMenu` 和開場時呼叫，也會依 `ROD_LOOK` 換魚竿顏色（`restyleRod` 只換 `userData.rp` 的零件，第一人稱手套 `fpHand` 不動） |
| 環境小動態 `AMB` | 植物隨風擺（`AMB.sway(PLANT_MAT)`）、編輯器地圖的水面起伏（`AMB.wave`，都在著色器裡算）、落水漣漪（包住 `SFX.splash` 自動畫）、魚冒泡。`AMB.set(false)` 關掉風和漣漪。做法見 `.claude/skills/ambient-motion` |
| 新手引導 `TUT` | 第一次出擊在右下角一步步教：移動→拋竿→等魚→收線→小心管理員→撤離，跟著實際動作往下走。撤離或按「略過教學」後 `SAVE.tut=1`；被抓不算看完。操作說明頁有「下一局重看新手教學」 |
| 結局 `dexComplete` / `playEnding` | 圖鑑 17 種魚集滿、帶著最後一種撤離時不跳結算，直接回主畫面播結局（`MENU3D.ending`：主角得意 → 管理員從後面靠近 → 變布娃娃被拖走 → `#ending` 結局畫面）。只自動播一次（`SAVE.ending=1`），圖鑑「結局」分頁可重看。`#menu.cine` 在播放時藏起主畫面按鈕 |
| 測試指令台 `#cmd` | 按 `~` 鍵（Esc 下面那顆）打開（主畫面和遊戲中都可以，遊戲中會順便暫停）。只認固定指令、不執行任意程式碼：`/help`、`/end`（主畫面馬上播結局；遊戲中把圖鑑集滿，回主畫面就播）、`/dexlast`、`/endreset`、`/tut`、`/story`、`/money` |
| 背包面板 | Tab 或左下角按鈕開關（`toggleBag`／`renderBag`），列出魚箱和身上值錢的東西 |
| 道具模型 | `makeRod({kind})`（分節竿身，顏色依魚竿種類）、`stoneMesh`／`jarMesh`／`bananaMesh`、`noFishSign()`（木框禁止釣魚牌）。`itemIcon(id)` 用另一個小 WebGL 畫布把模型拍成物品欄圖示 |
| 主迴圈 | `update()` / `frame()` |

### 關鍵設計

- **聲音事件**是串起各系統的核心。`addSound(x,y,z,radius,color,show)` 把事件推進 `sounds` 陣列，管理員每幀掃描這個陣列決定要不要去查看。腳步聲、投擲物落地、拋竿水花、收線掙扎都走這條路。`show=false` 代表不畫出黃圈（腳步聲用）。
- **`SFX` 和 `addSound()` 是兩回事**：`SFX.*` 是玩家聽到的聲音，`addSound()` 是管理員聽得到的事件。新增會吵的動作時兩個都要呼叫。管理員／釣客的腳步、跌倒、哨聲由 `SFX.update()` 觀察狀態變化發出，不用改 AI。有傳 `pos` 的音效會依距離和左右方向變化。瀏覽器規定要先有點擊才能出聲（`SFX.unlock`）。音量存在 `SAVE.vol`／`SAVE.amb`／`SAVE.mute`。
- **滑鼠設定**：`SAVE.sens`（靈敏度倍率 0.2～3，乘在 `CONFIG.look.sens`／`touchSens` 上）和 `SAVE.invY`（上下反轉）。`sensRows()` 畫出拉桿，主畫面「設定」和暫停畫面共用。
- **三位管理員各有巡邏分區**（`ZONES`），但進入追擊後不受分區限制。偵測對象包含玩家和所有 AI 釣客，誰最顯眼追誰。
- **`World.covers`（蘆葦）擋視線但不擋路**，是潛行的關鍵。`sightBlocked()` 同時檢查 `obstacles` 和 `covers`。
- **魚的稀有度看 `waterDepth01()`**，離水域中心越近越稀有。所以拋得越遠越好。
- **第三人稱鏡頭碰撞**：從角色往鏡頭打射線，對 `World.solids` 做 `Raycaster` 檢測，撞到就把鏡頭拉到障礙物前面。拉近立即生效，拉遠慢慢回去。新增會擋鏡頭的物件記得 `push` 進 `solids`。
- **撤離點可以有好幾個**（`ESCS`）。`ESC` 每幀改成離玩家最近的那一個，釣客撤離用 `escNear()` 找自己最近的。開局站在 `LV_SPAWN`（編輯器的「玩家進場」），沒有就站在第一個撤離點。
- **禁區**（編輯器的 zone）：走進去 `addHeat(12)`，警戒提早。
- **地圖邊界**是矩形 `CONFIG.world.minX/maxX/minZ/maxZ`（換關卡時 `setLevel` 會改掉它的值，不要換成新物件）。真正擋人的是 `clampWorld(o,r)` 空氣牆（玩家、管理員、釣客、布娃娃、投擲物都會套用），圍欄和圍欄外的樹林只是讓邊界看得見。
- **釣客被抓**：`anglerCaught(a,w)` 讓釣客沿管理員衝來的方向布娃娃倒地（`state='caught'`），`WD.caughtFall` 秒後 `anglerReleased()` 帶到別處重來。
- **陷害釣客**：釣客被玩家的香蕉皮（砸中或踩到）弄倒時，`anglerFall(...,true)` 會發出大聲響、讓最近的管理員鎖定（`w.lockT`）衝過去，釣客最多躺 `WD.pinTime` 秒，被追到就被抓。
- **釣客 AI**：狀態 `goto`（走去釣點）／`fish`／`loot`（撿東西）／`attack`（丟人）／`flee`／`leave`／`caught`。每半秒 `anglerThink()` 決定要不要換狀態，個性寫在 `ANGLER_DEFS`（`loot`／`bully`／`wary`／`quota`／`quit`／`skill`）。離開 `fish` 或 `attack` 時要呼叫 `anglerRig(a)` 收掉釣線和手上的道具。
- **釣客釣魚動作** `stepAnglerFish`：`a.fs` 依序 `cast`→`wait`→`bite`→`reel`→`land`→`rest`，用 `doll.armX`（右手）、`doll.leftX`（左手）、`doll.lean`（身體前後傾）擺姿勢，三個都不設就是一般持竿。
- **釣客丟東西**：投擲物帶 `p.from`（丟的釣客），玩家丟的沒有。命中處理都要看 `from`：只有玩家造成的才 `addHeat`、才算陷害。丟中玩家走 `hitPlayer()`。玩家丟中釣客會讓他 `grudge=2`，之後丟回來。
- **管理員抓到釣客後** `w.busy` 會有 `NPC.escort` 秒不盯其他釣客，不然釣客會被抓光。
- **釣魚操作**：拿釣竿時左鍵等同 F（`mouseF`），右鍵 `rodTwitch()` 輕拉魚竿縮短上鉤時間；拿釣竿時左鍵不會投擲、右鍵不會瞄準。上鉤時間在 `FISHT`。
- **警戒階段**：`ALT.heat`（秒）隨時間增加，闖禍用 `addHeat(秒數,'原因')` 往前推，超過 `AL.steps` 就 `alertUp()`。開局沒有管理員，`crew` 是全部管理員、`wardens` 是目前在場上的。最後階段倒數 `AL.countdown` 秒，時間到等於被抓（正在按 E 撤離會等它完成）。被抓後的結算由 `bustT` 跟著遊戲時間倒數，不要改回 `setTimeout`，不然暫停或放棄時會亂跳。
- **警犬** `stepDogs`：靠嗅覺（距離），蹲下和蘆葦無效；咬住會減速並吠叫引來管理員。破解：丟魚（`baitDogs`）、丟道具（`hitDog`）、香蕉皮。G 鍵 `takeFish()` 從魚箱拿魚。
- **無人機** `stepDrone`：光圈照到玩家會通知全部管理員。破解：`underShade()` 樹下或蘆葦裡、用道具打下來（`hitDrone`）。
- **流程**：開場是主畫面（`#menu`）→ 選關 `startRun()` → 結算畫面可「再出發」或「回主畫面」`showMenu()`；暫停畫面可「放棄本局」。
- **永久進度**（被抓也保留）：金錢、`SAVE.gear` 裝備等級、`SAVE.rods` 魚竿收藏與 `SAVE.rod` 目前使用、`SAVE.dex` 圖鑑、`SAVE.explored` 探索格子。存在瀏覽器 localStorage 的 `no-fishing-save`。
- **魚竿**數值 `cast`／`ten`／`bite`／`deep` 直接乘進拋竿、收線張力、等魚時間、水深稀有度。`loot:true` 的魚竿買不到，要撿「遺落的釣竿」撤離才解鎖（`unlockLootRods`）。
- **魚箱** `fishBox`：釣到的魚先進魚箱（容量 `BOXCAP[等級]`），滿了才進物品欄。
- **照明**：相機上的 `SpotLight`，L 開關；開燈時管理員發現你的速度 ×1.5。
- **探索地圖**：地圖切成 `EXC`（3 公尺）格，`update()` 每 0.4 秒點亮玩家周圍 11 公尺。`drawMap()` 用 `World.roads/trees/blocks/labels/covers` 畫俯瞰圖再蓋黑霧。
- 布娃娃用世界座標的獨立網格（`rd`），動畫骨架用另一組（`holder`），同時只顯示一組。主畫面小劇場會用到幾個擴充：`D.rag`（布娃娃網格，可搬到別的場景）、`D.rs`（布娃娃空間縮放）、`D.floor(x,z)`（自訂地板高度，設了就不套 `clampWorld`）、`D.ragPts()`（質點，可以拉著腳拖走）、`D.ragHead`。
- **魚種** `SPECIES[].lv`：在哪些關卡釣得到（沒寫＝每關都有），`pickSpecies` 只從 `speciesHere` 挑。關卡越難魚越值錢。攻擊道具 `value` 都是 0，只能帶魚和值錢道具撤離。

### 常用的調整點

```js
CONFIG.player.walkSpeed / runSpeed / jumpVel / airControl / landRecover
CONFIG.camera.fov / tpDist / tpHeight / tpPad / tpMin / tpReturn   // 後三個是鏡頭碰撞
WD.visRange / visHalf / walk / run / catchDist / susUp / susDown / loseTime
ITEMS.<id>.noise / bounce / value
SPECIES[].v / fight / depth / lv   // 魚價、掙扎強度、偏好水深、出現的關卡
GEAR[].cost / BOXCAP / LIGHTS      // 裝備升級價錢、魚箱容量、照明
RODS.<id>.cast / ten / bite / deep / cost   // 魚竿
LOOT_TABLE                         // 值錢道具出現權重
AL.steps / countdown / seen / hit / vis / spd   // 階段時間、闖禍加秒、管理員倍率
DOG.smell / run / biteTime / rest / slow、DRN.r / speed / scan / down   // 警犬、無人機
NPC.seen / flee / escort / cool / wind、ANGLER_DEFS[].quota / skill   // 釣客強度
STRAIGHT_T / THROW_QUICK / THROW_AIM
CONFIG.world.minX / maxX / minZ / maxZ   // 地圖邊界
WD.pinTime / caughtFall                   // 釣客被陷害後躺多久、被抓倒地多久
FISHT.waitMin / waitRand / twitchCut / twitchCool / biteWindow   // 上鉤時間與輕拉魚竿
```

## 操作

WASD 移動、滑鼠轉視角（鎖定失效時按住左鍵拖曳，方向鍵也可以）、Shift 跑、C 蹲、Space 跳、
E 撿道具／在車旁按住撤離、左鍵釣魚（蓄力→拋竿→提竿→收線，需拿著釣竿）、拿釣竿等魚時右鍵輕拉魚竿、
其他道具左鍵丟出、右鍵按住瞄準、
滾輪切物品欄、Tab 背包、V 切視角、G 從魚箱拿魚、L 照明、Esc 暫停。靜音在設定裡（主畫面設定和暫停畫面）。
刻意不用的鍵：Ctrl（Ctrl+W 會關掉分頁，瀏覽器擋不住）、F 和數字鍵（使用者要求拿掉）、M。
按「開始」或「再出發」會自動鎖定滑鼠；鎖定中按 Esc 瀏覽器會直接放開滑鼠且不送 keydown，所以暫停是靠 `pointerlockchange` 觸發（`menuPaused`，和結算用的 `paused` 分開）。手機有虛擬搖桿與功能鍵。

## 目前進度

企劃六階段都有可玩的版本：

- 第一階段 場景與第一人稱控制器 — 完成
- 第二階段 道具拾取與投擲 — 完成
- 第三階段 管理員 AI — 完成（三位，分區巡邏）
- 第四階段 釣魚系統 — 完成（六種魚，重量與價值浮動）
- 第五階段 撤離、結算、商店、永久資產 — 完成
- 第六階段 多人連線 — **改做單機 AI 釣客**，真正的連線還沒做

### 已知待辦

- 沒有背景音樂（音效與環境音已完成）
- 第一人稱手持物是相機子物件，靠近物體會穿模
- 第二批：關卡私人魚塘（早／晚）、港口（早），以及早晚光線
- 編輯器地圖的橋是平的，人走在地面高度（橋面壓低了一點），沒有真的高低差
- 第三批：撤離載具與不同撤離動畫
- 照明設備目前只有白天的水庫用得到，要等夜間關卡才有實際意義
- 真正的多人連線沒做。要做的話評估過四條路：artifact 內建連線、區域網路 Node 伺服器、雲端即時服務、以及目前採用的單機 AI 對手
