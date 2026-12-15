#!/usr/bin/env python3
"""Builds the static pages of the LittleLeap Studios site from one shared header and footer.

Run from the repo root:  python3 tools/build.py
Video lists are not built here: site.js reads data/episodes.json in the browser, so a new
episode only needs a new entry in that file (and a thumbnail in img/ep/). privacy.html is
hand-written and not touched by this script.
"""
import html
import json
import re
from pathlib import Path

# Cookie-free Cloudflare Web Analytics beacon, added to every page just before </body>.
CF_ANALYTICS = ("<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' "
                "data-cf-beacon='{\"token\": \"bce9ba3fe76d4105a100c0bf23e68e3d\"}'></script><!-- End Cloudflare Web Analytics -->")

ROOT = Path(__file__).resolve().parent.parent

CHANNEL = "https://www.youtube.com/@Little-Leap-Studios"
ALBUM = {
    "YouTube Music": "https://music.youtube.com/playlist?list=OLAK5uy_lAPZxpzq42qz_niKa5uN-WCKtWJCeMWag",
    "Spotify": "https://open.spotify.com/album/4PjG8Ojt5KI5LFeBbY4HzU",
    "Apple Music": "https://music.apple.com/us/album/little-leap/6835114843",
    "All stores": "https://distrokid.com/hyperfollow/mkda/little-leap",
}
CONTACT = "info@littleleapstudios.com"
STORE = "https://store.littleleapstudios.com"
ETSY = "https://www.etsy.com/shop/LittleLeapStudios"
PRODUCTS = [
    # (Payhip link, image, tag, title, price, text)
    ("/b/BvnQF", "img/shop/books/card_aw.jpg", "Printed book", "Big Meadow Friends Coloring Book: Autumn & Winter", "<s style=\"opacity:.6;font-weight:400\">$20</s> $16 <span style=\"color:#E06A2C\">20% off until 10 Jan</span>",
     "A real paperback: 86 pages, US Letter, every friend in a cozy autumn or winter look, seasonal scenes, dance moves and drawing lessons, "
     "each page with a small color example. Also in German, Italian, Spanish, French and Portuguese. Printed for you and posted to your door."),
    ("/b/FghAz", "img/shop/books/card_ss.jpg", "Printed book", "Big Meadow Friends Coloring Book: Spring & Summer", "<s style=\"opacity:.6;font-weight:400\">$20</s> $16 <span style=\"color:#E06A2C\">20% off until 10 Jan</span>",
     "A real paperback: 86 pages, US Letter, every friend in a sunny spring or summer look, seasonal scenes, dance moves and drawing lessons, "
     "each page with a small color example. Also in German, Italian, Spanish, French and Portuguese. Printed for you and posted to your door."),
    ("/b/2KYVS", "img/shop/cover_sample.jpg", "Free", "Free coloring pages: Zippy and Tomo", "Free",
     "Two pages to try at home, in A4 and US Letter."),
    ("/b/wRYPI", "img/shop/cover_coloring_pack.png", "Printable", "Big Meadow Friends Coloring Pack", "$5.90",
     "18 coloring pages, one for every friend, with bold even lines and a little color guide. A4 and US Letter PDFs."),
    ("/b/8yCBJ", "img/shop/cover_wallpapers.jpg", "Download", "Big Meadow Wallpapers", "$0.90",
     "6 designs in phone, tablet and computer sizes: 18 images in one ZIP."),
    ("/b/EPde2", "img/shop/album_cover.jpg", "Music", "Little Leap album by MKDA", "$7.90",
     "All 8 songs from the stories as MP3 and WAV, with the album cover."),
    ("/b/7Um31", "img/shop/cover_cameo.jpg", "Gift", "Your child's character in a LittleLeap episode", "$75",
     "Create an animal friend with your child: a first name or nickname, an animal, a favourite colour, an accessory and a happy catch phrase. "
     "The friend appears in an upcoming story and you get a collector card. Booked at least one month ahead, only one or two places per story; "
     "a parent orders and gives consent, first names only, and anything we can't make is fully refunded."),
]


def shop_cards():
    out = []
    for link, img, tag, title, price, text in PRODUCTS:
        out.append(f'''
    <a class="card" href="{STORE}{link}"><img class="thumb" loading="lazy" src="{img}" alt="" style="aspect-ratio:4/3;object-fit:cover"><div class="body"><span class="tag">{tag}</span><h3>{title}</h3><p>{text}</p><div class="meta"><strong>{price}</strong></div><span class="btn">{"Get it free" if price == "Free" else "Buy"}</span></div></a>''')
    return "".join(out)

