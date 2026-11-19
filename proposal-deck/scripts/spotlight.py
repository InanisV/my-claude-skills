#!/usr/bin/env python3
"""
给界面截图圈重点：先叠网格读坐标，再生成聚光灯遮罩 SVG（其余压暗、要讲的区域保持原亮度、细蓝线框加编号）。

用法：
  python spotlight.py grid 截图.png grid.png
      把截图顶部裁成 390:844、缩到 390×844，叠 50 像素网格和坐标数字。看这张图读出要圈的区域。
  python spotlight.py svg "x,y,w,h,编号" ["x,y,w,h,编号,圆心x,圆心y" ...]
      输出一段 <svg class="spot">，贴进 deck 里 .phone 的 <img> 后面（.phone .spot 的样式在 deck-template.html）。
      坐标都在 390×844 的手机坐标系里。编号圆默认在框的左上角内侧，压住关键字时用后两位指定圆心。

纪律：一句说明对应的元素有几处就圈几处（可以同一个编号）；整块圈，不只圈一个点；
框的下沿不要切到按钮；渲染后放大看一遍。
"""
import sys


def grid(src, out):
    from PIL import Image, ImageDraw
    im = Image.open(src).convert("RGB")
    w, h = im.size
    th = int(w * 844 / 390)
    if h > th:
        im = im.crop((0, 0, w, th))
    im = im.resize((390, 844), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    for y in range(0, 844, 50):
        d.line([(0, y), (390, y)], fill=(255, 0, 0), width=1)
        d.text((2, y + 1), str(y), fill=(255, 255, 0))
    for x in range(0, 390, 50):
        d.line([(x, 0), (x, 844)], fill=(0, 160, 255), width=1)
        d.text((x + 1, 2), str(x), fill=(0, 255, 255))
    im.resize((780, 1688), Image.NEAREST).save(out)
    print(f"已写出 {out}（2 倍放大，刻度是 390×844 坐标）")


def svg(specs):
    holes = []
    for s in specs:
        v = s.split(",")
        x, y, w, h = map(int, v[:4])
        n = v[4]
        cx, cy = (int(v[5]), int(v[6])) if len(v) >= 7 else (x + 22, y + 22)
        holes.append((x, y, w, h, n, cx, cy))
    hp = "".join(f"M{x} {y}h{w}v{h}h{-w}Z" for x, y, w, h, n, cx, cy in holes)
    out = ('<svg class="spot" viewBox="0 0 390 844" preserveAspectRatio="none">'
           f'<path d="M0 0H390V844H0Z{hp}" fill="rgba(0,0,0,.6)" fill-rule="evenodd"/>')
    for x, y, w, h, n, cx, cy in holes:
        out += (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="none" stroke="#5B8FFF" stroke-width="2.5"/>'
                f'<circle cx="{cx}" cy="{cy}" r="17" fill="#2B6AFF"/>'
                f'<text x="{cx}" y="{cy + 7}" text-anchor="middle" fill="#fff" font-size="20" font-weight="900" '
                f'font-family="DIN Alternate,Barlow,sans-serif">{n}</text>')
    print(out + "</svg>")


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "grid":
        grid(sys.argv[2], sys.argv[3])
    elif len(sys.argv) >= 3 and sys.argv[1] == "svg":
        svg(sys.argv[2:])
    else:
        print(__doc__)
        sys.exit(1)
