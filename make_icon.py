from PIL import Image, ImageDraw

# 3EN INSPECT — matching eye mark for the website and Windows client.
SIZE = 512
SCALE = 4
N = 64 * SCALE
im = Image.new("RGBA", (N, N), "#080a11")
draw = ImageDraw.Draw(im)

def p(value):
    return int(value * SCALE)

def gradient_line(points, start="#ff8399", end="#8c1838", width=2.2):
    from PIL import ImageColor
    a, b = ImageColor.getrgb(start), ImageColor.getrgb(end)
    total = max(1, len(points) - 1)
    for i in range(total):
        t = i / total
        color = tuple(round(a[k] * (1 - t) + b[k] * t) for k in range(3))
        draw.line([(p(x), p(y)) for x, y in points[i:i+2]], fill=color, width=p(width))

# Rounded app tile and restrained outer frame.
draw.rounded_rectangle((p(1.5), p(1.5), p(62.5), p(62.5)), radius=p(14),
                       fill="#080a11", outline="#713047", width=p(1.2))

# A smooth, symmetric eye contour built from cubic Bezier samples.
def cubic(a, b, c, d, steps=36):
    out = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        x = u**3*a[0] + 3*u*u*t*b[0] + 3*u*t*t*c[0] + t**3*d[0]
        y = u**3*a[1] + 3*u*u*t*b[1] + 3*u*t*t*c[1] + t**3*d[1]
        out.append((x, y))
    return out

upper = cubic((7, 32), (18, 12), (46, 12), (57, 32))
lower = cubic((57, 32), (46, 52), (18, 52), (7, 32))
gradient_line(upper, width=2.6)
gradient_line(lower, start="#8c1838", end="#ff8399", width=2.6)

# Iris with layered crimson rings and a dark pupil.
for radius, color in [(12.4, "#321322"), (10.8, "#8c1e3d"), (8.8, "#e54465"), (6.4, "#a52b4b")]:
    draw.ellipse((p(32-radius), p(32-radius), p(32+radius), p(32+radius)),
                 fill=color, outline="#ff8298", width=p(.35))
draw.ellipse((p(27), p(27), p(37), p(37)), fill="#05060a")
draw.ellipse((p(28.4), p(27.8), p(31.2), p(30.6)), fill="#fff2f5")
draw.ellipse((p(35.2), p(34.2), p(36.5), p(35.5)), fill="#ff9eb0")

# Small technical corner accents.
draw.line((p(10), p(10), p(22), p(10)), fill="#f45a78", width=p(1.4))
draw.line((p(42), p(54), p(54), p(54)), fill="#a92b4b", width=p(1.4))

im = im.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
im.save("3en.png", optimize=True)
im.save("3en.ico", format="ICO",
        sizes=[(16,16), (24,24), (32,32), (48,48), (64,64), (128,128), (256,256)])
print("Generated 3EN INSPECT eye icon: PNG and multi-resolution ICO.")