# Meet the friends. Pictures in img/friends/ are drawn at each friend's true size next to the others
# (series canon, Zippy = 380) with one even outline, so the line-up matches the stories.
# (key, name, kind, accessory, accessory colour, blurb, catchphrase or "")
FRIENDS = [
    ("zippy", "Zippy", "the hare", "blue sneakers", "#2F80ED",
     "The fastest, bounciest hare in the Big Meadow. Zippy loves to race, and is learning that being kind matters more than coming first.",
     "Zoom, zoom, ZIPPY!"),
    ("tomo", "Tomo", "the tortoise", "red knitted scarf", "#D94A3D",
     "Calm, kind and never in a hurry. Tomo loves strawberries and always gets there in the end.",
     "Slow and steady!"),
    ("olly", "Olly", "the owl", "golden whistle", "#F2C14E",
     "Judge Olly is the meadow's wise owl. With big round glasses and a golden whistle, Olly gets every game and every race started.",
     "Hoo-hoo, hooray!"),
    ("pip", "Pip", "the squirrel", "green leaf cap", "#6BBF59",
     "A tiny orange squirrel who is always ready to help. Pip and twin Pop love to finish each other's sentences.",
     "Small paws… big help!"),
    ("pop", "Pop", "the squirrel", "yellow leaf cap", "#F5D04A",
     "Pip's twin: just as tiny, just as cheerful, and always a little bit hungry for snacks.",
     "Small paws… big help!"),
    ("freddie", "Freddie", "the frog", "yellow bow tie", "#F5C542",
     "A friendly frog with freckles and a bow tie. Freddie loves helping out and playing with funny words.",
     "Ribbit-tastic!"),
    ("snail", "Snail", "the snail", "purple swirl shell", "#B9A3E3",
     "The smallest friend in the meadow. Snail is always polite and always on the way somewhere.",
     "Just passing through!"),
    ("little_sugar", "Little Sugar", "the teddy bear", "soft butter-yellow fur", "#E9D27A",
     "A soft, cosy teddy bear. When it's time to sleep, Little Sugar's gentle magic paws help all his friends drift off to sweet dreams.",
     ""),
    ("silvia", "Silvia", "the squirrel", "plum-purple bow", "#8E44AD",
     "A lively brown squirrel who is never still for long. Silvia collects nuts and shares them with everyone. Her best friend is Little Sugar.",
     "Quick paws, big heart!"),
    ("johnatan", "Johnatan", "the monkey", "lime-green propeller cap", "#B5D33D",
     "A playful monkey who loves climbing, music, dancing and movies, and laughs a lot with best friend Marco.",
     "And… action!"),
    ("marco", "Marco", "the wolf", "indigo neckerchief", "#3F51B5",
     "A fluffy blue-grey wolf with a big, gentle smile. Marco loves movies and laughing together with best friend Johnatan.",
     "Howl-o, friends!"),
    ("leo", "Leo", "the lion cub", "navy bow tie", "#1F3A6B",
     "A little lion with a mane like the sun. Leo is a bit shy: he roars very softly, then giggles.",
     "Roar… hee-hee!"),
    ("tara", "Tara", "the tiger cub", "pink headband", "#E0559A",
     "Bouncy, brave and kind. Tara is always the first to try something new.",
     "Brave and bouncy!"),
    ("bao", "Bao", "the panda", "teal beanie", "#2A9D8F",
     "A round, sleepy-happy panda. Bao eats very slowly and says funny, wise things.",
     "Easy does it!"),
    ("muriel", "Muriel", "the fox", "mint-green beret", "#7ED6A5",
     "A clever, curious fox who paints pictures and invents new games for everyone to play.",
     "Ta-da! Let's create!"),
    ("alex", "Alex", "the giraffe", "coral-orange cap", "#FF8C42",
     "The tallest friend in the meadow. From way up high, Alex always spots things first.",
     "I see it first!"),
    ("david", "David", "the reindeer", "forest-green scarf", "#2E7D4F",
     "A calm, warm grown-up reindeer. David is always there when the little ones need a helping hoof.",
     "Here to help!"),
    ("zuzu", "Zuzu", "the hummingbird", "red racing goggles", "#E53935",
     "A tiny hummingbird who is super fast and always zooming past. Did you see Zuzu? Whoosh!",
     ""),
]
FRIEND_SIZES = {"zippy": (88, 220), "tomo": (140, 130), "little_sugar": (89, 146), "silvia": (138, 162),
                "pip": (68, 76), "pop": (67, 77), "olly": (114, 140), "bao": (94, 174), "leo": (104, 151),
                "tara": (102, 150), "johnatan": (113, 150), "alex": (111, 230), "freddie": (64, 99),
                "david": (132, 220), "marco": (140, 191), "muriel": (131, 173), "snail": (54, 48), "zuzu": (58, 48)}


