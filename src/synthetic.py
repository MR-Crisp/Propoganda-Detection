"""Render synthetic memes: caption text laid out over a background picture.

Reads data/synthetic/synthetic_set.txt (same JSON format as the SemEval file, plus
"description", the prompt used for the picture, and "caption", the caption in capitals).
For each meme, loads data/synthetic/backgrounds/<id>.jpg, picks a layout (seeded by the id,
so re-runs are identical), saves data/synthetic/<image> and writes the text as drawn back
into "text". The first line of the caption is the top/first part, the rest the second part.
Layouts copy what the real SemEval memes do, so the model can't tell synthetic memes apart by style.
"""
import io
import json
import random
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

TECHNIQUES = {
    "Smears", "Loaded Language", "Name calling/Labeling", "Glittering generalities (Virtue)",
    "Appeal to (Strong) Emotions", "Appeal to fear/prejudice", "Transfer", "Doubt",
    "Exaggeration/Minimisation", "Whataboutism", "Slogans", "Flag-waving",
    "Misrepresentation of Someone's Position (Straw Man)", "Causal Oversimplification",
    "Thought-terminating cliché",
}
SIZE = 720  # median size of the SemEval memes
DIR = Path(__file__).resolve().parent.parent / "data" / "synthetic"
F = "/usr/share/fonts/truetype/"
BOLD = [F + "liberation/LiberationSansNarrow-Bold.ttf", F + "dejavu/DejaVuSans-Bold.ttf",
        F + "liberation/LiberationSans-Bold.ttf", "/usr/share/fonts/opentype/urw-base35/NimbusSansNarrow-Bold.otf"]
PLAIN = [F + "liberation/LiberationSans-Regular.ttf", F + "dejavu/DejaVuSans.ttf"]
SERIF = F + "liberation/LiberationSerif-Bold.ttf"
HANDLES = ["@valdoria_truth", "@wake_up_valdoria", "facebook.com/TheRealNewsPage", "@karvonia.today",
           "@patriot_memes_daily", "@common_sense_corner", "memezone.vd", "@the_unfiltered_page"]

# --- turning the stored capitals into normal sentence case (for tweet-style layouts) ---
_WORDS = (Path("/usr/share/dict/words").read_text().split()
          + Path("/usr/share/dict/british-english").read_text().split())
_NAMES = {w for w in _WORDS if w[:1].isupper()}
_LOWER = {w for w in _WORDS if w.islower()} | {"crypto", "superfood", "headteacher", "gran", "doesn't",
                                                "radicalising", "criticise", "criticises"}
_TITLES = {"mayor", "senator", "dr", "councillor", "minister", "ceo", "general", "teacher", "director",
           "striker", "influencer", "chef", "candidate", "father", "stargazer", "emperor", "headmaster", "prime"}
_ACRO = {"AI", "CEO", "TV", "CCTV", "NHS", "UK", "EU", "OK"}
_NAME_TAILS = {"united", "bay", "rovers", "hawks", "academy", "bank", "party", "city", "pharmaceuticals"}


def sentence_case(caps):
    out, prev, start, proper = [], "", True, False
    for tok in re.split(r"(\s+)", caps):
        m = re.match(r"([^A-Z0-9]*)([A-Z0-9'\-]+)(.*)", tok)
        if not m:
            out.append(tok)
            start = start or "\n" in tok  # a new caption line starts a sentence
            continue
        a, w, b = m.groups()
        base = w.split("'")[0]
        if base in _ACRO:
            x = w
        elif (start or base == "I"
              or (w.lower() not in _LOWER and all(p.lower() not in _LOWER for p in base.split("-")))
              or (prev in _TITLES and base.capitalize() in _NAMES)
              or (proper and (base.capitalize() in _NAMES or base.lower() in _NAME_TAILS))):
            x = w.capitalize()
        else:
            x = w.lower()
        x = "A's" if w == "A'S" else x
        out.append(a + x + b)
        proper = x[:1].isupper() and base.lower() not in _LOWER and not b
        prev, start = base.lower(), bool(re.search(r"[.!?:]$", tok))
    # a title right before a name is part of the name: "Councillor Grant", "Prime Minister Alden"
    return re.sub(r"\b(prime minister|councillor|senator|mayor|minister|professor|director|headmaster|"
                  r"candidate|emperor|father|general|striker|chef|influencer)(?= [A-Z])",
                  lambda m: m.group(1).title(), "".join(out))


# --- drawing helpers ---
def wrap(text, font, width):
    lines = []
    for para in text.split("\n"):  # each paragraph starts on a new line
        start = len(lines)
        for word in para.split():
            if len(lines) > start and font.getlength(f"{lines[-1]} {word}") <= width:
                lines[-1] += f" {word}"
            else:
                lines.append(word)
    return lines


