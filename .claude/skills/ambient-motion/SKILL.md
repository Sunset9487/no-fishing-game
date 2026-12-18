---
name: ambient-motion
description: 《禁止垂釣！》的環境小動態與小物件物理：水波紋、漣漪、水花、浮標晃動、樹葉和草叢隨風擺動、蘆葦、漂浮物、落葉、灰塵等「看起來會動、有重量」的細節。只要在這個專案裡要加或修這類效果，或使用者說畫面「太死」「不夠真實」「想讓東西動起來」、提到風、波浪、漣漪、擺動、晃動、彈性、粒子，即使沒說「物理」兩個字，也要用這個技能。不適用於角色布娃娃（makeDoll）、管理員 AI 或投擲物碰撞。
---

# 環境小動態（ambient-motion）

這個技能是給《禁止垂釣！》用的：讓水、植物和小物件動起來，但不拖垮效能、不破壞專案規則。動態本身是「看的」，不是遊戲邏輯，所以重點是**便宜、穩定、可以整批關掉**。

## 先遵守專案鐵則（細節見 `no-fishing/CLAUDE.md`）

- 改的是 `no-fishing/src.html`，ES5 寫在大 IIFE 裡。three.js 是內嵌的 **r128**，不要改成 ES 模組，也不要從網路載入任何東西（貼圖、著色器、函式庫都一樣）。需要貼圖就用 canvas 畫出來。
- 改完跑 `python build.py --debug`，用 `debug.html` 測（強制靜音）。用 `__dbg.ev('程式碼')` 在遊戲內部執行；預覽窗格只有約 6 fps，要看動畫就手動推進幀，不要信即時畫面。
- 測完關掉測試分頁。GitHub 只推版本提交（小修改合進版本說明），沒有使用者說要推就不推。

## 選方法：越便宜越好

由上往下挑，前一種做得到就不要用後一種：

1. **只動物件的 transform**（position / rotation / scale）：浮標上下、牌子晃、單一物件彈一下。一個 `Math.sin` 就夠。
2. **頂點著色器擺動**（`material.onBeforeCompile` 改 `begin_vertex`）：樹葉、草、蘆葦。GPU 算，CPU 零成本，而且 **InstancedMesh 照樣能用**——植物現在就是每個造型一個 `InstancedMesh`（見 `PLANT_MAT`），不要為了擺動把它拆回一棵一棵。
3. **CPU 改頂點**：每幀改 `position` 再上傳，頂點一多就很貴。編輯器地圖的水面原本這樣做，已改成著色器（`AMB.wave`）；只剩開場墊底的原版水庫還用 CPU。新效果不要再走這條。
4. **小型物理（彈簧／Verlet）**：真的需要「被碰到會彈、會慢慢停」的東西才用，例如被踩到的草、被丟中的漂浮瓶。專案裡已有 `springStep(s,t,k,c,dt)` 可以直接用。
5. **物件池粒子**：水花、漣漪圈、灰塵。預先建好固定數量（例如 12 個漣漪圈），輪流重用，用完 `visible=false`。**不要每次 new Geometry/Material**，那會讓記憶體一直長。

## 寫法要點（為什麼這樣做）

- **時間只用一個來源**：在 `update(dt)` 裡累加一個共用時間，交給著色器的 `uniform`（例如 `uTime`）。各自 `Date.now()` 會讓暫停、慢動作時動作不同步。
- **dt 要夾住**：遊戲已經把 dt 限在 0.05；自己的物理也要接受這個 dt，彈簧用小 k、適當阻尼，免得卡頓一下就爆掉。
- **擺動要有相位差**：用世界座標（或 instance 的位置）當相位，例如 `sin(uTime*1.6 + wpos.x*.35 + wpos.z*.27)`。全部同時擺會像一張貼圖在晃。
- **越靠根部越不動**：草和樹葉的位移乘上 `position.y`（或高度比例）的平方，根部固定、頂端擺最多，看起來才有重量。
- **風只有一個**：做一個全域的風向和強度（可以慢慢變化），所有植物、旗子、漣漪方向都讀它。風大時一起變大，畫面才一致。
- **看不到就不算**：距離玩家太遠的 CPU 動畫跳過，或降成每 2～3 幀算一次。著色器擺動不用特別處理。
- **不要動到碰撞和 AI**：擺動只改外觀，不要改 `api.obstacles`／`covers`／`trees` 這些給遊戲邏輯用的資料；管理員看不看得到你，跟草有沒有在晃無關。
- **聲音另外走**：水花要有聲音就呼叫現成的 `SFX.splash(pos,強度)`；要讓管理員聽到才用 `addSound`。純裝飾的動態不要發出遊戲內的聲音事件。

## 著色器擺動範本（r128 可用）

```js
// 給植物材質加上風吹擺動；所有共用這個材質的 InstancedMesh 一起生效
var WIND={t:{value:0},str:{value:1}};
PLANT_MAT.onBeforeCompile=function(sh){
  sh.uniforms.uTime=WIND.t;sh.uniforms.uWind=WIND.str;
  sh.vertexShader='uniform float uTime;uniform float uWind;\n'+sh.vertexShader.replace(
    '#include <begin_vertex>',
    ['#include <begin_vertex>',
     'vec4 wp=vec4(transformed,1.0);',
     '#ifdef USE_INSTANCING',
     'wp=instanceMatrix*wp;',
     '#endif',
     'float h=max(transformed.y,0.0);',
     'float sway=sin(uTime*1.6+wp.x*.35+wp.z*.27)*.06*h*h*uWind;',
     'transformed.x+=sway;transformed.z+=sway*.6;'].join('\n'));
};
PLANT_MAT.needsUpdate=true;
// update(dt) 裡：WIND.t.value+=dt;
```

改完 `onBeforeCompile` 要設 `needsUpdate=true`，否則已編譯過的材質不會重編。位移是在物件本地座標裡加的，樹有縮放時擺幅會跟著縮放，通常剛好合理。

## 漣漪池範本

```js
var RIP=[],RIP_N=12,ripK=0;
for(var i=0;i<RIP_N;i++){
  var r=new THREE.Mesh(new THREE.RingGeometry(.8,1,32),new THREE.MeshBasicMaterial({color:0xffffff,transparent:true,opacity:0,depthWrite:false}));
  r.rotation.x=-Math.PI/2;r.visible=false;r.userData.t=1;scene.add(r);RIP.push(r);
}
function ripple(x,z,size){var r=RIP[ripK++%RIP_N];r.position.set(x,.1,z);r.userData.t=0;r.userData.s=size||1;r.visible=true}
function stepRipples(dt){RIP.forEach(function(r){if(!r.visible)return;
  var t=(r.userData.t+=dt*.9);if(t>=1){r.visible=false;return}
  var s=(.15+t*1.2)*r.userData.s;r.scale.set(s,s,1);r.material.opacity=(1-t)*.55})}
```

漣漪的高度要放在水面之上一點點（水面在 y≈0.08），`depthWrite:false` 避免和水面打架閃爍。換地圖時（`World.dispose`）要一起清掉或藏起來。

## 驗收

每次做完至少確認這幾件事，並如實告訴使用者：

1. `debug.html` 主控台零錯誤；三張地圖（beginner／easy／complex）都進得去。
2. 用 `__dbg.ev` 推進幾百幀，截圖確認效果真的有動、沒有東西飛走或閃爍。
3. 比較加效果前後的每幀耗時（例如 `performance.now()` 包住 `update`），變慢明顯就降級方法或減少數量。
4. 冒煙測試需要 Playwright，目前沒裝，跑不了——要直接說明，不要說成已通過。