def friend_short(name, videos):
    """The friend's own "Meet ..." Short, else another Short with the friend's name in its title (same rule as site.js)."""
    shorts = sorted((v for v in videos if v.get("type") == "short"), key=lambda v: v.get("date", ""))
    word = re.compile(r"\b" + re.escape(name) + r"\b", re.I)
    meet = [v for v in shorts if re.match(r"meet " + re.escape(name) + r"\b", v["title"], re.I)]
    if meet:
        return meet[0], True
    other = [v for v in shorts if word.search(v["title"])]
    return (other[0], False) if other else (None, False)


def friend_cards():
    videos = json.loads((ROOT / "data" / "episodes.json").read_text(encoding="utf-8")).get("videos", [])
    out = []
    for key, name, kind, acc, colour, blurb, say in FRIENDS:
        w, h = FRIEND_SIZES[key]
        v, own = friend_short(name, videos)
        if v:
            label = "Watch “Meet " + name + "”" if own else "Watch " + name + " in a Short"
            link = f'<a class="btn" data-short href="https://www.youtube.com/shorts/{v["youtube"]}" target="_blank" rel="noopener">▶ {html.escape(label)}</a>'
        else:
            link = (f'<a class="btn ghost" data-short href="{CHANNEL}/shorts" target="_blank" rel="noopener">'
                    f'{html.escape(name)}\'s Short is coming soon</a>')
        out.append(f'''
    <article class="friend" id="{key}" data-name="{name}" style="--sig:{colour}">
      <a class="stage" href="friend-{key}.html" aria-label="More about {name}"><img src="img/friends/{key}.webp" width="{w}" height="{h}" loading="lazy" alt="{name} {kind}, with {acc}"></a>
      <div class="body">
        <h3><a href="friend-{key}.html">{name}</a> <span class="kind">{kind}</span></h3>
        <div class="acc"><span class="dot" aria-hidden="true"></span>{acc}</div>
        <p>{html.escape(blurb)}</p>{f'<p class="say">“{html.escape(say)}”</p>' if say else ""}
        <div class="links">{link}<a class="more" href="friend-{key}.html">More about {name} →</a></div>
      </div>
    </article>''')
    return "".join(out)


# Per-friend pages (friend-<key>.html). Big pictures in img/friends/big/ fit a 300 px box with one even
# outline; the "How big?" strip reuses the true-size pictures next to Zippy.
FRIEND_BIG = {"zippy": (122, 302), "tomo": (298, 276), "little_sugar": (184, 302), "silvia": (257, 300),
              "pip": (266, 298), "pop": (264, 300), "olly": (244, 302), "bao": (162, 301), "leo": (206, 300),
              "tara": (204, 301), "johnatan": (224, 300), "alex": (145, 301), "freddie": (190, 298),
              "david": (182, 301), "marco": (222, 302), "muriel": (227, 300), "snail": (300, 272), "zuzu": (300, 250)}