def fit(text, font_path, width, height, size):
    """Largest font (from size down) whose wrapped text fits in width x height."""
    while True:
        font = ImageFont.truetype(font_path, size)
        lines = wrap(text, font, width)
        if (max(font.getlength(l) for l in lines) <= width and len(lines) * size * 1.15 <= height) or size <= 16:
            return font, lines, int(size * 1.15)
        size -= 2


def text_block(draw, text, font_path, box, size, fill, align="ma", stroke=0):
    """Draw text wrapped inside box=(x0, y0, x1, y1); align 'ma' centres, 'la' left-aligns. Returns block height."""
    x0, y0, x1, y1 = box
    font, lines, lh = fit(text, font_path, x1 - x0, y1 - y0, size)
    x = (x0 + x1) / 2 if align == "ma" else x0
    for i, line in enumerate(lines):
        draw.text((x, y0 + i * lh), line, font=font, fill=fill, anchor=align,
                  stroke_width=stroke and max(2, font.size // 12), stroke_fill="black")
    return len(lines) * lh


def block_height(text, font_path, width, height, size):
    _, lines, lh = fit(text, font_path, width, height, size)
    return len(lines) * lh


def crop_square(img, w, h):
    """Resize and centre-crop img to w x h."""
    s = max(w / img.width, h / img.height)
    img = img.resize((int(img.width * s) + 1, int(img.height * s) + 1))
    l, t = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((l, t, l + w, t + h))


# --- layouts: each returns (image, text as drawn) ---
def classic(pic, top, bottom, r):
    """Impact-style top/bottom caption, white or yellow with a black outline."""
    font, fill = r.choice(BOLD), r.choice(["white"] * 4 + ["#ffe600"])
    d = ImageDraw.Draw(pic)
    text_block(d, top, font, (25, 14, SIZE - 25, SIZE / 3), 58, fill, stroke=1)
    if bottom:
        h = block_height(bottom, font, SIZE - 50, SIZE / 3, 58)
        text_block(d, bottom, font, (25, SIZE - h - 18, SIZE - 25, SIZE - 18), 58, fill, stroke=1)
    return pic, f"{top}\n{bottom}".strip()


def caption_bar(pic, top, bottom, r):
    """Tweet/Facebook style: black sentence-case text on a white bar above the picture."""
    text = sentence_case(f"{top}\n{bottom}".strip())
    font = r.choice(PLAIN)
    bar = block_height(text, font, SIZE - 50, SIZE * 0.4, 36) + 36
    img = Image.new("RGB", (SIZE, SIZE), "white")
    img.paste(crop_square(pic, SIZE, SIZE - bar), (0, bar))
    text_block(ImageDraw.Draw(img), text, font, (25, 18, SIZE - 25, bar), 36, "black", align="la")
    return img, text


def strip(pic, top, bottom, r):
    """Poster style: coloured headline and white text on a dark band at the bottom left."""
    font = r.choice(BOLD[:1] + BOLD[3:])
    h1 = block_height(top, font, SIZE - 60, SIZE / 4, 56)
    h2 = block_height(bottom, font, SIZE - 60, SIZE / 4, 44) if bottom else 0
    y = SIZE - h1 - h2 - 40
    band = Image.new("RGBA", (SIZE, SIZE - y + 10), (0, 0, 0, 170))
    pic.paste(band, (0, y - 10), band)
    d = ImageDraw.Draw(pic)
    text_block(d, top, font, (30, y, SIZE - 30, y + h1), 56, r.choice(["#ffe600", "#ff3b30", "#4fc3f7"]), "la")
    if bottom:
        text_block(d, bottom, font, (30, y + h1 + 6, SIZE - 30, SIZE - 10), 44, "white", "la")
    return pic, f"{top}\n{bottom}".strip()


def card(pic, top, bottom, r):
    """Quote card: text on a plain colour, with the picture small underneath (or not at all)."""
    bg, fg = r.choice([("#c62828", "white"), ("black", "white"), ("#0d2a5c", "white"), ("white", "black")])
    img = Image.new("RGB", (SIZE, SIZE), bg)
    text = f"{top}\n{bottom}".strip()
    font = r.choice([SERIF, BOLD[2]])
    if r.random() < 0.3:  # text only
        h = block_height(text, font, SIZE - 120, SIZE - 160, 54)
        text_block(ImageDraw.Draw(img), text, font, (60, (SIZE - h) / 2, SIZE - 60, SIZE - 60), 54, fg)
    else:
        text_block(ImageDraw.Draw(img), text, font, (50, 40, SIZE - 50, SIZE * 0.45), 48, fg)
        ph = int(SIZE * 0.46)
        img.paste(crop_square(pic, int(ph * 1.4), ph), ((SIZE - int(ph * 1.4)) // 2, SIZE - ph - 40))
    return img, text


def bubble(pic, top, bottom, r):
    """Speech bubble near the top (sentence case) plus an outlined caption at the bottom."""
    said = sentence_case(top)
    font = BOLD[2]
    w = int(SIZE * 0.55)
    h = block_height(said, font, w - 40, SIZE * 0.3, 32) + 34
    x = 20 if r.random() < 0.5 else SIZE - w - 20
    d = ImageDraw.Draw(pic)
    d.rounded_rectangle((x, 20, x + w, 20 + h), radius=28, fill="white", outline="black", width=3)
    tx = x + w * (0.3 if x > 20 else 0.7)
    d.polygon([(tx - 18, 18 + h), (tx + 18, 18 + h), (tx + (25 if x > 20 else -25), h + 70)],
              fill="white", outline="black")
    d.line([(tx - 16, 18 + h), (tx + 16, 18 + h)], fill="white", width=4)
    text_block(d, said, font, (x + 20, 37, x + w - 20, 20 + h), 32, "black")
    if bottom:
        bf = r.choice(BOLD)
        bh = block_height(bottom, bf, SIZE - 50, SIZE / 3, 54)
        text_block(d, bottom, bf, (25, SIZE - bh - 18, SIZE - 25, SIZE - 18), 54, "white", stroke=1)
    return pic, f"{said}\n{bottom}".strip()


LAYOUTS = [(classic, 30), (caption_bar, 25), (strip, 20), (bubble, 15), (card, 10)]


def touch_up(img, r):
    """Things real memes pick up from being shared: page handles, phone status bars, blur, JPEG damage."""
    d = ImageDraw.Draw(img)
    if r.random() < 0.5:
        f = ImageFont.truetype(r.choice(PLAIN), 18)
        xy, anchor = r.choice([((SIZE - 12, SIZE - 6), "rd"), ((12, SIZE - 6), "ld")])
        d.text(xy, r.choice(HANDLES), font=f, fill="white", anchor=anchor, stroke_width=1, stroke_fill="black")
    if r.random() < 0.1:  # screenshot from a phone
        bar = Image.new("RGB", (SIZE, 30), "black")
        bd = ImageDraw.Draw(bar)
        f = ImageFont.truetype(PLAIN[0], 18)
        bd.text((14, 15), f"{r.randint(7, 23)}:{r.randint(0, 59):02d}", font=f, fill="white", anchor="lm")
        bd.rectangle((SIZE - 50, 9, SIZE - 18, 21), outline="white", width=2)
        bd.rectangle((SIZE - 48, 11, SIZE - 48 + r.randint(6, 28), 19), fill="white")
        img = img.crop((0, 0, SIZE, SIZE - 30))
        canvas = Image.new("RGB", (SIZE, SIZE))
        canvas.paste(bar, (0, 0))
        canvas.paste(img, (0, 30))
        img = canvas
    if r.random() < 0.4:  # re-shared at a lower resolution
        small = r.randint(300, 560)
        img = img.resize((small, small)).resize((SIZE, SIZE))
    if r.random() < 0.2:
        img = img.filter(ImageFilter.GaussianBlur(0.8))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=r.randint(35, 90))
    return Image.open(buf).convert("RGB")


def render(meme):
    bad = set(meme["labels"]) - TECHNIQUES
    assert not bad, f"{meme['id']}: unknown techniques {bad}"
    meme.setdefault("caption", meme["text"])  # first run: the stored text is the capitals caption
    r = random.Random(meme["id"])
    pic = Image.open(DIR / "backgrounds" / f"{meme['id']}.jpg").convert("RGB").resize((SIZE, SIZE))
    top, _, bottom = meme["caption"].partition("\n")
    layout = r.choices([l for l, _ in LAYOUTS], [w for _, w in LAYOUTS])[0]
    img, meme["text"] = layout(pic, top, " ".join(bottom.split()), r)
    meme["layout"] = layout.__name__
    touch_up(img, r).save(DIR / meme["image"], quality=92)


if __name__ == "__main__":
    assert sentence_case("MAYOR PIKE SAYS VALDORIA'S AI IS GREAT. HE DOESN'T CARE") == \
        "Mayor Pike says Valdoria's AI is great. He doesn't care"
    assert sentence_case("DR ELENA FROST LOVES BRENTWICK UNITED") == "Dr Elena Frost loves Brentwick United"
    assert sentence_case("HE LIED\nHE KNOWS IT") == "He lied\nHe knows it"
    assert sentence_case("ASK PRIME MINISTER ALDEN, NOT THE MAYOR") == "Ask Prime Minister Alden, not the mayor"
    path = DIR / "synthetic_set.txt"
    memes = json.loads(path.read_text(encoding="utf-8"))
    for meme in memes:
        render(meme)
    path.write_text(json.dumps(memes, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = {l.__name__: sum(m["layout"] == l.__name__ for m in memes) for l, _ in LAYOUTS}
    print(f"rendered {len(memes)} memes, {sum(len(m['labels']) for m in memes) / len(memes):.2f} techniques each,"
          f" layouts {counts}")
