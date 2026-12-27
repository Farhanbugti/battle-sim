import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Video settings (9:16 Vertical Shorts/Reels)
W, H = 720, 1280
FPS = 30
DURATION = 24
TOTAL_FRAMES = FPS * DURATION
OUTPUT_FILE = "cannae_battle.mp4"

np.random.seed(42)


def load_font(size, bold=True):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def create_map_background():
    """Creates a textured battlefield map with a river on the left."""
    yy, xx = np.mgrid[0:H, 0:W]

    # Base grassy green -> dusty tan center battlefield
    cx = (xx - W * 0.54) / (W * 0.42)
    cy = (yy - H * 0.52) / (H * 0.36)
    dist = np.clip(np.sqrt(cx**2 + cy**2), 0, 1.3)

    # Subtle terrain noise
    noise_low = np.random.normal(0, 1, (H // 8, W // 8))
    noise_img = Image.fromarray(np.clip((noise_low * 35 + 128), 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    n1 = (np.array(noise_img, dtype=np.float32) - 128.0) / 128.0
    n2 = np.random.normal(0, 6, (H, W))

    # Blend tan dirt (center) with green grass (outer)
    blend = np.clip(dist * 0.9 + n1 * 0.25, 0, 1)
    r = (176 * (1 - blend) + 92 * blend) + n1 * 18 + n2
    g = (154 * (1 - blend) + 128 * blend) + n1 * 18 + n2
    b = (98 * (1 - blend) + 56 * blend) + n1 * 10 + n2

    # Aufidus River along the left edge
    river_center = 52 + 16 * np.sin(yy * 0.011) + 7 * np.cos(yy * 0.027)
    r_dist = np.abs(xx - river_center)

    # Sandy riverbank
    bank = (r_dist >= 22) & (r_dist < 32)
    r[bank] = 188 + n2[bank]
    g[bank] = 172 + n2[bank]
    b[bank] = 124 + n2[bank]

    # Deep & shallow water
    water = r_dist < 22
    w_factor = np.clip(r_dist / 22.0, 0, 1)
    r[water] = 28 + 38 * w_factor[water] + n1[water] * 12
    g[water] = 128 + 52 * w_factor[water] + n1[water] * 14
    b[water] = 158 + 35 * w_factor[water] + n1[water] * 14

    bg = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)

    # Draw small bushes/trees along edges
    img = Image.fromarray(bg)
    draw = ImageDraw.Draw(img, "RGBA")
    for _ in range(180):
        tx = np.random.choice([np.random.randint(85, 115), np.random.randint(650, 712)])
        ty = np.random.randint(180, 1080)
        rad = np.random.randint(5, 11)
        draw.ellipse((tx - rad, ty - rad, tx + rad, ty + rad), fill=(48, 86, 34, 180))
        draw.ellipse((tx - rad + 2, ty - rad + 2, tx + rad - 2, ty + rad - 2), fill=(72, 118, 46, 170))

    return np.array(img)


def make_army():
    """Initialize Roman (Red) and Carthaginian (Blue) soldiers."""
    # ROME: 4560 dots (scaled to 76,000)
    # Unit 0: Center Infantry (3800), Unit 1: Left Cav (380), Unit 2: Right Cav (380)
    r_u, r_ox, r_oy = [], [], []

    # Roman Center block
    cols, rows = 95, 40
    gx, gy = np.meshgrid(np.linspace(-175, 175, cols), np.linspace(-88, 88, rows))
    r_u.append(np.zeros(cols * rows, dtype=np.int32))
    r_ox.append(gx.ravel() + np.random.uniform(-1.5, 1.5, cols * rows))
    r_oy.append(gy.ravel() + np.random.uniform(-1.5, 1.5, cols * rows))

    # Roman Left & Right Cavalry
    for uid in [1, 2]:
        c, ro = 19, 20
        gx, gy = np.meshgrid(np.linspace(-26, 26, c), np.linspace(-55, 55, ro))
        r_u.append(np.full(c * ro, uid, dtype=np.int32))
        r_ox.append(gx.ravel() + np.random.uniform(-1.5, 1.5, c * ro))
        r_oy.append(gy.ravel() + np.random.uniform(-1.5, 1.5, c * ro))

    r_unit = np.concatenate(r_u)
    r_ox = np.concatenate(r_ox)
    r_oy = np.concatenate(r_oy)

    # CARTHAGE: 3000 dots (scaled to 50,000)
    # Unit 0: Crescent Center (1400), Unit 1: Left Heavy Inf (500), Unit 2: Right Heavy Inf (500)
    # Unit 3: Left Cav (300), Unit 4: Right Cav (300)
    c_u, c_ox, c_oy = [], [], []

    # Crescent Center
    cols, rows = 70, 20
    gx, gy = np.meshgrid(np.linspace(-145, 145, cols), np.linspace(-32, 32, rows))
    c_u.append(np.zeros(cols * rows, dtype=np.int32))
    c_ox.append(gx.ravel() + np.random.uniform(-1.5, 1.5, cols * rows))
    c_oy.append(gy.ravel() + np.random.uniform(-1.5, 1.5, cols * rows))

    # Heavy African Infantry flanks
    for uid in [1, 2]:
        c, ro = 20, 25
        gx, gy = np.meshgrid(np.linspace(-26, 26, c), np.linspace(-62, 62, ro))
        c_u.append(np.full(c * ro, uid, dtype=np.int32))
        c_ox.append(gx.ravel() + np.random.uniform(-1.5, 1.5, c * ro))
        c_oy.append(gy.ravel() + np.random.uniform(-1.5, 1.5, c * ro))

    # Carthaginian Cavalry wings
    for uid in [3, 4]:
        c, ro = 15, 20
        gx, gy = np.meshgrid(np.linspace(-24, 24, c), np.linspace(-52, 52, ro))
        c_u.append(np.full(c * ro, uid, dtype=np.int32))
        c_ox.append(gx.ravel() + np.random.uniform(-1.5, 1.5, c * ro))
        c_oy.append(gy.ravel() + np.random.uniform(-1.5, 1.5, c * ro))

    c_unit = np.concatenate(c_u)
    c_ox = np.concatenate(c_ox)
    c_oy = np.concatenate(c_oy)

    return (r_unit, r_ox, r_oy), (c_unit, c_ox, c_oy)


def lerp(a, b, t):
    t = np.clip(t, 0.0, 1.0)
    return a + (b - a) * t


def get_targets(t, r_unit, r_ox, r_oy, c_unit, c_ox, c_oy):
    """Computes target positions for all units at normalized time t in [0, 1]."""
    # --- ROME TARGETS ---
    rtx = np.zeros_like(r_ox)
    rty = np.zeros_like(r_oy)

    # Unit 0: Roman Infantry marches down into the crescent, then gets compressed
    m0 = r_unit == 0
    if t < 0.55:
        cy = lerp(420, 675, t / 0.55)
        sx = lerp(1.0, 0.88, t / 0.55)
        sy = lerp(1.0, 0.92, t / 0.55)
    else:
        cy = lerp(675, 650, (t - 0.55) / 0.45)
        sx = lerp(0.88, 0.62, (t - 0.55) / 0.45)
        sy = lerp(0.92, 0.72, (t - 0.55) / 0.45)
    rtx[m0] = 395 + r_ox[m0] * sx
    rty[m0] = cy + r_oy[m0] * sy

    # Unit 1: Roman Left Cav
    m1 = r_unit == 1
    rtx[m1] = 152 + r_ox[m1]
    rty[m1] = lerp(440, 560, min(t / 0.35, 1.0)) + r_oy[m1]

    # Unit 2: Roman Right Cav
    m2 = r_unit == 2
    rtx[m2] = 632 + r_ox[m2]
    rty[m2] = lerp(440, 560, min(t / 0.35, 1.0)) + r_oy[m2]

    # --- CARTHAGE TARGETS ---
    ctx = np.zeros_like(c_ox)
    cty = np.zeros_like(c_oy)

    # Unit 0: Crescent bows UP initially, then bends DOWN into a U-trap
    mc0 = c_unit == 0
    norm_x = c_ox[mc0] / 145.0
    if t < 0.25:
        arch = lerp(-68, -45, t / 0.25)
        base_y = lerp(745, 760, t / 0.25)
    elif t < 0.65:
        arch = lerp(-45, 75, (t - 0.25) / 0.40)
        base_y = lerp(760, 815, (t - 0.25) / 0.40)
    else:
        arch = 75
        base_y = lerp(815, 770, (t - 0.65) / 0.35)
    ctx[mc0] = 395 + c_ox[mc0]
    cty[mc0] = base_y + arch * (1.0 - norm_x**2) + c_oy[mc0]

    # Unit 1: African Heavy Inf Left (swings up & inward to trap Rome's left)
    mc1 = c_unit == 1
    if t < 0.45:
        ux, uy = 215, lerp(820, 740, t / 0.45)
    else:
        ux = lerp(215, 255, (t - 0.45) / 0.55)
        uy = lerp(740, 645, (t - 0.45) / 0.55)
    ctx[mc1] = ux + c_ox[mc1]
    cty[mc1] = uy + c_oy[mc1]

    # Unit 2: African Heavy Inf Right (swings up & inward to trap Rome's right)
    mc2 = c_unit == 2
    if t < 0.45:
        ux, uy = 575, lerp(820, 740, t / 0.45)
    else:
        ux = lerp(575, 535, (t - 0.45) / 0.55)
        uy = lerp(740, 645, (t - 0.45) / 0.55)
    ctx[mc2] = ux + c_ox[mc2]
    cty[mc2] = uy + c_oy[mc2]

    # Unit 3: Carthage Left Cav (smashes Roman Left Cav, then closes rear trap!)
    mc3 = c_unit == 3
    if t < 0.35:
        ux, uy = 152, lerp(775, 535, t / 0.35)
    elif t < 0.62:
        ux = lerp(152, 235, (t - 0.35) / 0.27)
        uy = lerp(535, 455, (t - 0.35) / 0.27)
    else:
        ux = lerp(235, 340, (t - 0.62) / 0.38)
        uy = lerp(455, 515, (t - 0.62) / 0.38)
    ctx[mc3] = ux + c_ox[mc3]
    cty[mc3] = uy + c_oy[mc3]

    # Unit 4: Carthage Right Cav (smashes Roman Right Cav, then closes rear trap!)
    mc4 = c_unit == 4
    if t < 0.35:
        ux, uy = 632, lerp(775, 535, t / 0.35)
    elif t < 0.62:
        ux = lerp(632, 550, (t - 0.35) / 0.27)
        uy = lerp(535, 455, (t - 0.35) / 0.27)
    else:
        ux = lerp(550, 450, (t - 0.62) / 0.38)
        uy = lerp(455, 515, (t - 0.62) / 0.38)
    ctx[mc4] = ux + c_ox[mc4]
    cty[mc4] = uy + c_oy[mc4]

    return rtx, rty, ctx, cty


def draw_outlined_text(draw, pos, text, font, fill, outline=(10, 10, 10), anchor="mm", stroke=2):
    draw.text(pos, text, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=outline)


def draw_hud(img, frame_idx, rome_rem, carth_rem, rome_fallen, carth_fallen):
    draw = ImageDraw.Draw(img, "RGBA")
    f_year = load_font(18, bold=True)
    f_title = load_font(44, bold=True)
    f_label = load_font(18, bold=True)
    f_num = load_font(34, bold=True)
    f_small = load_font(15, bold=True)
    f_phase = load_font(17, bold=True)
    f_banner = load_font(32, bold=True)
    f_sub = load_font(19, bold=False)

    # Top & Bottom dark readability vignettes
    draw.rectangle((0, 0, W, 215), fill=(12, 16, 12, 185))
    draw.rectangle((0, H - 220, W, H), fill=(12, 16, 12, 195))

    # Year & Battle Title
    draw_outlined_text(draw, (W // 2, 26), "•  216 BC  •", f_year, (235, 210, 145))
    draw_outlined_text(draw, (W // 2, 66), "CANNAE", f_title, (255, 224, 130), stroke=3)

    # Left & Right Faction Shields
    draw.ellipse((26, 94, 92, 160), fill=(190, 28, 36, 255), outline=(245, 200, 90, 255), width=4)
    draw_outlined_text(draw, (59, 127), "R", f_num, (255, 235, 160), stroke=1)

    draw.ellipse((W - 92, 94, W - 26, 160), fill=(26, 98, 195, 255), outline=(245, 200, 90, 255), width=4)
    draw_outlined_text(draw, (W - 59, 127), "C", f_num, (255, 235, 160), stroke=1)

    # Faction Labels & Live Troop Counts
    draw_outlined_text(draw, (205, 102), "ROME", f_label, (255, 130, 120))
    draw_outlined_text(draw, (205, 135), f"{rome_rem:,}", f_num, (255, 255, 255))

    draw_outlined_text(draw, (W // 2, 125), "VS", f_label, (220, 200, 140))

    draw_outlined_text(draw, (W - 205, 102), "CARTHAGE", f_label, (120, 195, 255))
    draw_outlined_text(draw, (W - 205, 135), f"{carth_rem:,}", f_num, (255, 255, 255))

    # Live Strength Bar
    bx1, by1, bx2, by2 = 34, 168, W - 34, 184
    total_rem = max(rome_rem + carth_rem, 1)
    split_x = int(bx1 + (bx2 - bx1) * (rome_rem / total_rem))
    draw.rounded_rectangle((bx1, by1, bx2, by2), radius=8, fill=(24, 95, 195, 255), outline=(230, 195, 100, 255), width=2)
    if split_x > bx1 + 4:
        draw.rounded_rectangle((bx1, by1, split_x, by2), radius=8, fill=(205, 34, 42, 255))
    # Gold diamond divider
    dm = [(split_x, by1 - 4), (split_x + 7, (by1 + by2) // 2), (split_x, by2 + 4), (split_x - 7, (by1 + by2) // 2)]
    draw.polygon(dm, fill=(255, 220, 105, 255), outline=(40, 25, 10, 255))

    # Fallen Counters
    draw_outlined_text(draw, (145, 200), f"{rome_fallen:,} FALLEN", f_small, (255, 175, 175), stroke=1)
    draw_outlined_text(draw, (W - 145, 200), f"{carth_fallen:,} FALLEN", f_small, (175, 215, 255), stroke=1)

    # Bottom Phases & Progress Bar
    t = frame_idx / TOTAL_FRAMES
    if t < 0.25:
        p_num, p_title, p_sub = "PHASE 01 / 04", "THE CRESCENT TRAP", "Hannibal bows his weak center forward."
    elif t < 0.55:
        p_num, p_title, p_sub = "PHASE 02 / 04", "ROME PUSHES IN", "76,000 Romans drive deep into the bulge."
    elif t < 0.80:
        p_num, p_title, p_sub = "PHASE 03 / 04", "THE FLANKS CLOSE", "Heavy African infantry & cavalry lock the trap."
    else:
        p_num, p_title, p_sub = "PHASE 04 / 04", "TOTAL ENVELOPMENT", "50,000 surround and annihilate 76,000."

    draw_outlined_text(draw, (W // 2, H - 185), p_num, f_phase, (235, 205, 125))
    draw_outlined_text(draw, (W // 2, H - 142), p_title, f_banner, (255, 255, 255), stroke=3)
    draw_outlined_text(draw, (W // 2, H - 102), p_sub, f_sub, (225, 225, 225), stroke=1)

    # Phase Progress Bar
    px1, py1, px2, py2 = 60, H - 68, W - 60, H - 58
    draw.rounded_rectangle((px1, py1, px2, py2), radius=5, fill=(65, 65, 65, 220))
    fill_x = int(px1 + (px2 - px1) * t)
    if fill_x > px1 + 4:
        draw.rounded_rectangle((px1, py1, fill_x, py2), radius=5, fill=(245, 205, 85, 255))

    draw_outlined_text(draw, (W // 2, H - 34), "Simulated battle formations  •  Historical Strategy", f_small, (185, 185, 185), stroke=1)


def main():
    print("Building battlefield map...")
    base_map = create_map_background()

    (r_unit, r_ox, r_oy), (c_unit, c_ox, c_oy) = make_army()
    n_rome, n_carth = len(r_unit), len(c_unit)

    # Initial positions
    rx, ry, cx, cy = get_targets(0.0, r_unit, r_ox, r_oy, c_unit, c_ox, c_oy)
    r_alive = np.ones(n_rome, dtype=bool)
    c_alive = np.ones(n_carth, dtype=bool)

    # Slight color variation per soldier for realistic texture
    r_col = np.stack([
        np.random.randint(195, 240, n_rome),
        np.random.randint(25, 55, n_rome),
        np.random.randint(25, 55, n_rome),
    ], axis=-1).astype(np.uint8)

    c_col = np.stack([
        np.random.randint(25, 60, n_carth),
        np.random.randint(105, 165, n_carth),
        np.random.randint(210, 250, n_carth),
    ], axis=-1).astype(np.uint8)
    # Teal tint for Carthaginian cavalry
    c_cav = c_unit >= 3
    c_col[c_cav] = np.stack([
        np.random.randint(20, 45, np.sum(c_cav)),
        np.random.randint(165, 205, np.sum(c_cav)),
        np.random.randint(165, 200, np.sum(c_cav)),
    ], axis=-1).astype(np.uint8)

    # Start FFmpeg pipe
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{W}x{H}",
        "-pix_fmt", "rgb24",
        "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        "-preset", "fast",
        OUTPUT_FILE,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    CELL = 16
    GW = (W // CELL) + 1
    GH = (H // CELL) + 1
    GSIZE = GW * GH

    print(f"Rendering {TOTAL_FRAMES} frames...")
    for f in range(TOTAL_FRAMES):
        t = f / (TOTAL_FRAMES - 1)
        rtx, rty, ctx, cty = get_targets(t, r_unit, r_ox, r_oy, c_unit, c_ox, c_oy)

        # Move alive soldiers smoothly toward targets
        rx[r_alive] += (rtx[r_alive] - rx[r_alive]) * 0.08 + np.random.uniform(-0.7, 0.7, np.sum(r_alive))
        ry[r_alive] += (rty[r_alive] - ry[r_alive]) * 0.08 + np.random.uniform(-0.7, 0.7, np.sum(r_alive))
        cx[c_alive] += (ctx[c_alive] - cx[c_alive]) * 0.08 + np.random.uniform(-0.7, 0.7, np.sum(c_alive))
        cy[c_alive] += (cty[c_alive] - cy[c_alive]) * 0.08 + np.random.uniform(-0.7, 0.7, np.sum(c_alive))

        # Spatial grid combat detection
        rc = np.clip((ry // CELL).astype(np.int32), 0, GH - 1) * GW + np.clip((rx // CELL).astype(np.int32), 0, GW - 1)
        cc = np.clip((cy // CELL).astype(np.int32), 0, GH - 1) * GW + np.clip((cx // CELL).astype(np.int32), 0, GW - 1)

        r_grid = np.bincount(rc[r_alive], minlength=GSIZE)
        c_grid = np.bincount(cc[c_alive], minlength=GSIZE)

        # Soldiers in overlapping cells fight
        r_in_combat = r_alive & (c_grid[rc] > 0)
        c_in_combat = c_alive & (r_grid[cc] > 0)

        # Casualty rates (Rome suffers heavier losses once surrounded)
        r_die_prob = 0.022 if t < 0.60 else 0.048
        c_die_prob = 0.009 if t < 0.60 else 0.005

        r_die = r_in_combat & (np.random.random(n_rome) < r_die_prob)
        c_die = c_in_combat & (np.random.random(n_carth) < c_die_prob)
        r_alive[r_die] = False
        c_alive[c_die] = False

        # Draw frame
        frame = base_map.copy()

        # 1. Draw fallen soldiers (dark muted dots on ground)
        for xs, ys, alive, dead_col in [
            (rx, ry, r_alive, np.array([95, 38, 35], dtype=np.uint8)),
            (cx, cy, c_alive, np.array([38, 62, 95], dtype=np.uint8)),
        ]:
            dead = ~alive
            if np.any(dead):
                ix = np.clip(xs[dead].astype(np.int32), 2, W - 3)
                iy = np.clip(ys[dead].astype(np.int32), 2, H - 3)
                frame[iy, ix] = dead_col
                frame[iy, ix + 1] = dead_col

        # 2. Draw alive soldiers (2x2 crisp blocks)
        for xs, ys, alive, cols in [(rx, ry, r_alive, r_col), (cx, cy, c_alive, c_col)]:
            if np.any(alive):
                ix = np.clip(xs[alive].astype(np.int32), 2, W - 3)
                iy = np.clip(ys[alive].astype(np.int32), 2, H - 3)
                c_vals = cols[alive]
                frame[iy, ix] = c_vals
                frame[iy, ix + 1] = c_vals
                frame[iy + 1, ix] = c_vals
                frame[iy + 1, ix + 1] = c_vals

        # 3. Draw bright clash sparks on frontline
        clash_idx = np.where(r_in_combat)[0]
        if len(clash_idx) > 0:
            sparks = clash_idx[np.random.random(len(clash_idx)) < 0.09]
            if len(sparks) > 0:
                sx = np.clip(rx[sparks].astype(np.int32), 2, W - 3)
                sy = np.clip(ry[sparks].astype(np.int32), 2, H - 3)
                frame[sy, sx] = [255, 245, 180]
                frame[sy, sx + 1] = [255, 230, 120]

        img = Image.fromarray(frame)

        # Calculate scaled historical numbers
        rome_rem = int(round((np.sum(r_alive) / n_rome) * 76000))
        carth_rem = int(round((np.sum(c_alive) / n_carth) * 50000))
        rome_fallen = 76000 - rome_rem
        carth_fallen = 50000 - carth_rem

        draw_hud(img, f, rome_rem, carth_rem, rome_fallen, carth_fallen)
        proc.stdin.write(img.tobytes())

    proc.stdin.close()
    proc.wait()
    print(f"Done! Saved {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