# key: (things to know, best friend key or None)
FRIEND_MORE = {
    "zippy": (["Can run all the way across the Big Meadow in one big zoom.", "Has very long ears with soft pink tips, and pink star-shaped cheeks.",
               "Sometimes gets distracted halfway through a race, but always comes back to cheer for friends."], "tomo"),
    "tomo": (["Has a round green shell with soft hexagon patterns.", "Favourite food: juicy red strawberries.",
              "Never rushes, and that is how Tomo won the very first Big Meadow Race."], "zippy"),
    "olly": (["Wears big round glasses with thin gold frames.", "Blows the golden whistle to start every race and every game.",
              "Is a little bit dramatic, and loves to announce the winners."], None),
    "pip": (["Is so small that Pip fits under Zippy's ear.", "Has a huge, fluffy curled tail.",
             "Likes to start a sentence and let Pop finish it."], "pop"),
    "pop": (["Looks just like Pip, but wears a yellow cap instead of a green one.", "Always has room for one more snack.",
             "Finishes Pip's sentences, every single time."], "pip"),
    "freddie": (["Has freckles and big eyes on the front of the face.", "Loves wordplay: everything good is “ribbit-tastic”.",
                 "Is the first to hop over when someone needs a hand."], None),
    "snail": (["Carries a pastel-purple swirl shell everywhere.", "Has two short eye stalks and rosy cheeks.",
               "Pops up in lots of stories, always just passing through."], None),
    "little_sugar": (["Is a soft teddy bear, all one butter-yellow colour.", "Uses gentle magic paws to help friends fall asleep.",
                      "Makes sure Silvia has sweet honey dreams every night."], "silvia"),
    "silvia": (["Is chestnut-brown, not orange like Pip and Pop.", "Wears a plum-purple bow on one ear.",
                "Is so lively that only Little Sugar's sleepy magic can calm her down at bedtime."], "little_sugar"),
    "johnatan": (["Has a lime-green cap with a little propeller on top.", "Loves movies and often says favourite lines from them.",
                  "Loves music, dancing and climbing as high as possible."], "marco"),
    "marco": (["Is a fluffy blue-grey wolf with big round ears and amber eyes.", "Is gentle and never, ever scary.",
               "Watches movies with Johnatan and they laugh and laugh."], "johnatan"),
    "leo": (["Has a big fluffy mane that looks like the sun.", "Is a little shy, even with such a big mane.",
             "Tries a big roar, but it always comes out soft, and then he giggles."], None),
    "tara": (["Has warm orange fur with rounded brown stripes.", "Wears a pink headband knotted at the side.",
              "Is always the first to try something new."], None),
    "bao": (["Is a round baby panda with black eye patches.", "Eats very, very slowly.",
             "Says funny, wise things, and loves a good nap."], None),
    "muriel": (["Is a red-orange fox with black paw socks and a fluffy tail.", "Wears a mint-green artist's beret.",
                "Paints pictures and makes up new games for everyone."], None),
    "alex": (["Is the tallest friend in the Big Meadow.", "Wears a coral-orange cap between his two little horns.",
              "Sees far away, so he spots things before anyone else."], None),
    "david": (["Is a grown-up reindeer with long legs and soft, rounded antlers.", "Wears a cosy forest-green scarf.",
               "Is calm and warm, and the little ones love to ask him for help."], None),
    "zuzu": (["Is a tiny turquoise and lime-green hummingbird.", "Wears red racing goggles for going super fast.",
              "Zooms past so quickly that you have to look carefully to spot Zuzu."], None),
}
# Stories each friend appears in (ids from data/episodes.json). Add new episodes here.
FRIEND_STORIES = {
    "zippy": ["EP01", "EP02", "EP03", "EP04", "EP05", "EP06"], "tomo": ["EP01", "EP02", "EP03", "EP04", "EP05", "EP06"],
    "olly": ["EP01", "EP02", "EP03", "EP05"], "pip": ["EP01", "EP02", "EP03", "EP04", "EP05", "EP06"],
    "pop": ["EP01", "EP02", "EP03", "EP04", "EP05", "EP06"], "freddie": ["EP01", "EP02", "EP03", "EP04", "EP05"],
    "snail": ["EP01", "EP02", "EP04"], "little_sugar": ["EP06"], "silvia": ["EP03", "EP06"], "johnatan": [],
    "marco": ["EP06"], "leo": ["EP05"], "tara": [], "bao": ["EP04", "EP06"], "muriel": ["EP06"], "alex": ["EP03"],
    "david": ["EP06"], "zuzu": [],
}


