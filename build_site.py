# -*- coding: utf-8 -*-
"""立田工作室作品集网站生成脚本"""

import os, sys, re, json, hashlib, time
from PIL import Image

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")
    sys.stderr.reconfigure(errors="replace")

FESTIVAL = ""

PROJECTS_DIR = "litian studio projects"
ORDER_FILE = os.path.join(PROJECTS_DIR, "order.txt")
HERO_DIR = os.path.join(PROJECTS_DIR, "封面")
HERO_FILE = os.path.join(PROJECTS_DIR, "封面.png")
ENTRY_COVER = os.path.join(PROJECTS_DIR, "入口封面")
MOON_IMAGE = os.path.join(PROJECTS_DIR, "月亮")
GATE_IMAGE = os.path.join(PROJECTS_DIR, "国庆门楼")

OUTPUT_DIR = "."
SITE_DIR = "."
SITE_IMG_DIR = "images"
MANIFEST_FILE = os.path.join(SITE_DIR, ".image_manifest.json")

CDN_BASE = "https://cdn.jsdelivr.net/gh/xieqixin0203/litian-studio@main/images/"

IMG_EXTS = (".jpg", ".jpeg", ".png", ".webp")
SLIDE_INTERVAL = 5000

THUMB_SIZE = 900; THUMB_QUALITY = 72
MOBILE_SIZE = 1100; MOBILE_QUALITY = 75
DESKTOP_SIZE = 1800; DESKTOP_QUALITY = 80
HERO_SIZE = 1800; HERO_QUALITY = 82
MOON_SIZE = 800; MOON_QUALITY = 90
GATE_SIZE = 1000; GATE_QUALITY = 85

BUILD_VERSION = str(int(time.time()))

def log(msg): print(msg, flush=True)
def natural_key(s): return [int(c) if c.isdigit() else c.lower() for c in re.split(r'(\d+)', s)]
def project_prefix(folder): return "p" + hashlib.md5(folder.encode("utf-8")).hexdigest()[:8]

def file_fingerprint(path):
    st = os.stat(path)
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return f"{st.st_size}-{h.hexdigest()}"

