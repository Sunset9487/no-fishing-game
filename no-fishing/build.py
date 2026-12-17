#!/usr/bin/env python3
"""把 src.html 和 libs/three.min.js 合成單一可執行的 no-fishing.html。

用法：
    python3 build.py              # 產生 no-fishing.html
    python3 build.py --debug      # 另外產生 debug.html（多一個 window.__dbg 測試掛鉤）

為什麼要這一步：
    src.html 裡只放 /*__THREE__*/ 佔位符，方便閱讀和編輯（約 97KB）。
    建置時才把 603KB 的 three.js 塞進去，成品完全不連外部網站。
"""
import sys
import json
import pathlib

ROOT = pathlib.Path(__file__).parent
MARKER = "/*__THREE__*/"
MAPS_MARKER = "/*__MAPS__*/{}"
# 地形編輯器匯出的地圖，建置時塞進遊戲（遊戲執行時還會再檢查一次內容）
MAP_FILES = ["beginner", "easy", "complex"]


def maps_js():
    out = {}
    for name in MAP_FILES:
        p = ROOT / "maps" / f"{name}.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(d, dict) or d.get("app") != "nf-terrain":
            raise SystemExit(f"{p} 不是地形編輯器的地圖檔")
        out[name] = d
    js = json.dumps(out, ensure_ascii=True, separators=(",", ":"))
    return js.replace("</", "<\\/")

DEBUG_HOOK = """requestAnimationFrame(frame);
// 測試版一律靜音，不會吵到人；不動 SAVE.mute，免得影響正式版的存檔
SFX.applyVolume = function(){ var m = SFX.state().master; if (m) m.gain.value = 0 };
window.__dbg = {
  p: player,
  save: function(){ return SAVE },
  inv: function(){ return inventory },
  val: function(){ return runValue() },
  w: function(){ return wardens },
  ang: function(){ return ANGLERS },
  fs: function(){ return FS },
  tp: function(x, z, yaw, pitch){
    player.pos.x = x; player.pos.z = z; player.vel.set(0,0,0);
    if (yaw !== undefined) player.yaw = yaw;
    if (pitch !== undefined) player.pitch = pitch;
  },
  give: function(id, n){
    for (var i = 1; i < inventory.length; i++) {
      if (!inventory[i]) { inventory[i] = {id: id, n: n}; break }
    }
    drawBar();
  },
  over: function(dist, height){      // 關掉霧拉高鏡頭，用來拍地圖俯瞰圖
    scene.fog = null; cam.far = 600; cam.updateProjectionMatrix();
    CONFIG.camera.tpDist = dist; CONFIG.camera.tpHeight = height;
    thirdPerson = true;
  },
  ev: function(src){ return eval(src) },   // 在遊戲內部作用域執行程式碼（只給測試用，正式版沒有）
  tick: function(){ return 1 }       // 無頭瀏覽器需要靠呼叫來推進畫面
};
})();"""


def build(debug=False):
    src = (ROOT / "src.html").read_text(encoding="utf-8")
    lib = (ROOT / "libs" / "three.min.js").read_text(encoding="utf-8")

    if MARKER not in src:
        raise SystemExit(f"src.html 裡找不到 {MARKER}")
    if "</script" in lib:
        raise SystemExit("函式庫內含 </script，不能直接內嵌")

    if MAPS_MARKER not in src:
        raise SystemExit(f"src.html 裡找不到 {MAPS_MARKER}")
    out = src.replace(MAPS_MARKER, maps_js()).replace(MARKER, lib)
    (ROOT / "no-fishing.html").write_text(out, encoding="utf-8")
    print(f"no-fishing.html  {len(out.encode()):,} bytes")

    if debug:
        anchor = "requestAnimationFrame(frame);\n})();"
        if anchor not in out:
            raise SystemExit("找不到迴圈結尾，無法插入除錯掛鉤")
        (ROOT / "debug.html").write_text(out.replace(anchor, DEBUG_HOOK), encoding="utf-8")
        print("debug.html       （多了 window.__dbg）")


if __name__ == "__main__":
    build(debug="--debug" in sys.argv)