def friend_pages():
    data = json.loads((ROOT / "data" / "episodes.json").read_text(encoding="utf-8"))
    videos = data.get("videos", [])
    by_id = {v["id"]: v for v in videos}
    names = {f[0]: f[1] for f in FRIENDS}
    for i, (key, name, kind, acc, colour, blurb, say) in enumerate(FRIENDS):
        facts, best = FRIEND_MORE[key]
        bw, bh = FRIEND_BIG[key]
        prev_f, next_f = FRIENDS[i - 1], FRIENDS[(i + 1) % len(FRIENDS)]
        v, own = friend_short(name, videos)
        if v:
            label = "Watch “Meet " + name + "”" if own else "Watch " + name + " in a Short"
            main = f'<a class="btn" data-short href="https://www.youtube.com/shorts/{v["youtube"]}" target="_blank" rel="noopener">▶ {html.escape(label)}</a>'
        else:
            main = f'<a class="btn ghost" data-short href="{CHANNEL}/shorts" target="_blank" rel="noopener">{html.escape(name)}\'s Short is coming soon</a>'
        word = re.compile(r"\b" + re.escape(name) + r"\b", re.I)
        shorts = [x for x in sorted(videos, key=lambda x: x.get("date", "")) if x.get("type") == "short" and word.search(x["title"])]
        shorts_html = "".join(f'<li><a href="https://www.youtube.com/shorts/{x["youtube"]}" target="_blank" rel="noopener">{html.escape(x["title"])}</a></li>' for x in shorts)
        stories = [by_id[e] for e in FRIEND_STORIES[key] if e in by_id]
        story_html = "".join(
            f'<a class="card" href="https://www.youtube.com/watch?v={x["youtube"]}" target="_blank" rel="noopener">'
            f'<img class="thumb" loading="lazy" src="{x["thumb"]}" alt=""><div class="body"><span class="tag">Story</span>'
            f'<h3>{html.escape(x["title"])}</h3><div class="meta">{html.escape(x.get("story", ""))}</div></div></a>' for x in stories)
        if not stories:
            story_html = f'<p class="muted">{name} will join a story soon. <a href="{CHANNEL}" target="_blank" rel="noopener">Subscribe on YouTube</a> so you don\'t miss it.</p>'
        sw, sh = FRIEND_SIZES[key]
        zw, zh = FRIEND_SIZES["zippy"]
        size_row = (f'<img src="img/friends/{key}.webp" width="{sw}" height="{sh}" alt="{name}">' if key == "zippy" else
                    f'<img src="img/friends/zippy.webp" width="{zw}" height="{zh}" alt="Zippy"><img src="img/friends/{key}.webp" width="{sw}" height="{sh}" alt="{name}">')
        size_note = ("Zippy is the size every friend is measured against." if key == "zippy" else
                     f"Here is {name} standing next to Zippy, both at their real size.")
        best_html = (f'<p class="best">Best friend: <a href="friend-{best}.html">{names[best]}</a></p>' if best else "")
        page(f"friend-{key}.html", f"{name} {kind}",
             f"Meet {name} {kind} from the Big Meadow: {blurb}",
             f"""
<section class="block"><div class="wrap">
  <p class="small"><a href="friends.html">← All the friends</a></p>
  <div class="friend-hero" data-name="{name}" style="--sig:{colour}">
    <div class="pic"><img src="img/friends/big/{key}.webp" width="{bw}" height="{bh}" alt="{name} {kind}, with {acc}"></div>
    <div>
      <h1>{name} <span class="kind">{kind}</span></h1>
      <div class="acc"><span class="dot" aria-hidden="true"></span>Always wears: {acc}</div>
      <p class="lead">{html.escape(blurb)}</p>
      {f'<p class="say big">“{html.escape(say)}”</p>' if say else ""}
      {best_html}
      <div class="btns">{main}</div>
    </div>
  </div>
</div></section>
<section class="block"><div class="wrap">
  <div class="two">
    <div>
      <h2>Things to know about {name}</h2>
      <ul class="ticks">{"".join(f"<li>{html.escape(t)}</li>" for t in facts)}</ul>
    </div>
    <div>
      <h2>How big is {name}?</h2>
      <div class="sizes">{size_row}</div>
      <p class="small muted">{size_note}</p>
    </div>
  </div>
</div></section>
<section class="block"><div class="wrap">
  <h2>Find {name} in these stories</h2>
  <div class="grid">{story_html}</div>
  {f'<h2 style="margin-top:28px">Shorts with {name}</h2><ul class="shorts">{shorts_html}</ul>' if shorts else ""}
</div></section>
<section class="block"><div class="wrap">
  <p>Love {name}? Color {name} in at home with the <a href="shop.html">Big Meadow coloring pages or the printed coloring book</a>.</p>
  <nav class="friend-nav" aria-label="More friends">
    <a class="btn ghost" href="friend-{prev_f[0]}.html">← {prev_f[1]}</a>
    <a class="btn ghost" href="friends.html">All the friends</a>
    <a class="btn ghost" href="friend-{next_f[0]}.html">{next_f[1]} →</a>
  </nav>
</div></section>
""", scripts=True)


NAV = [("index.html", "Home"), ("friends.html", "Friends"), ("watch.html", "Watch"), ("listen.html", "Listen"),
       ("play.html", "Play"), ("shop.html", "Shop"), ("parents.html", "Parents")]


def page(file, title, description, body, scripts=False):
    cur = ' aria-current="page"'
    nav = "".join(
        f'<a href="{href}"{cur if href == file or (href == "friends.html" and file.startswith("friend-")) else ""}>{name}</a>'
        for href, name in NAV)
    js = '\n<script src="site.js" defer></script>' if scripts else ""
    full_title = "LittleLeap Studios" if file == "index.html" else f"{title} · LittleLeap Studios"
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{full_title}</title>
<meta name="description" content="{description}">
<meta name="theme-color" content="#dff1fa">
<link rel="icon" type="image/png" href="img/medallion.png">
<link rel="stylesheet" href="style.css">{js}
</head>
<body>
<header class="top"><div class="wrap">
  <a class="brand" href="index.html"><img src="img/logo.png" alt="LittleLeap Studios" width="115" height="40"></a>
  <nav class="nav" aria-label="Main">{nav}</nav>
