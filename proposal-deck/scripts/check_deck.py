#!/usr/bin/env python3
"""
交付前检查 proposal-deck 的 HTML：正文页不能有小字和 kicker，文本层不能有禁词，秒数要在场合时长内。

用法：
  python check_deck.py deck.html                      # 默认禁词表
  python check_deck.py deck.html --ban 战队 验真       # 追加本项目禁词
  python check_deck.py deck.html --minutes 10         # 场合时长，默认 10 分钟，秒数超过 90% 报警

检查项：
  1. 禁词：本 skill 第 7 节的通用禁词，加 --ban 追加的项目禁词（别的团队的词、项目名、内部行话）
  2. 正文页（非 cover、非 appendix 的 section）里的 .src、.kicker、.values li 里的 <span> 说明
  3. 每页 data-seconds 加总，和场合时长的 90% 比
  4. 中文分号、破折号
  5. 字数预算：正文页标题之外超过 90 字提醒，超过 120 字算问题（图片和 SVG 里的字不算）
  6. 无图页：正文页没有 img / svg / video，全篇超过一页算问题
  7. 附录页：默认不做附录，有就算问题；用户明确要附录时加 --allow-appendix
  8. 步骤带三段全亮、金色和紫色的色值
文本层 = 去掉 base64 图片后的 HTML；检查不替代人眼看接触表。
"""
import re, sys

DEFAULT_BAN = ["赋能", "综上", "旨在", "值得注意", "综上所述", "确保", "拍板", "——", "；",
               "老板", "差异化", "一句话：", "Social Trading", "People First"]


def strip_images(html: str) -> str:
    return "".join(re.split(r"data:image/[a-z]+;base64,[A-Za-z0-9+/=]+", html))


def cjk_len(h: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", re.sub(r"<[^>]+>", "", h)))


def main(path: str, extra_ban, minutes: float, allow_appendix: bool = False):
    html = open(path, encoding="utf-8").read()
    txt = strip_images(html)
    # 只看 <body> 里的 section，不看 <style> 和 <script>
    body = txt.split("<body")[1] if "<body" in txt else txt
    body = re.sub(r"<script.*?</script>", "", body, flags=re.S)
    problems = 0

    bans = DEFAULT_BAN + list(extra_ban)
    visible = re.sub(r"<[^>]+>", " ", body)
    for w in bans:
        c = visible.count(w)
        if c:
            print(f"禁词  {w!r} × {c}")
            problems += c

    secs = re.split(r"(?=<section class=\"slide)", body)[1:]
    total = 0
    no_visual = []
    for bad in ("F0B90B", "f0b90b", "9B7BFF", "B49BFF", "purple", "orange", "var(--color-warning)"):
        n = body.count(bad)
        if n:
            print(f"配色  正文里有 {bad} × {n}，强调色只用蓝（SKILL.md 3.0）"); problems += n
    for sec in secs:
        m = re.search(r'data-title="([^"]*)"', sec)
        title = m.group(1) if m else "?"
        cls = re.search(r'<section class="([^"]*)"', sec).group(1)
        sm = re.search(r'data-seconds="(\d+)"', sec)
        total += int(sm.group(1)) if sm else 0
        is_body = ("cover" not in cls) and ("appendix" not in cls)
        if "appendix" in cls and not allow_appendix:
            print(f"附录  {title}：默认不做附录，内容写进讲稿的「可能被问到」（用户明确要附录时加 --allow-appendix）"); problems += 1
        if is_body:
            rest = re.sub(r"<h1.*?</h1>", "", sec, flags=re.S)
            n = cjk_len(re.sub(r"<svg.*?</svg>", "", rest, flags=re.S))  # SVG 是图，里面的字不算
            has_visual = bool(re.search(r'<img|<svg|<video|class="(?:ph|phone|pw|shot|fig)[ "]', sec))
            if n > 120 and has_visual:
                print(f"字太多  {title}：标题之外 {n} 字，超过 120，拆页或删（预算 90）"); problems += 1
            elif n > 90:
                print(f"字偏多  {title}：标题之外 {n} 字，预算 90")
            if not has_visual:
                no_visual.append(title)  # 全篇允许一页，对比或结论
            if all(x in sec for x in ("on1", "on2", "on3")):
                print(f"步骤带  {title}：三段全亮，只亮当前一段，总览页不放步骤带"); problems += 1
            if 'class="src"' in sec:
                print(f"正文小字  {title}：有 .src 来源行，移到附录"); problems += 1
            if 'class="kicker"' in sec:
                print(f"正文小字  {title}：有 .kicker，正文页用步骤带 .band"); problems += 1
            if re.search(r'<li>.*?<span class="n[^"]*">.*?</span>.*?<span>[^<]+</span>', sec, flags=re.S):
                print(f"正文小字  {title}：.values 里还有说明 span，老板不看，删掉或改成 .vt 的 22 像素白字"); problems += 1
            if 'class="band"' not in sec:
                pass  # 步骤带不是必须的（SKILL.md 3.0.1 第 6 条）
    for t in no_visual:
        print(f"无图页  {t}：没有原型、截图或示意图")
    if len(no_visual) > 1:
        print(f"无图页  全篇 {len(no_visual)} 页没有图，最多一页"); problems += 1
    limit = minutes * 60 * 0.9
    flag = "超时" if total > limit else "ok"
    print(f"秒数  正文加附录共 {total} 秒，场合 {minutes} 分钟的 90% 是 {int(limit)} 秒：{flag}")
    if total > limit:
        problems += 1
    print(f"共 {len(secs)} 页，问题 {problems} 处")
    return problems


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    args = sys.argv[2:]
    extra = []
    minutes = 10.0
    if "--ban" in args:
        i = args.index("--ban")
        j = i + 1
        while j < len(args) and not args[j].startswith("--"):
            extra.append(args[j]); j += 1
    if "--minutes" in args:
        minutes = float(args[args.index("--minutes") + 1])
    sys.exit(1 if main(sys.argv[1], extra, minutes, "--allow-appendix" in args) else 0)
