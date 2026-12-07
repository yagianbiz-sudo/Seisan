"""佐賀県 鳥獣保護区等位置図（スキャンPDF）から区域ポリゴンを色抽出して GeoJSON にする。

使い方:
  pdfimages -j <位置図.pdf> /tmp/map   # -> /tmp/map-000.jpg
  python3 digitize_huntmap.py /tmp/map-000.jpg ../data/huntmap.geojson [debug.png] [../data/huntmap.jpg]

位置合わせ（このPDF: 2025年9月版の南部シート, 2480x3508px）:
  図郭内の升目は 緯度2.5分 × 経度3.75分。
  横線 y=926px が北緯33°20'（図の左端に目盛りあり）、升目間隔 272.3px。
  縦線 x=1169px が東経129°56.25'、升目間隔 341.7px
  （唐津市役所・伊万里市役所の位置で検証）。
  1px ≒ 17m。誤差は数十m程度を見込むこと。
"""
import json
import sys

import cv2
import numpy as np
from PIL import Image

Y0, LAT0, DY = 926.0, 33 + 20 / 60, 272.3     # 2.5' per DY px
X0, LON0, DX = 1169.0, 129 + 56.25 / 60, 341.7  # 3.75' per DX px
FRAME = (60, 60, 2418, 3446)  # x0,y0,x1,y1 図郭内
# 凡例・方位記号・拡大図など地図でない部分（除外）
EXCLUDE = [(60, 2380, 900, 3446), (60, 440, 335, 750)]


def px2ll(x, y):
    return (LON0 + (x - X0) / DX * (3.75 / 60), LAT0 - (y - Y0) / DY * (2.5 / 60))


def masks(rgb):
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    cyan = (r >= 180) & (r <= 225) & (g >= 238) & (b >= 238)          # 特定猟具使用禁止区域
    cyan_dark = (r >= 150) & (r <= 192) & (g >= 200) & (g <= 235) & (b >= 240)  # 海上の濃い青（要確認）
    pink = (r >= 240) & (g >= 180) & (g <= 222) & (b >= 205) & (b <= 240)    # 鳥獣保護区
    pink_nf = (r >= 200) & (r <= 232) & (g >= 150) & (g <= 185) & (b >= 215)  # 鳥獣保護区∩国有林
    nf = (r >= 205) & (r <= 228) & (g >= 205) & (g <= 228) & (b >= 240)      # 国有林
    return {
        "特定猟具使用禁止区域(銃)": cyan | cyan_dark,
        "鳥獣保護区": pink | pink_nf,
        "国有林": nf | pink_nf,
    }


def clean(m, close=9, min_px=150):
    m = m.astype(np.uint8) * 255
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close, close))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    out = np.zeros_like(m)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] >= min_px:
            out[lab == i] = 255
    return out


# 唐津市内で番号を確認できた区域（画像上の代表点 px）
LABELS = {
    "特定猟具使用禁止区域(銃)": [
        ((1550, 350), "⑬ 唐津市街・虹の松原・鏡山周辺"),
        ((1180, 360), "⑪ 平木場ダム周辺"),
        ((1545, 840), "⑭ 相知"),
    ],
    "鳥獣保護区": [
        ((1640, 300), "⑬ 鏡山"),
        ((1225, 140), "⑪ 唐津（西唐津側）"),
        ((1830, 760), "⑰ 伊岐佐ダム・作礼山周辺"),
        ((1340, 760), "⑱ 北波多"),
        ((2250, 600), "⑮ 七山"),
        ((2390, 420), "⑭"),
    ],
}


def main(src, dst, debug=None, overlay=None):
    rgb = np.asarray(Image.open(src).convert("RGB"))
    x0, y0, x1, y1 = FRAME
    frame = np.zeros(rgb.shape[:2], bool)
    frame[y0:y1, x0:x1] = True
    for ex0, ey0, ex1, ey1 in EXCLUDE:
        frame[ey0:ey1, ex0:ex1] = False
    feats = []
    dbg = rgb.copy() if debug else None
    colors = {"特定猟具使用禁止区域(銃)": (0, 90, 255), "鳥獣保護区": (230, 0, 120), "国有林": (110, 60, 200)}
    for kind, m in masks(rgb).items():
        m = clean(m & frame)
        cs, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        if hier is None:
            continue
        hier = hier[0]
        for i, c in enumerate(cs):
            if hier[i][3] != -1:
                continue  # 穴は親で扱う
            outer = cv2.approxPolyDP(c, 1.5, True)[:, 0, :]
            if len(outer) < 3:
                continue
            rings = [outer]
            j = hier[i][2]
            while j != -1:
                if cv2.contourArea(cs[j]) > 150:
                    rings.append(cv2.approxPolyDP(cs[j], 1.5, True)[:, 0, :])
                j = hier[j][0]
            name = ""
            for (px, py), lab in LABELS.get(kind, []):
                if cv2.pointPolygonTest(c, (px, py), True) >= -40:  # 代表点の40px以内
                    name = lab
            coords = []
            for r in rings:
                ll = [list(map(lambda v: round(v, 6), px2ll(float(x), float(y)))) for x, y in r]
                ll.append(ll[0])
                coords.append(ll)
            feats.append({
                "type": "Feature",
                "properties": {
                    "kind": kind,
                    "name": name,
                    "source": "佐賀県 鳥獣保護区等位置図(2025年9月作成PDF)から色抽出。境界は参考",
                    "prohibit_gun": kind != "国有林",
                },
                "geometry": {"type": "Polygon", "coordinates": coords},
            })
            if dbg is not None:
                cv2.drawContours(dbg, [c], -1, colors[kind], 3)
    json.dump({"type": "FeatureCollection", "features": feats}, open(dst, "w"), ensure_ascii=False)
    print(len(feats), "features")
    if debug:
        Image.fromarray(dbg).resize((1240, 1754)).save(debug)
    # 地図に重ねる用の画像（図郭内を切り出し）と四隅の経緯度
    if overlay:
        # Webメルカトル地図に重ねるため、行を緯度→メルカトルYの等間隔に並べ替える
        import math
        crop = rgb[y0:y1, x0:x1]
        h = crop.shape[0]
        lat_t, lat_b = px2ll(x0, y0)[1], px2ll(x0, y1)[1]
        my = lambda lat: math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
        mt, mb = my(lat_t), my(lat_b)
        rows = []
        for i in range(h):
            m = mt + (mb - mt) * (i + 0.5) / h
            lat = math.degrees(2 * math.atan(math.exp(m)) - math.pi / 2)
            rows.append(min(h - 1, max(0, int((lat_t - lat) / (lat_t - lat_b) * h))))
        Image.fromarray(crop[rows]).save(overlay, quality=70)
        corners = [px2ll(x0, y0), px2ll(x1, y0), px2ll(x1, y1), px2ll(x0, y1)]
        json.dump({"image": overlay.split("/")[-1], "coordinates": [[round(a, 6), round(b, 6)] for a, b in corners]},
                  open(overlay.rsplit(".", 1)[0] + ".json", "w"))


if __name__ == "__main__":
    main(*sys.argv[1:])