</div></header>
<main>
{body.strip()}
</main>
<footer class="site"><div class="wrap">
  <span>© LittleLeap Studios</span>
  <a href="parents.html">For parents</a>
  <a href="privacy.html">Privacy policy</a>
  <a href="mailto:{CONTACT}">{CONTACT}</a>
  <a href="{CHANNEL}" target="_blank" rel="noopener">YouTube</a>
</div></footer>
{CF_ANALYTICS}
</body>
</html>
"""
    (ROOT / file).write_text(html, encoding="utf-8")
    print("wrote", file)


def album_buttons():
    return "".join(
        f'<a class="btn{"" if i == 0 else " ghost"}" href="{url}" target="_blank" rel="noopener">{name}</a>'
        for i, (name, url) in enumerate(ALBUM.items()))


# ---------------------------------------------------------------- Home
page("index.html", "Home",
     "Gentle cartoon stories for children aged 3 to 7: classic public-domain tales retold with Zippy, Tomo and their friends from the Big Meadow.",
     f"""
<section class="hero"><div class="wrap">
  <div>
    <h1>Gentle stories from the Big Meadow</h1>
    <p class="lead">Zippy the hare, Tomo the tortoise and their friends retell classic fairy tales and fables for children aged 3 to 7. Every story is warm and funny, has no villains and ends calmly, with little moments where children can join in.</p>
    <div class="btns">
      <a class="btn" href="watch.html">Watch the stories</a>
      <a class="btn ghost" href="friends.html">Meet the friends</a>
      <a class="btn ghost" href="listen.html">Listen to the album</a>
    </div>
  </div>
  <a class="cast" href="friends.html" aria-label="Meet the friends">
    <img src="img/cast/zippy.webp" alt="" width="76" height="190">
    <img src="img/cast/tomo.webp" alt="" width="130" height="121">
    <img src="img/cast/silvia.webp" alt="" width="100" height="116">
    <img src="img/cast/little_sugar.webp" alt="" width="104" height="144">
  </a>
</div></section>

<section class="block"><div class="wrap">
  <div id="next"></div>
</div></section>

<section class="block"><div class="wrap">
  <h2>Latest stories</h2>
  <div class="grid" id="latest"><p>Loading…</p></div>
  <div class="btns"><a class="btn ghost" href="watch.html">See all stories and Shorts</a></div>
</div></section>

<section class="block"><div class="wrap">
  <div class="grid">
    <a class="card" href="listen.html"><img class="thumb" src="img/album.jpg" alt="Little Leap album cover" style="aspect-ratio:16/9;object-position:center 58%"><div class="body"><span class="tag">Music</span><h3>The “Little Leap” album</h3><div class="meta">8 gentle songs from the Big Meadow</div></div></a>
    <a class="card" href="play.html"><img class="thumb" src="img/play_race.jpg" alt=""><div class="body"><span class="tag">Games</span><h3>Meadow Games</h3><div class="meta">The Big Meadow Race and Meadow Memory, free in the browser</div></div></a>
    <a class="card" href="shop.html"><img class="thumb" src="img/shop/cover_coloring_pack.png" alt="" style="aspect-ratio:16/9;object-fit:cover"><div class="body"><span class="tag">Shop</span><h3>Coloring pages and gifts</h3><div class="meta">The printed coloring book, free coloring pages, the coloring pack, wallpapers, the album and a character gift</div></div></a>
  </div>
</div></section>

<section class="block"><div class="wrap narrow">
  <h2>LittleLeap News</h2>
  <div id="news" style="margin-bottom:16px"></div>
  <p>Happy news for kids aged 3 to 7, live on YouTube from the LittleLeap Studios channel. Zippy, Tomo and their friends share good news from around the world, fun facts, new words, counting, kindness and the local weather.</p>
  <p>Editions go live every morning and after school for friends in the UK and Ireland, the US East Coast and Eastern Australia.</p>
  <p><a href="https://www.youtube.com/channel/UCfHazWNqEypzrdYbXHwj4kg">Watch LittleLeap Studios on YouTube</a></p>
  <p>The LittleLeap News app on Google is only used by LittleLeap Studios itself, to schedule its own live editions on its own YouTube channel and read its own channel statistics.</p>
  <p class="small"><a href="privacy.html">Privacy policy</a> · Contact: <a href="mailto:{CONTACT}">{CONTACT}</a></p>
</div></section>
""", scripts=True)

# ---------------------------------------------------------------- Friends
page("friends.html", "Meet the friends",
     "Meet Zippy, Tomo and all their friends from the Big Meadow, and watch each friend's own one-minute Short.",
     f"""