def load_manifest():
    if os.path.exists(MANIFEST_FILE):
        try:
            with open(MANIFEST_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_manifest(m):
    d = os.path.dirname(MANIFEST_FILE)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(MANIFEST_FILE, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)

def parse_info_txt(txt_path):
    info = {"title": "", "title_en": "", "cover": "", "category": "", "status": "",
            "scope": [], "summary": "", "award": []}
    with open(txt_path, "r", encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line: continue
            m = re.match(r"^(.+?)[：:]\s*(.+)$", line)
            if not m: continue
            k, v = m.group(1).strip(), m.group(2).strip()
            if k in ("项目名称", "名称", "项目名"): info["title"] = v
            elif k in ("英文名称", "英文名", "title_en", "英文"): info["title_en"] = v
            elif k in ("封面", "封面图", "封面图片"): info["cover"] = v
            elif k in ("分类", "类别"): info["category"] = v
            elif k in ("状态",): info["status"] = v
            elif k in ("服务范围", "范围"):
                info["scope"] = [s.strip() for s in re.split(r"[、,，;；]", v) if s.strip()]
            elif k in ("项目简介", "简介", "描述"): info["summary"] = v
            elif k in ("奖项", "获奖", "荣誉"): info["award"].append(v)
    return info

def read_order():
    if not os.path.exists(ORDER_FILE): return []
    order = []
    with open(ORDER_FILE, "r", encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"): order.append(line)
    return order

def load_projects():
    log("=" * 60); log("第一步：扫描项目文件夹"); log("=" * 60)
    if not os.path.isdir(PROJECTS_DIR):
        log(f"错误：找不到 {PROJECTS_DIR}"); sys.exit(1)
    order = read_order()
    log(f"  发现 order.txt，共 {len(order)} 个项目" if order else "  按文件夹名排序")
    exclude_dirs = {"封面", "入口封面", "月亮", "国庆门楼"}
    all_folders = [f for f in os.listdir(PROJECTS_DIR)
                   if os.path.isdir(os.path.join(PROJECTS_DIR, f)) and f not in exclude_dirs]
    ordered = []
    for name in order:
        if name in all_folders: ordered.append(name)
        else: log(f"  警告：order.txt 里的「{name}」不存在，已忽略")
    remaining = sorted([f for f in all_folders if f not in ordered])
    if remaining: log(f"  未在 order.txt 中列出：{', '.join(remaining)}")
    projects = []
    for folder in ordered + remaining:
        folder_path = os.path.join(PROJECTS_DIR, folder)
        info_path = os.path.join(folder_path, "info.txt")
        if not os.path.exists(info_path):
            log(f"  跳过 {folder}：缺少 info.txt"); continue
        info = parse_info_txt(info_path)
        images = sorted([f for f in os.listdir(folder_path) if f.lower().endswith(IMG_EXTS)],
                        key=natural_key)
        if not images:
            log(f"  跳过 {folder}：没有图片"); continue
        cover = info.get("cover", "").strip()
        if cover:
            matched = None
            if cover in images: matched = cover
            else:
                for img in images:
                    if os.path.splitext(img)[0] == cover: matched = img; break
            if matched:
                images.remove(matched); images.insert(0, matched)
                log(f"    封面：{matched}")
            else: log(f"    警告：找不到封面图「{cover}」，改用第一张")
        if not info.get("title"): info["title"] = folder
        info["folder"] = folder
        info["source_images"] = [os.path.join(folder_path, img) for img in images]
        if info["award"]:
            for aw in info["award"]: log(f"    奖项：{aw}")
        projects.append(info)
        log(f"  ✓ {folder}：{len(images)} 张图")
    log(f"  共加载 {len(projects)} 个项目")
    return projects

def save_webp(src, dst, max_size, quality, keep_alpha=False):
    img = Image.open(src)
    if keep_alpha: img = img.convert("RGBA")
    else:
        if img.mode in ("RGBA", "LA", "P"): img = img.convert("RGB")
    img.thumbnail((max_size, max_size), Image.LANCZOS)
    img.save(dst, "WEBP", quality=quality, method=6)

def process_image(src, outputs, manifest, stats, base_key=None):
    if base_key is None:
        first_name = outputs[0][0]
        if first_name.endswith("-thumb.webp"):
            base_key = first_name[:-len("-thumb.webp")]
        else:
            base_key = os.path.splitext(first_name)[0]
    fp = file_fingerprint(src)
    all_exist = all(os.path.exists(os.path.join(SITE_IMG_DIR, n)) for n, _, _ in outputs)
    record = manifest.get(base_key, {})
    if record.get("fingerprint") == fp and all_exist:
        stats["skipped"] += 1; return True
    try:
        for name, size, quality in outputs:
            keep_alpha = name in ("moon.webp", "gate.webp")
            save_webp(src, os.path.join(SITE_IMG_DIR, name), size, quality, keep_alpha)
        manifest[base_key] = {"fingerprint": fp}
        stats["generated"] += 1
        return True
    except Exception as e:
        log(f"  图片处理失败 {src}：{e}"); return False

def find_entry_cover():
    if os.path.isdir(ENTRY_COVER):
        files = sorted([f for f in os.listdir(ENTRY_COVER) if f.lower().endswith(IMG_EXTS)],
                       key=natural_key)
        if files:
            return os.path.join(ENTRY_COVER, files[0])
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        src = ENTRY_COVER + ext
        if os.path.exists(src):
            return src
    return ""

def optimize_images(projects):
    log("=" * 60); log("第二步：压缩图片（增量更新）"); log("=" * 60)
    os.makedirs(SITE_IMG_DIR, exist_ok=True)
    manifest = load_manifest()
    stats = {"skipped": 0, "generated": 0}
    for idx, p in enumerate(projects):
        p["thumb_images"] = []; p["mobile_images"] = []; p["desktop_images"] = []
        prefix = project_prefix(p["folder"])
        for i, src in enumerate(p["source_images"]):
            base = f"{prefix}-{i+1:02d}"
            outputs = [
                (f"{base}-thumb.webp", THUMB_SIZE, THUMB_QUALITY),
                (f"{base}-mobile.webp", MOBILE_SIZE, MOBILE_QUALITY),
                (f"{base}-desktop.webp", DESKTOP_SIZE, DESKTOP_QUALITY),
            ]
            if process_image(src, outputs, manifest, stats):
                p["thumb_images"].append(outputs[0][0])
                p["mobile_images"].append(outputs[1][0])
                p["desktop_images"].append(outputs[2][0])
        log(f"  {p['folder']}：{len(p['thumb_images'])} 张")
    hero_images = []
    if os.path.isdir(HERO_DIR):
        hero_files = sorted([f for f in os.listdir(HERO_DIR) if f.lower().endswith(IMG_EXTS)],
                            key=natural_key)
        for i, f in enumerate(hero_files):
            src = os.path.join(HERO_DIR, f); name = f"hero-{i+1:02d}.webp"
            if process_image(src, [(name, HERO_SIZE, HERO_QUALITY)], manifest, stats):
                hero_images.append(name)
    elif os.path.exists(HERO_FILE):
        name = "hero.webp"
        if process_image(HERO_FILE, [(name, HERO_SIZE, HERO_QUALITY)], manifest, stats):
            hero_images.append(name)
    entry_cover = ""
    entry_src = find_entry_cover()
    if entry_src:
        name = "entry-cover.webp"
        if process_image(entry_src, [(name, HERO_SIZE, HERO_QUALITY)], manifest, stats):
            entry_cover = name
    else:
        log("  警告：找不到入口封面（litian studio projects\\入口封面.jpg 或 入口封面\\ 文件夹）")
    moon_img = ""
    if FESTIVAL == "midautumn":
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            src = MOON_IMAGE + ext
            if os.path.exists(src):
                name = "moon.webp"
                if process_image(src, [(name, MOON_SIZE, MOON_QUALITY)], manifest, stats):
                    moon_img = name
                break
    gate_img = ""
    if FESTIVAL == "nationalday":
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            src = GATE_IMAGE + ext
            if os.path.exists(src):
                name = "gate.webp"
                if process_image(src, [(name, GATE_SIZE, GATE_QUALITY)], manifest, stats):
                    gate_img = name
                break
    expected = set()
    for p in projects:
        expected.update(p["thumb_images"]); expected.update(p["mobile_images"])
        expected.update(p["desktop_images"])
    expected.update(hero_images)
    if entry_cover: expected.add(entry_cover)
    if moon_img: expected.add(moon_img)
    if gate_img: expected.add(gate_img)
    removed = 0
    for f in os.listdir(SITE_IMG_DIR):
        if f not in expected and not f.startswith("."):
            try: os.remove(os.path.join(SITE_IMG_DIR, f)); removed += 1
            except Exception: pass
    valid_keys = set()
    for p in projects:
        prefix = project_prefix(p["folder"])
        for i in range(len(p["source_images"])): valid_keys.add(f"{prefix}-{i+1:02d}")
    for i in range(len(hero_images)): valid_keys.add(f"hero-{i+1:02d}")
    if entry_cover: valid_keys.add("entry-cover")
    if moon_img: valid_keys.add("moon")
    if gate_img: valid_keys.add("gate")
    manifest = {k: v for k, v in manifest.items() if k in valid_keys}
    save_manifest(manifest)
    log(f"  生成 {stats['generated']} 张，跳过 {stats['skipped']} 张，清理 {removed} 张孤儿文件")
    return hero_images, entry_cover, moon_img, gate_img

def make_card(project, index):
    thumbs = project.get("thumb_images", [])
    mobiles = project.get("mobile_images", [])
    desktops = project.get("desktop_images", [])
    if not thumbs: return ""
    rel = "gallery-" + project.get("folder", "project")
    title = project.get("title", "")
    title_en = project.get("title_en", "")
    awards = project.get("award", [])
    links_html = ""
    for i, thumb in enumerate(thumbs):
        tp = CDN_BASE + thumb
        mp = CDN_BASE + (mobiles[i] if i < len(mobiles) else thumb)
        dp = CDN_BASE + (desktops[i] if i < len(desktops) else thumb)
        load_attr = 'loading="eager" fetchpriority="high"' if index < 4 and i == 0 else 'loading="lazy"'
        if i == 0:
            links_html += (f'<a href="{dp}" class="gallery-link" rel="{rel}" '
                           f'data-mobile="{mp}" data-desktop="{dp}">'
                           f'<img src="{tp}" alt="{title}" {load_attr} decoding="async"></a>')
        else:
            links_html += (f'<a href="{dp}" class="gallery-link" rel="{rel}" '
                           f'data-mobile="{mp}" data-desktop="{dp}" style="display:none"></a>')
    t_en = f'<div class="title-en">{title_en}</div>' if title_en else ""
    t_aw = "".join(f'<div class="award">🏆 {a}</div>' for a in awards)
    return f'''<div class="card reveal">
  <div class="thumb">{links_html}</div>
  <div class="meta">
    <div class="cat">{project.get('category','')} · {project.get('status','')}</div>
    <h3>{title}</h3>
    {t_en}{t_aw}
    <div class="sum">{project.get('summary','')}</div>
  </div>
</div>'''

def generate_index_page(entry_cover, moon_img, gate_img):
    bg = f"{CDN_BASE}{entry_cover}?v={BUILD_VERSION}" if entry_cover else ""
    preload_hero = f'<link rel="preload" as="image" href="{bg}">' if bg else ""

    # ===== 节日特效（中秋：月亮升起 + 星星 / 国庆：门楼升起 + Canvas 烟花）=====
    festival_html = ""
    festival_css = ""
    festival_js = ""
    if FESTIVAL == "midautumn" and moon_img:
        moon_url = f"{CDN_BASE}{moon_img}?v={BUILD_VERSION}"
        festival_html = (f'<img class="festival-moon" src="{moon_url}" alt="">\n'
                         '<div class="festival-stars" id="festival-stars"></div>')
        festival_css = """  .festival-moon{position:absolute;left:50%;top:11%;width:clamp(120px,20vw,240px);height:auto;
    transform:translate(-50%,40px);opacity:0;z-index:3;pointer-events:none;
    animation:moonRise 8s cubic-bezier(.2,.7,.2,1) forwards;
    filter:drop-shadow(0 0 36px rgba(255,244,214,.55));}
  @keyframes moonRise{from{opacity:0;transform:translate(-50%,120px);}to{opacity:1;transform:translate(-50%,0);}}
  .festival-stars{position:absolute;inset:0;z-index:3;pointer-events:none;overflow:hidden;}
  .festival-stars i{position:absolute;background:#fff;border-radius:50%;
    box-shadow:0 0 6px rgba(255,255,255,.9);opacity:0;animation:twinkle 3s ease-in-out infinite;}
  @keyframes twinkle{0%,100%{opacity:0;}50%{opacity:.9;}}
  @media(prefers-reduced-motion:reduce){.festival-moon{animation:none;opacity:1;transform:none;}.festival-stars i{animation:none;opacity:.6;}}
"""
        festival_js = """// 中秋：随机散布星星
const starsWrap = document.getElementById('festival-stars');
if (starsWrap) {
  for (let i = 0; i < 60; i++) {
    const s = document.createElement('i');
    const sz = Math.random() * 2 + 1;
    s.style.left = (Math.random() * 100) + '%';
    s.style.top = (Math.random() * 45) + '%';
    s.style.width = s.style.height = sz + 'px';
    s.style.animationDelay = (Math.random() * 3) + 's';
    s.style.animationDuration = (Math.random() * 2 + 2) + 's';
    starsWrap.appendChild(s);
  }
}
"""
    elif FESTIVAL == "nationalday" and gate_img:
        gate_url = f"{CDN_BASE}{gate_img}?v={BUILD_VERSION}"
        festival_html = (f'<img class="festival-gate" src="{gate_url}" alt="">\n'
                         '<canvas class="festival-fireworks" id="fireworks"></canvas>')
        festival_css = """  .festival-gate{position:absolute;left:50%;bottom:0;width:min(90vw,1100px);height:auto;
    transform:translate(-50%,100%);opacity:0;z-index:3;pointer-events:none;
    animation:gateRise 6.5s cubic-bezier(.2,.7,.2,1) .3s forwards;}
  @keyframes gateRise{from{opacity:0;transform:translate(-50%,100%);}to{opacity:1;transform:translate(-50%,0);}}
  .festival-fireworks{position:absolute;inset:0;z-index:2;pointer-events:none;}
  @media(prefers-reduced-motion:reduce){.festival-gate{animation:none;opacity:1;transform:none;}}
"""
        festival_js = """// 国庆：Canvas 烟花（只在上半屏绽放，避开中央文字）
(function () {
  const c = document.getElementById('fireworks');
  if (!c) return;
  const ctx = c.getContext('2d');
  let W, H;
  function resize() { W = c.width = innerWidth; H = c.height = innerHeight; }
  resize(); addEventListener('resize', resize);
  const colors = ['#ffd166', '#ff6b6b', '#4ecdc4', '#ffe066', '#ff9ff3', '#7bed9f'];
  const parts = [];
  function burst(x, y) {
    const n = 60, hue = colors[Math.random() * colors.length | 0];
    for (let i = 0; i < n; i++) {
      const a = Math.random() * Math.PI * 2, sp = Math.random() * 5 + 2;
      parts.push({ x: x, y: y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp, life: 1, decay: Math.random() * .015 + .008, r: Math.random() * 2 + 1, hue: hue });
    }
  }
  function tick() {
    ctx.clearRect(0, 0, W, H);
    for (let i = parts.length - 1; i >= 0; i--) {
      const p = parts[i];
      p.x += p.vx; p.y += p.vy; p.vy += 0.04; p.vx *= .985; p.vy *= .985;
      p.life -= p.decay;
      if (p.life <= 0) { parts.splice(i, 1); continue; }
      ctx.globalAlpha = p.life;
      ctx.fillStyle = p.hue;
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill();
    }
    ctx.globalAlpha = 1;
    requestAnimationFrame(tick);
  }
  setInterval(function () {
    burst(Math.random() * W * .8 + W * .1, Math.random() * H * .4 + H * .05);
  }, 900);
  tick();
})();
"""
    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>LITIAN STUDIO</title>
{preload_hero}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@200;300;400&family=Fira+Sans:wght@300;400;500;600&display=swap" rel="stylesheet">
<style>
  *{{margin:0;padding:0;box-sizing:border-box;}}
  html,body{{height:100%;overflow:hidden;background:#111;}}
  body{{font-family:"Fira Sans","PingFang SC","Microsoft YaHei",sans-serif;
    -webkit-font-smoothing:antialiased;}}
  .entry{{position:relative;width:100%;height:100vh;height:100svh;overflow:hidden;
    display:flex;align-items:center;justify-content:center;text-decoration:none;}}
  .entry-bg{{position:absolute;inset:0;z-index:0;
    background-image:url('{bg}');background-size:cover;background-position:center;
    opacity:0.15;animation:bgFadeIn 3.5s ease-out forwards;}}
  @keyframes bgFadeIn{{from{{opacity:0.15;}}to{{opacity:1;}}}}
  .entry::before{{content:"";position:absolute;inset:0;z-index:1;background:rgba(0,0,0,.35);}}
{festival_css}  .entry-content{{position:relative;z-index:6;padding:0 20px;text-align:center;
    transition:transform .6s cubic-bezier(.2,.8,.2,1),opacity .4s;}}
  .entry:hover .entry-content{{transform:scale(1.03);opacity:.92;}}
  .entry-title{{display:flex;flex-direction:column;align-items:center;text-decoration:none;}}
  .entry-title .en{{font-family:"Plus Jakarta Sans","Fira Sans",sans-serif;
    font-size:clamp(2.2rem,7vw,5rem);font-weight:200;letter-spacing:.04em;
    line-height:1.05;color:#ffffff;text-shadow:0 2px 24px rgba(0,0,0,.5);
    white-space:nowrap;will-change:transform,opacity;
    animation:breathe 3.4s ease-in-out infinite;}}
  @keyframes breathe{{0%,100%{{transform:scale(1);opacity:1;}}50%{{transform:scale(1.045);opacity:.9;}}}}
  .entry-title .sdadi{{font-family:"Plus Jakarta Sans","Fira Sans",sans-serif;
    font-size:clamp(.8rem,1.3vw,1rem);font-weight:300;letter-spacing:.34em;
    color:rgba(255,255,255,.45);text-shadow:0 1px 6px rgba(0,0,0,.4);
    margin-top:18px;text-align:center;line-height:1.4;}}
  .entry-footer{{position:absolute;left:0;right:0;bottom:clamp(20px,3.5vh,40px);z-index:6;
    text-align:center;padding:0 20px;
    font-family:"Fira Sans","PingFang SC","Microsoft YaHei",sans-serif;
    font-size:clamp(.72rem,1.15vw,.88rem);font-weight:300;letter-spacing:.1em;
    color:rgba(255,255,255,.48);text-shadow:0 1px 6px rgba(0,0,0,.4);}}
</style>
</head>
<body>
<a class="entry" href="work.html">
  <div class="entry-bg"></div>
  {festival_html}
  <div class="entry-content">
    <div class="entry-title">
      <span class="en">LITIAN STUDIO</span>
      <span class="sdadi">SDADI</span>
    </div>
  </div>
  <div class="entry-footer">立田工作室 | 佛山市顺德建筑设计院股份有限公司</div>
</a>
{festival_js}</body>
</html>'''
    out = os.path.join(SITE_DIR, "index.html")
    with open(out, "w", encoding="utf-8") as f: f.write(html)
    log(f"  入口页已生成：{out}")

def generate_work_page(projects, hero_images):
    cards = "\n".join(make_card(p, i) for i, p in enumerate(projects))

    if hero_images:
        first = hero_images[0]
        work_hero_slides = (f'<div class="work-hero-slide active" '
                            f'style="background-image:url(\'{CDN_BASE}{first}?v={BUILD_VERSION}\')"></div>\n')
        for name in hero_images[1:]:
            work_hero_slides += f'<div class="work-hero-slide" data-bg="{CDN_BASE}{name}?v={BUILD_VERSION}"></div>\n'
    else:
        work_hero_slides = '<div class="work-hero-slide active" style="background:#111"></div>'

    sdadi_cn_name = "顺德建筑设计院股份有限公司"
    sdadi_cn_text = ("| 佛山市顺德建筑设计院股份有限公司创立于1958年，是国家建设部核定的建筑行业甲级设计院。"
                     "公司拥有国家级专家、中高级及正高级职称人员，以及注册建筑师、结构工程师、设备工程师、"
                     "城市规划师、岩土工程师、消防工程师、造价工程师、咨询工程师等各类注册专业人员，员工近380人。")
    sdadi_en_name = "Shunde Architectural Design Institute Co., Ltd. (SDADI)"
    sdadi_en_text = ("| Founded in 1958, Shunde Architectural Design Institute Co., Ltd. is a Grade A "
                     "design institute accredited by the Ministry of Housing and Urban-Rural Development of the PRC. "
                     "The company has a professional team of nearly 380 employees, including national-level experts, "
                     "professionals with intermediate to professor-level titles, and registered architects, structural "
                     "engineers, MEP engineers, urban planners, geotechnical engineers, fire protection engineers, "
                     "cost engineers and consulting engineers.")

    litian_cn_name = "立田工作室"
    litian_cn_text1 = ("| 本工作室背靠顺德建筑设计院股份有限公司，是一个尊重本土文化与语境，"
                       "并呈现新时代建筑语言的建筑工作室。")
    litian_cn_text2 = ("工作室主要设计领域包括公司总部园区、建筑改造、城市历史街区更新商业综合体、"
                       "度假酒店、学校建筑等，设计内容囊括规划设计、建筑设计、室内设计的前期概念方案"
                       "到施工落地，专注原创方案设计以及项目中的实际落地细节与效果。")
    litian_cn_text3 = ("目前我们保持小型工作室的规模，采用扁平化的工作方式，依托严谨且适时而动的"
                       "设计方法，为客户提供高品质定制化的专业服务。|")
    litian_en_name = "LITIAN STUDIO"
    litian_en_text1 = ("| LITIAN STUDIO is affiliated with Shunde Architectural Design Institute Co., Ltd. "
                       "The studio upholds respect for local culture and context while expressing the "
                       "architectural language of the new era.")
    litian_en_text2 = ("The studio's major design practices cover the renewal of urban historic districts, "
                       "corporate headquarters, industrial parks, building renovation, commercial complexes, "
                       "resort hotels, educational facilities, and other typologies. Its design services cover "
                       "the entire process from preliminary conceptual planning, architectural design, and "
                       "interior design to construction implementation, with a focus on original conceptual "
                       "design and the practical details and final outcomes of real-world projects.")
    litian_en_text3 = ("Maintaining a compact studio scale and adopting a flat working structure, we rely "
                       "on a responsive design methodology to deliver high-quality, customized professional "
                       "services for our clients.|")

    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>精选作品 — 立田工作室 LITIAN STUDIO</title>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/simplelightbox/2.14.3/simple-lightbox.min.css">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600&display=swap" rel="stylesheet">
<style>
  :root{{--bg:#ffffff;--fg:#000000;--fg-dim:#333333;--line:#e5e5e5;--maxw:1156px;}}
  *{{margin:0;padding:0;box-sizing:border-box;}}
  html{{scroll-behavior:smooth;-webkit-text-size-adjust:100%;}}
  body{{background:var(--bg);color:var(--fg);line-height:1.5;
    font-family:"Plus Jakarta Sans","PingFang SC","Microsoft YaHei",sans-serif;
    -webkit-font-smoothing:antialiased;font-weight:300;}}
  img{{display:block;max-width:100%;}}
  a{{color:inherit;text-decoration:none;}}
  .wrap{{width:min(100% - 40px,var(--maxw));margin-inline:auto;}}
  header{{position:fixed;inset:0 0 auto 0;z-index:50;background:transparent;
    border-bottom:1px solid transparent;transition:background .4s ease,border-color .4s ease;}}
  header.scrolled{{background:rgba(255,255,255,.92);border-bottom:1px solid var(--line);
    backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);}}
  .nav{{display:flex;align-items:center;justify-content:space-between;height:80px;}}

  .logo{{display:block;text-decoration:none;}}
  .logo-left{{
    display:inline-grid;
    grid-template-columns:1fr;
    gap:6px;
  }}
  .logo-line{{
    display:flex;
    justify-content:space-between;
    align-items:baseline;
    gap:14px;
  }}
  .logo-prefix{{
    font-size:.85rem;
    font-weight:500;
    letter-spacing:.35em;
    color:rgba(255,255,255,.65);
    white-space:nowrap;
    transition:color .4s;
  }}
  .logo-sdadi{{
    font-size:.72rem;
    font-weight:400;
    letter-spacing:.22em;
    color:rgba(255,255,255,.65);
    white-space:nowrap;
    transition:color .4s;
  }}
  .logo-cn{{font-weight:600;line-height:1.05;color:#ffffff;transition:color .4s;font-size:1.2rem;}}
  .logo-cn .cn-a,.logo-cn .cn-b{{display:inline;}}
  .logo-en{{font-size:.82rem;letter-spacing:.3em;color:rgba(255,255,255,.8);
    font-weight:400;text-transform:uppercase;transition:color .4s;}}
  header.scrolled .logo-prefix,
  header.scrolled .logo-sdadi{{color:var(--fg-dim);}}
  header.scrolled .logo-cn{{color:var(--fg);}}
  header.scrolled .logo-en{{color:var(--fg-dim);}}

  .nav-links{{display:flex;gap:28px;font-size:.84rem;font-weight:400;}}
  .nav-links a{{color:rgba(255,255,255,.85);transition:color .4s;}}
  .nav-links a:hover{{color:#ffffff;}}
  header.scrolled .nav-links a{{color:var(--fg-dim);}}
  header.scrolled .nav-links a:hover{{color:var(--fg);}}

  @media(max-width:768px){{
    .nav{{flex-direction:column;align-items:stretch;height:auto;padding:12px 0 10px;gap:10px;}}
    .logo{{width:100%;font-size:1.05rem;}}
    .logo-left{{
      display:inline-flex;
      flex-direction:column;
      gap:4px;
      align-items:flex-start;
      width:auto;
    }}
    .logo-line{{
      justify-content:flex-start;
      gap:6px;
    }}
    .logo-prefix{{font-size:.7rem;letter-spacing:.2em;white-space:normal;}}
    .logo-sdadi{{font-size:.62rem;letter-spacing:.08em;white-space:normal;}}
    .logo-cn{{line-height:1.05;font-size:1rem;}}
    .logo-en{{font-size:.68rem;letter-spacing:.2em;}}
    .nav-links{{gap:20px;font-size:.78rem;}}
  }}

  .work-hero{{position:relative;width:100%;height:62vh;min-height:380px;overflow:hidden;background:#111;}}
  .work-hero-slides{{position:absolute;inset:0;}}
  .work-hero-slide{{position:absolute;inset:0;background-size:cover;background-position:center;
    opacity:0;transform:scale(1.08);
    transition:opacity 2.6s cubic-bezier(0.4,0,0.2,1),transform 10s ease-out;
    will-change:opacity,transform;}}
  .work-hero-slide.active{{opacity:1;transform:scale(1);}}
  .work-hero::before{{content:"";position:absolute;inset:0;z-index:1;
    background:linear-gradient(180deg,rgba(0,0,0,.25) 0%,transparent 35%,transparent 55%,rgba(0,0,0,.55) 100%);}}
  .work-hero-tagline{{position:absolute;bottom:6%;left:0;right:0;z-index:2;text-align:center;
    font-size:clamp(.78rem,1.5vw,1rem);letter-spacing:.22em;color:#ffffff;
    text-shadow:0 2px 12px rgba(0,0,0,.55);font-weight:300;padding:0 20px;}}
  .work-head{{padding:clamp(40px,6vw,70px) 0 0;}}
  .work-head h1{{font-size:clamp(1.3rem,2.4vw,1.9rem);font-weight:600;letter-spacing:.02em;margin-bottom:10px;}}
  .work-head p{{font-size:.88rem;color:var(--fg-dim);font-weight:300;}}
  .section{{padding:clamp(50px,8vw,100px) 0;}}
  .sec-head{{margin-bottom:50px;}}
  .sec-head h2{{font-size:clamp(1.2rem,2.4vw,1.7rem);font-weight:600;letter-spacing:-.01em;margin-bottom:10px;}}
  .sec-head p{{color:var(--fg-dim);font-size:.88rem;font-weight:300;}}
  .grid{{display:grid;grid-template-columns:repeat(2,1fr);gap:60px 40px;}}
  @media(max-width:768px){{.grid{{grid-template-columns:1fr;gap:40px;}}}}
  .card{{background:var(--bg);}}
  .card:hover .thumb img{{transform:scale(1.03);filter:brightness(125%);}}
  .thumb{{aspect-ratio:4/3;overflow:hidden;background:#f0f0f0;cursor:pointer;position:relative;}}
  .thumb img{{width:100%;height:100%;object-fit:cover;
    transition:transform .8s cubic-bezier(.2,.8,.2,1),filter .8s;will-change:transform,filter;}}
  .meta{{padding:20px 0;}}
  .meta .cat{{font-size:.75rem;color:var(--fg-dim);letter-spacing:.1em;text-transform:uppercase;margin-bottom:8px;font-weight:400;}}
  .meta h3{{font-size:1.1rem;font-weight:600;margin-bottom:4px;letter-spacing:-.01em;}}
  .meta .title-en{{font-size:.78rem;color:var(--fg-dim);letter-spacing:.06em;margin:0 0 6px;font-weight:300;text-transform:uppercase;}}
  .meta .award{{font-size:.78rem;color:#b8860b;letter-spacing:.02em;margin-bottom:8px;font-weight:400;}}
  .meta .sum{{font-size:.85rem;color:var(--fg-dim);line-height:1.6;font-weight:300;}}

  .about{{background:#f8f8f8;border-block:1px solid var(--line);}}
  .about-header{{display:flex;justify-content:space-between;align-items:flex-start;
    gap:40px;flex-wrap:wrap;margin-bottom:56px;}}
  .about-header h2{{font-size:clamp(1.2rem,2.4vw,1.7rem);font-weight:600;
    letter-spacing:-.01em;margin:0;line-height:1.2;}}
  .stats-numbers{{display:grid;grid-template-columns:repeat(3,auto);gap:44px;align-items:flex-start;}}
  .stat b{{display:block;font-size:clamp(1.2rem,2.2vw,1.7rem);color:var(--fg);font-weight:600;line-height:1.2;}}
  .stat small{{color:var(--fg-dim);font-size:.68rem;letter-spacing:.06em;font-weight:300;display:block;margin-top:4px;}}

  .org-list{{display:flex;flex-direction:column;gap:60px;}}
  .org-row{{display:grid;grid-template-columns:1fr 1fr;column-gap:70px;}}
  .org-name{{color:var(--fg);font-size:.95rem;font-weight:600;line-height:1.5;margin-bottom:14px;}}
  .org-text{{color:var(--fg-dim);font-size:.92rem;line-height:1.75;font-weight:300;}}
  .org-text p{{margin-bottom:14px;}}
  .org-text p:last-child{{margin-bottom:0;}}

  @media(max-width:768px){{
    .about-header{{flex-direction:column;gap:26px;margin-bottom:40px;}}
    .stats-numbers{{grid-template-columns:repeat(3,1fr);gap:16px;width:100%;}}
    .org-list{{gap:40px;}}
    .org-row{{grid-template-columns:1fr;row-gap:26px;}}
  }}

  .services-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:24px;}}
  .service h4{{font-size:.95rem;font-weight:600;margin-bottom:8px;}}
  .service p{{font-size:.8rem;color:var(--fg-dim);font-weight:300;}}
  .contact{{text-align:center;border-top:1px solid var(--line);}}
  .btn{{display:inline-block;padding:14px 36px;border:1px solid var(--fg);background:transparent;
    color:var(--fg);font-weight:400;font-size:.9rem;transition:all .3s;}}
  .btn:hover{{background:var(--fg);color:var(--bg);}}
  footer{{padding:40px 0;border-top:1px solid var(--line);color:var(--fg-dim);font-size:.75rem;
    display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px;font-weight:300;}}
  .reveal{{opacity:0;transform:translateY(20px);transition:opacity .8s ease,transform .8s cubic-bezier(.2,.8,.2,1);}}
  .reveal.visible{{opacity:1;transform:none;}}
  @media(prefers-reduced-motion:reduce){{.reveal{{opacity:1;transform:none;}}html{{scroll-behavior:auto;}}.work-hero-slide{{transition:opacity .6s ease;transform:none;}}}}
</style>
</head>
<body>
<header id="siteHeader">
  <nav class="nav wrap">
    <a class="logo" href="index.html">
      <div class="logo-left">
        <div class="logo-line">
          <span class="logo-prefix">SDADI</span>
          <span class="logo-sdadi">顺德建筑设计院股份有限公司</span>
        </div>
        <div class="logo-line">
          <span class="logo-cn"><span class="cn-a">立田</span><span class="cn-b">工作室</span></span>
          <span class="logo-en">LITIAN STUDIO</span>
        </div>
      </div>
    </a>
    <div class="nav-links">
      <a href="index.html">首页</a>
      <a href="#work">作品</a>
      <a href="#about">关于</a>
      <a href="#services">服务</a>
      <a href="#contact">联系</a>
    </div>
  </nav>
</header>
<div class="work-hero">
  <div class="work-hero-slides">{work_hero_slides}</div>
  <div class="work-hero-tagline">尊重本土语境，呈现新时代建筑语言</div>
</div>
<div class="work-head">
  <div class="wrap">
    <h1>精选作品</h1>
    <p>从概念方案到施工落地，专注设计在实际项目中的细节与效果</p>
  </div>
</div>
<section id="work" class="section">
  <div class="wrap"><div class="grid">{cards}</div></div>
</section>
<section id="about" class="section about">
  <div class="wrap">
    <div class="about-header">
      <h2>关于我们</h2>
      <div class="stats-numbers">
        <div class="stat"><b>60+</b><small>设计院建院历史（年）</small></div>
        <div class="stat"><b>300+</b><small>设计院工程师</small></div>
        <div class="stat"><b>380+</b><small>设计院员工总数</small></div>
      </div>
    </div>

    <div class="org-list reveal">
      <div class="org-row">
        <div>
          <div class="org-name">{sdadi_cn_name}</div>
          <div class="org-text"><p>{sdadi_cn_text}</p></div>
        </div>
        <div>
          <div class="org-name">{sdadi_en_name}</div>
          <div class="org-text"><p>{sdadi_en_text}</p></div>
        </div>
      </div>

      <div class="org-row">
        <div>
          <div class="org-name">{litian_cn_name}</div>
          <div class="org-text">
            <p>{litian_cn_text1}</p>
            <p>{litian_cn_text2}</p>
            <p>{litian_cn_text3}</p>
          </div>
        </div>
        <div>
          <div class="org-name">{litian_en_name}</div>
          <div class="org-text">
            <p>{litian_en_text1}</p>
            <p>{litian_en_text2}</p>
            <p>{litian_en_text3}</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</section>
<section id="services" class="section">
  <div class="wrap">
    <div class="sec-head reveal"><h2>服务范围</h2><p>覆盖项目全流程的一体化设计服务</p></div>
    <div class="services-grid reveal">
      <div class="service"><h4>建筑设计</h4><p>从概念方案到施工图的全过程设计</p></div>
      <div class="service"><h4>结构设计</h4><p>新建与加固改造的结构方案与深化</p></div>
      <div class="service"><h4>幕墙深化</h4><p>幕墙系统的节点深化与落地控制</p></div>
      <div class="service"><h4>室内设计</h4><p>办公、商业、文化空间的室内一体化设计</p></div>
      <div class="service"><h4>景观设计</h4><p>建筑外环境与公共空间的景观营造</p></div>
      <div class="service"><h4>规划设计</h4><p>城市更新与片区规划的前期研究</p></div>
    </div>
  </div>
</section>
<section id="contact" class="section contact">
  <div class="wrap reveal">
    <p style="color:var(--fg-dim);margin-bottom:28px;">佛山市顺德区大良立田路建筑设计大厦</p>
    <a class="btn" href="mailto:hello@sdadi.com">联系我们</a>
  </div>
</section>
<footer class="wrap">
  <span>© <span id="year"></span> 立田工作室 LITIAN STUDIO</span>
  <span>顺德建筑设计院股份有限公司</span>
</footer>
<script src="https://cdnjs.cloudflare.com/ajax/libs/simplelightbox/2.14.3/simple-lightbox.min.js" defer></script>
<script>
  const header = document.getElementById('siteHeader');
  const onScroll = () => {{
    if (window.scrollY > 80) header.classList.add('scrolled');
    else header.classList.remove('scrolled');
  }};
  window.addEventListener('scroll', onScroll, {{passive:true}});
  onScroll();

  const workSlides = document.querySelectorAll('.work-hero-slide');
  let workIdx = 0;
  function showWorkSlide(i) {{
    const s = workSlides[i];
    if (s.dataset.bg && !s.style.backgroundImage) {{
      s.style.backgroundImage = "url('" + s.dataset.bg + "')";
    }}
    workSlides.forEach((el, j) => {{
      if (j === i) el.classList.add('active');
      else el.classList.remove('active');
    }});
  }}
  if (workSlides.length > 1) {{
    setInterval(() => {{
      workIdx = (workIdx + 1) % workSlides.length;
      showWorkSlide(workIdx);
    }}, {SLIDE_INTERVAL});
  }}

  function updateGalleryHrefs() {{
    const isMobile = window.innerWidth <= 768;
    document.querySelectorAll('.gallery-link').forEach(link => {{
      const m = link.dataset.mobile, d = link.dataset.desktop;
      if (m && d) link.setAttribute('href', isMobile ? m : d);
    }});
  }}
  updateGalleryHrefs();
  window.addEventListener('resize', updateGalleryHrefs, {{passive:true}});

  const io = new IntersectionObserver((entries)=>{{
    entries.forEach(e=>{{
      if(e.isIntersecting){{e.target.classList.add('visible');io.unobserve(e.target);}}
    }});
  }},{{threshold:.12}});
  document.querySelectorAll('.reveal').forEach(el=>io.observe(el));
  document.getElementById('year').textContent = new Date().getFullYear();

  document.querySelectorAll('.gallery-link').forEach(link => {{
    const preload = () => {{
      if (link.dataset.preloaded) return;
      link.dataset.preloaded = '1';
      const isMobile = window.innerWidth <= 768;
      const url = isMobile ? link.dataset.mobile : link.dataset.desktop;
      if (url) {{ const img = new Image(); img.src = url; }}
    }};
    link.addEventListener('touchstart', preload, {{once:true, passive:true}});
    link.addEventListener('mouseenter', preload, {{once:true, passive:true}});
  }});

  window.addEventListener('load', () => {{
    if (typeof SimpleLightbox !== 'undefined') {{
      new SimpleLightbox('.gallery-link', {{
        captionsData: 'alt',
        captionDelay: 250,
        navText: ['←', '→'],
        closeText: '✕',
        loop: true
      }});
    }}
  }});
</script>
</body>
</html>'''
    out = os.path.join(SITE_DIR, "work.html")
    with open(out, "w", encoding="utf-8") as f: f.write(html)
    log(f"  项目页已生成：{out}")

def main():
    log("=" * 60)
    log(f"节日模式：{FESTIVAL if FESTIVAL else '无（普通版）'}")
    log("=" * 60)
    projects = load_projects()
    if not projects:
        log("没有找到任何项目，请检查项目文件夹"); sys.exit(1)
    hero_images, entry_cover, moon_img, gate_img = optimize_images(projects)
    os.makedirs(SITE_DIR, exist_ok=True)
    generate_index_page(entry_cover, moon_img, gate_img)
    generate_work_page(projects, hero_images)
    log("=" * 60)
    log("全部完成！")
    log(f"入口页：{os.path.join(SITE_DIR, 'index.html')}")
    log(f"项目页：{os.path.join(SITE_DIR, 'work.html')}")
    log("=" * 60)

if __name__ == "__main__":
    main()