<section class="block"><div class="wrap">
  <h1>Meet the friends</h1>
  <p class="lead">Say hello to everyone who lives in the Big Meadow! Each friend has a favourite colour, one special thing they always wear, and a little one-minute Short where you can meet them. Everyone is drawn at their real size next to the others, so you can see who is tall and who is tiny.</p>
  <div class="friends">{friend_cards()}
  </div>
  <p class="small muted" style="margin-top:20px">New friends join with the new stories. Shorts open on YouTube.</p>
  <div class="btns"><a class="btn" href="{CHANNEL}/shorts" target="_blank" rel="noopener">All Shorts on YouTube</a><a class="btn ghost" href="watch.html">Watch the stories</a></div>
</div></section>
""", scripts=True)

friend_pages()

# ---------------------------------------------------------------- Watch
page("watch.html", "Watch",
     "Every LittleLeap Studios story, story collection and Short, with links to watch on YouTube.",
     f"""
<section class="block"><div class="wrap">
  <h1>Watch</h1>
  <p class="lead">A new story every two weeks, about 10 minutes each, with chapters. Each one retells a public-domain tale in our own words. Audio is also available in Spanish, Italian, Portuguese (Brazil), German and French: pick the language under ⚙️ “Audio track” on YouTube.</p>
  <div id="next"></div>
</div></section>
<section class="block"><div class="wrap">
  <h2>Stories</h2>
  <div class="grid" id="episodes"><p>Loading…</p></div>
</div></section>
<section class="block"><div class="wrap">
  <h2>Shorts</h2>
  <p class="muted">One-minute meet-the-friends, learning and bedtime Shorts.</p>
  <ul class="shorts" id="shorts"></ul>
  <div class="btns"><a class="btn" href="{CHANNEL}" target="_blank" rel="noopener">Open the YouTube channel</a></div>
</div></section>
""", scripts=True)

# ---------------------------------------------------------------- Listen
tracks = ["Good Morning, Meadow", "Tiptoe Adventure", "Brave Together", "We Did It!",
          "Meadow Dance-Off", "Sunset Goodnight", "Everything's All Right Now", "Sleepy Paws Lullaby"]
page("listen.html", "Listen",
     "Little Leap, the album: 8 gentle songs from the Big Meadow by LittleLeap Studios.",
     f"""
<section class="block"><div class="wrap">
  <h1>Listen</h1>
  <div class="album">
    <img src="img/album.jpg" alt="Little Leap album cover: a glowing sprout under a full moon" width="320" height="320">
    <div>
      <h2>Little Leap</h2>
      <p>8 gentle songs from the Big Meadow: the music you hear in the stories, from the first “good morning” to the last lullaby.</p>
      <ol class="tracks">{"".join(f"<li>{t}</li>" for t in tracks)}</ol>
      <div class="btns">{album_buttons()}</div>
    </div>
  </div>
</div></section>
""")

# ---------------------------------------------------------------- Play
page("play.html", "Play",
     "Free Meadow Games for young children: The Big Meadow Race and Meadow Memory. No ads, no sign-up.",
     """
<section class="block"><div class="wrap">
  <h1>Play</h1>
  <p class="lead">Free games with the Big Meadow friends. They run in the browser on a phone, tablet or computer, with no ads, no sign-up and nothing collected.</p>
  <div class="appband">
    <img class="appicon" src="img/app_memory.jpg" alt="" width="72" height="72">
    <div class="apptext"><h2>Meadow Memory app</h2><p>Get Meadow Memory on your phone or tablet. Free, no ads, works without internet.</p></div>
    <div class="stores">
      <a class="store" href="https://apps.apple.com/app/meadow-memory/id6838015240" target="_blank" rel="noopener" aria-label="Download Meadow Memory on the App Store"><svg viewBox="0 0 384 512" aria-hidden="true"><path fill="#fff" d="M318.7 268.7c-.2-36.7 16.4-64.4 50-84.8-18.8-26.9-47.2-41.7-84.7-44.6-35.5-2.8-74.3 20.7-88.5 20.7-15 0-49.4-19.7-76.4-19.7C63.3 141.2 4 184.8 4 273.5q0 39.3 14.4 81.2c12.8 36.7 59 126.7 107.2 125.2 25.2-.6 43-17.9 75.8-17.9 31.8 0 48.3 17.9 76.4 17.9 48.6-.7 90.4-82.5 102.6-119.3-65.2-30.7-61.7-90-61.7-91.9zm-56.6-164.2c27.3-32.4 24.8-61.9 24-72.5-24.1 1.4-52 16.4-67.9 34.9-17.5 19.8-27.8 44.3-25.6 71.9 26.1 2 49.9-11.4 69.5-34.3z"/></svg><span><small>Download on the</small>App Store</span></a>
      <span class="store soon" aria-label="Google Play: coming soon"><svg viewBox="0 0 512 512" aria-hidden="true"><path fill="#34a853" d="M48 24l250 232L48 488c-9-5-14-15-14-27V51c0-12 5-22 14-27z"/><path fill="#fbbc04" d="M378 182l-80 74 80 74 70-40c24-14 24-54 0-68z"/><path fill="#4285f4" d="M48 24c7-4 17-4 27 2l303 156-80 74z"/><path fill="#ea4335" d="M48 488l250-232 80 74L75 486c-10 6-20 6-27 2z"/></svg><span><small>Coming soon to</small>Google Play</span></span>
    </div>
  </div>
  <div class="grid play">
    <a class="card" href="https://mkda.github.io/games/meadow-race/"><img class="thumb" src="img/play_race.jpg" alt=""><div class="body"><span class="tag">Game</span><h3>The Big Meadow Race</h3><div class="meta">Race with Tomo and Zippy, just like in the very first story.</div><span class="btn">Play</span></div></a>
    <a class="card" href="https://mkda.github.io/games/memory/"><img class="thumb" src="img/play_memory.jpg" alt=""><div class="body"><span class="tag">Game</span><h3>Meadow Memory</h3><div class="meta">Find the pairs, 14 levels from very easy to all 18 friends. Also on the App Store.</div><span class="btn">Play</span></div></a>
  </div>
  <p class="small muted" style="margin-top:16px"><a href="https://mkda.github.io/games/">All Meadow Games</a> · <a href="https://mkda.github.io/games/memory/privacy.html">Games privacy policy</a></p>
</div></section>
""")

# ---------------------------------------------------------------- Shop
page("shop.html", "Shop",
     "LittleLeap Studios shop: the printed Big Meadow Friends coloring book, free coloring pages, the Big Meadow coloring pack, wallpapers, the Little Leap album and a gift that puts a child's own animal friend in a story.",
     f"""
<section class="block"><div class="wrap">
  <h1>Shop</h1>
  <p class="lead">For grown-ups. Everything is a digital download, except the printed coloring book, which is printed for you and posted, and the gift, which we make by hand. Checkout runs on our store at <a href="{STORE}">store.littleleapstudios.com</a> (powered by Payhip), so this site never handles payments. Prefer Etsy? We're there too.</p>
  <div class="grid">{shop_cards()}
  </div>
  <div class="btns" style="margin-top:20px"><a class="btn" href="{STORE}">Open the LittleLeap store</a><a class="btn ghost" href="{ETSY}" target="_blank" rel="noopener">Our Etsy shop</a></div>
  <p class="small muted" style="margin-top:12px">Prices in US dollars on our store; Etsy shows prices in your own currency. Questions about an order: <a href="mailto:{CONTACT}">{CONTACT}</a></p>
</div></section>
""")

# ---------------------------------------------------------------- Parents
page("parents.html", "For parents",
     "About LittleLeap Studios: how the stories are made, how AI tools are used, and how we keep things safe for young children.",
     f"""
<section class="block"><div class="wrap narrow">
  <h1>For parents</h1>
  <h2>What LittleLeap is</h2>
  <p>LittleLeap Studios makes gentle cartoon stories for children aged 3 to 7. We retell classic public-domain fables and fairy tales, such as Aesop and the Brothers Grimm, in our own words, with our own original characters: Zippy the hare, Tomo the tortoise, Silvia the squirrel, Little Sugar the bear and their friends from the Big Meadow.</p>
  <ul class="ticks">
    <li>No villains and no scary moments: problems are solved with kindness and teamwork.</li>
    <li>Calm endings, so a story works well before a nap or bedtime.</li>
    <li>Join-in moments: counting, waving, flapping like Zippy.</li>
    <li>About 10 minutes per story, with chapters. A new one every two weeks.</li>
  </ul>
  <h2>How we use AI</h2>
  <p class="note">The stories are written, directed and checked by a person. We use AI tools to help draw the pictures, voice the characters and compose the music, and every episode is reviewed by hand before it goes online. Each YouTube description says that AI tools were used.</p>
  <h2>Safety and privacy</h2>
  <ul class="ticks">
    <li>All our videos are marked “Made for Kids” on YouTube.</li>
    <li>This website has no ads, no cookies and no sign-up. We count visits with Cloudflare Web Analytics, which sets no cookies and collects no personal data. Videos open on YouTube.</li>
    <li>Our games collect no data.</li>
    <li>Read the <a href="privacy.html">privacy policy</a>.</li>
  </ul>
  <h2>Contact</h2>
  <p>Questions, ideas or a story your child loves? Write to <a href="mailto:{CONTACT}">{CONTACT}</a>.</p>
</div></section>
""")
