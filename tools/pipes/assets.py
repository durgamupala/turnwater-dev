#!/usr/bin/env python3
"""Asset register: every game asset with its catalog category and owner pipeline.

catalog.json lists categories (what the game needs). assets.json, beside it, lists the assets that exist:
each pipeline's own item lists (recipes, specs, cues, species...) read from the branch its owner works on,
and every shipped file under public/. Each entry says which category it belongs to, which owner makes it,
and which catalog item line it fills (null only for settings files that are not an item, such as scatter rules).

  python3 tools/pipes/assets.py               # check assets.json against the pipelines and the catalog
  python3 tools/pipes/assets.py --new         # list assets no entry covers yet, with a proposed category
  python3 tools/pipes/assets.py --add         # append those, marked "review": true, for a person to confirm
  python3 tools/pipes/assets.py --gaps        # catalog item lines no asset fills yet
  python3 tools/pipes/assets.py --by-owner    # counts per owner and category

Pipeline lists are read with `git show <ref>:<path>` from the owner's branch in catalog.json (origin/<branch>
first, then <branch>), falling back to the working tree. Fetch the owner branches first:
  git fetch origin 'refs/heads/claude/*:refs/remotes/origin/claude/*'
A source that can't be read is reported as "unread", never as missing assets.
"""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII", 8: "VIII"}


def git(*a):
    r = subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


class Src:
    """Reads one pipeline's files from its owner's branch (or the working tree)."""

    def __init__(self, cat, owner, ref=None):
        self.owner = owner
        br = ref or cat["owners"][owner].get("branch", "")
        self.refs = [r for r in ("origin/" + br, br) if re.fullmatch(r"[\w./-]+", br or "-")] if br else []
        self.used = None

    def _show(self, path):
        for r in self.refs:
            out = git("show", f"{r}:{path}")
            if out is not None:
                self.used = r
                return out
        p = os.path.join(ROOT, path)
        if os.path.exists(p):
            self.used = "worktree"
            return open(p).read()
        return None

    def json(self, path):
        t = self._show(path)
        return json.loads(t) if t is not None else None

    def ls(self, d):
        for r in self.refs:
            out = git("ls-tree", "--name-only", f"{r}:{d}")
            if out is not None:
                self.used = r
                return sorted(out.split())
        p = os.path.join(ROOT, d)
        return sorted(os.listdir(p)) if os.path.isdir(p) else None

    def where(self, path):
        return f"{self.used}:{path}" if self.used and self.used != "worktree" else path


def era_of(v):
    if v is None:
        return None
    if isinstance(v, int):
        return ROMAN.get(v)
    v = str(v)
    return v if v in ("P", "B", "all") or v in ROMAN.values() else None


def era_from_id(i):
    m = re.match(r"(?:era|e)(\d)_", i)
    return ROMAN.get(int(m.group(1))) if m else None


# ---------------------------------------------------------------- readers: one per pipeline list
# Each yields dicts: id, name, era, source, pipeline, cat (proposed category), why (the field that decided it)

def r_props(s):
    d = s.json("tools/pipes/props/props.json")
    if d is None:
        return None
    by_type = {"hearth": "household", "pot": "household", "basket": "household", "quern": "household",
               "water_skin": "household", "hand_axe": "tools", "fire_stones": "tools", "firewood": "small_props",
               "drying_rack": "small_props"}
    return [dict(id=p["id"], name=p["name"], era="I", source=s.where("tools/pipes/props/props.json"),
                 cat=by_type.get(p.get("type"), "small_props"), why=f"props type={p.get('type')}, use={p.get('use')}")
            for p in d["props"]]


def r_household(s):
    d = s.json("tools/pipes/household/household.json")
    if d is None:
        return None
    return [dict(id=i["id"], name=i["name"], era=era_of(i.get("era")), source=s.where("tools/pipes/household/household.json"),
                 cat="household", why=f"household room={i.get('room')}, use={i.get('use')}") for i in d["items"]]


def r_devices(s):
    d = s.json("tools/pipes/devices/devices.json")
    if d is None:
        return None
    mods = {}
    for m in ("recipes_tools", "recipes_electronics", "recipes_era1"):
        t = s._show(f"tools/pipes/devices/{m}.py") or ""
        for f in re.findall(r"^def ([a-z][a-z0-9_]*)", t, re.M):
            mods[f] = m
    # non-electric hand gear that sits in recipes_electronics only to share its metal/plastic helpers
    hand_gear = {"pocket_compass", "tape_measure"}
    out = []
    for i in d["items"]:
        m = mods.get(i["recipe"], "?")
        cat = "tools" if m in ("recipes_tools", "recipes_era1") or i["id"] in hand_gear else "electronics"
        out.append(dict(id=i["id"], name=i["name"], era=era_of(i.get("era")), source=s.where("tools/pipes/devices/devices.json"),
                        cat=cat, why=f"devices recipe in {m}" + (" (no electric parts)" if i["id"] in hand_gear else "")))
    return out


def r_specdir(s, d, cat_fn, pipe):
    names = s.ls(d)
    if names is None:
        return None
    out = []
    for n in names:
        if not n.endswith(".json"):
            continue
        j = s.json(f"{d}/{n}") or {}
        c, why = cat_fn(j)
        out.append(dict(id=j.get("id", n[:-5]), name=j.get("name") or j.get("need") or n[:-5],
                        era=era_of(j.get("era")) or era_from_id(j.get("id", n)), source=s.where(f"{d}/{n}"),
                        cat=c, why=why))
    return out


def vehicle_cat(j):
    k = (j.get("engine") or {}).get("kind")
    return {"boat": "vehicles_water", "aircraft": "vehicles_air"}.get(k, "vehicles_land"), f"vehicles engine.kind={k}"


def works_cat(j):
    k = (j.get("fit") or {}).get("kind")
    return ("infrastructure" if k == "infrastructure" else "industry"), f"works fit.kind={k}, item_type={(j.get('fit') or {}).get('item_type')}"


def space_cat(j):
    return "vehicles_space", f"space fit.item_type={(j.get('fit') or {}).get('item_type')}"


def r_vehicles(s):
    return r_specdir(s, "tools/pipes/vehicles/specs", vehicle_cat, "vehicles")


def r_invent(s):
    return r_specdir(s, "tools/pipes/invent/specs", lambda j: ("inventions_open", f"invent need={j.get('need')}"), "invent")


def r_highward(s):
    out = r_specdir(s, "tools/pipes/highward/specs",
                    lambda j: ("highward", f"highward fit.item_type={(j.get('fit') or {}).get('item_type')}"), "highward")
    for e in out or []:
        e["era"] = e["era"] or "P"
    return out


def r_works(s):
    return r_specdir(s, "tools/pipes/works/specs", works_cat, "works")


def r_space(s):
    out = r_specdir(s, "tools/pipes/space/specs", space_cat, "space")
    if out is None:
        return None
    b = s.json("tools/pipes/space/bodies.json") or {"bodies": {}}
    for k, v in b["bodies"].items():
        out.append(dict(id=k, name=k.replace("_", " "), era=era_of(v.get("era")) or "B", source=s.where("tools/pipes/space/bodies.json"),
                        cat="space_objects", why=f"space body kind={v.get('kind')}"))
    g = s.json("tools/pipes/space/giants.json") or {"bodies": {}}
    for k in g["bodies"]:
        out.append(dict(id=k, name=k.replace("_", " "), era="B", source=s.where("tools/pipes/space/giants.json"),
                        cat="space_objects", why="space giants.json gas giant"))
    if s._show("tools/pipes/space/stars.py"):
        out.append(dict(id="veyra_stars", name="starfield and galaxy band", era="I", source=s.where("tools/pipes/space/stars.py"),
                        cat="space_objects", why="space stars.py writes the game sky's star map"))
    return out


def r_minds(s):
    out = r_specdir(s, "tools/pipes/minds/designs",
                    lambda j: ("minds_networks", f"minds nets={[n.get('kind') for n in j.get('nets', [])]}"), "minds")
    if out is None:
        return None
    for e in out:
        e["name"] = e["id"].split("_", 1)[-1].replace("_", " ") if e["name"].startswith("(") else e["name"]
    day = s.ls("tools/pipes/minds/designs/engine_day60") or []
    for n in day:
        if n.endswith(".json"):
            j = s.json(f"tools/pipes/minds/designs/engine_day60/{n}") or {}
            out.append(dict(id=j.get("id", n[:-5]), name=f"{j.get('name')} ({j.get('for')})", era=era_of(j.get("era")),
                            source=s.where(f"tools/pipes/minds/designs/engine_day60/{n}"), cat="inventions_open",
                            why=f"World Clock open invention (type={j.get('type')}, for={j.get('for')}), built by minds"))
    d = s.json("tools/pipes/minds/dimensions.json") or {"dimensions": []}
    for x in d["dimensions"]:
        out.append(dict(id=x["id"], name=x["id"].replace("_", " "), era="B", source=s.where("tools/pipes/minds/dimensions.json"),
                        cat="dimensions", why="minds dimensions.json"))
    return out


def r_buildings(s):
    out = []
    names = s.ls("tools/pipes/buildings")
    if names is None:
        return None
    era1 = {"hut.py": ("roundhouse", "roundhouse"), "longhouse.py": ("longhouse", "longhouse"), "tent.py": ("hide_tent", "hide tent")}
    for f, (i, n) in era1.items():
        if f in names:
            out.append(dict(id=i, name=n, era="I", source=s.where(f"tools/pipes/buildings/{f}"), cat="buildings",
                            why=f"buildings/{f} builder"))
    d = s.json("tools/pipes/buildings/buildings.json") or {"buildings": []}
    for b in d["buildings"]:
        era = era_of(b.get("era"))
        cat = "highward" if b.get("kit") == "highward" or "highward" in b["id"] else "buildings"
        out.append(dict(id=b["id"], name=b.get("name") or b["id"].split("_", 1)[1].replace("_", " "), era=era,
                        source=s.where("tools/pipes/buildings/buildings.json"), cat=cat, why=f"buildings.json kit={b.get('kit')}"))
    return out


def r_effects(s):
    d = s.json("tools/pipes/effects/effects.json")
    if d is None:
        return None
    return [dict(id=e["id"], name=e["id"].replace("_", " "), era=era_of(e.get("era")), source=s.where("tools/pipes/effects/effects.json"),
                 cat="effects", why=f"effects kind={e.get('kind')}, catalog='{e.get('catalog')}'", fills_hint=e.get("catalog"))
            for e in d["effects"]] + [dict(id=e["id"], name=e["id"].replace("_", " "), era="P", source=s.where("tools/pipes/effects/effects.json"),
                                           cat="effects", why="effects look_footage (Freeze/Rewind/Echo looks)") for e in d.get("look_footage", [])]


def r_sound(s):
    d = s.json("tools/pipes/sound/cues.json")
    if d is None:
        return None
    out = []
    for c in d["cues"]:
        hint = next((x.split(":", 1)[1].strip() for x in c.get("items", []) if x.startswith("audio:")), None)
        out.append(dict(id=c["id"], name=c["id"].replace("_", " "), era=era_of(c.get("era")), source=s.where("tools/pipes/sound/cues.json"),
                        cat="audio", why=f"sound cue kind={c.get('kind')}, source={c.get('source')}", fills_hint=hint))
    return out


def r_nature(s):
    d = s.json("tools/pipes/nature/species.json")
    if d is None:
        return None
    out = []
    for k, cat in (("plants", "plants"), ("animals", "animals")):
        for x in d.get(k, []):
            out.append(dict(id=x["id"], name=x["name"], era="I", source=s.where("tools/pipes/nature/species.json"),
                            cat=cat, why=f"nature {k}, type={x.get('type')}"))
    return out


def r_wear(s):
    d = s.json("tools/pipes/wear/wear.json")
    if d is None:
        return None
    return [dict(id=i["id"], name=i["name"], era=era_of(i.get("era")), source=s.where("tools/pipes/wear/wear.json"),
                 cat="clothing", why=f"wear type={i.get('type')}, slot={i.get('slot')}") for i in d["items"]]


def r_people(s):
    d = s.json("tools/pipes/people/people.json")
    if d is None:
        return None
    return [dict(id=p["id"], name=p["name"], era=("P" if p["id"] == "walker" else "I"), source=s.where("tools/pipes/people/people.json"),
                 cat="people", why="people.json test character (also humans/hybrid/cast.json)") for p in d["props"]]


def r_motion(s):
    d = s.json("tools/pipes/humans/motion/library.json")
    if d is None:
        return None
    return [dict(id=k, name=k.replace("_", " ").lower(), era="I", source=s.where("tools/pipes/humans/motion/library.json"),
                 cat="motion", why="humans motion library clip (CMU capture)") for k in d["clips"]]


def r_scatter(s):
    out = []
    for f in ("assets.json", "assets_trees.json"):
        d = s.json(f"tools/pipes/scatter/{f}")
        if d is None:
            return None
        for a in d["assets"]:
            k = a.get("kind")
            cat = "ground_biomes" if k == "stones" else "plants"
            out.append(dict(id=a["id"], name=a["id"].replace("_", " "), era="I", source=s.where(f"tools/pipes/scatter/{f}"),
                            cat=cat, why=f"scatter kind={k}"))
    return out


def r_materials(s):
    out, seen = [], set()
    for f in ("era1.json", "craft2k.json"):
        d = s.json(f"tools/pipes/materials/{f}")
        if d is None:
            return None
        for m in d["materials"]:
            if m["id"] in seen:
                continue
            seen.add(m["id"])
            out.append(dict(id=m["id"], name=m["id"].replace("_", " "), era="I", source=s.where(f"tools/pipes/materials/{f}"),
                            cat="materials", why=f"materials/{f} use='{m.get('use')}'"))
    return out


def r_sky(s):
    d = s.json("tools/pipes/sky/day.json")
    if d is None:
        return None
    return [dict(id="sky_" + k["time"], name=k["time"].replace("_", " ") + " sky", era="I", source=s.where("tools/pipes/sky/day.json"),
                 cat="sky_weather", why="sky day.json time of day") for k in d["skies"]]


# (pipeline name, owner key, reader). The owner's branch in catalog.json is where the list is read.
PIPES = [
    ("props", "assets", r_props), ("scatter", "assets", r_scatter), ("materials", "assets", r_materials), ("sky", "assets", r_sky),
    ("household", "household", r_household), ("devices", "electronics_tools", r_devices),
    ("vehicles", "build", r_vehicles), ("invent", "build", r_invent), ("highward", "highward", r_highward),
    ("works", "works", r_works), ("space", "space", r_space), ("minds", "minds", r_minds), ("buildings", "buildings", r_buildings),
    ("effects", "effects", r_effects), ("sound", "sound", r_sound), ("nature", "animals_plants", r_nature),
    ("wear", "clothing", r_wear), ("people", "people", r_people), ("motion", "people", r_motion),
]


# ---------------------------------------------------------------- shipped files under public/
FILE_RULES = [  # (regex on path under public/, category, owner, why)
    (r"models/gen/(hearth_ring|clay_pot|reed_basket|quern|water_skin)\.glb", "household", "assets", "props pipeline output (models/gen/CREDITS.txt)"),
    (r"models/gen/(hand_axe|fire_stones)\.glb", "tools", "assets", "props pipeline output (models/gen/CREDITS.txt)"),
    (r"models/gen/(firewood|drying_rack)\.glb", "small_props", "assets", "props pipeline output (models/gen/CREDITS.txt)"),
    (r"models/gen/sledge\.glb", "vehicles_land", "build", "vehicles pipeline output (props.json moved.sledge)"),
    (r"models/gen/(hide_tent|longhouse)\.glb", "buildings", "buildings", "buildings pipeline output (props.json moved)"),
    (r"models/people/motion\.glb", "motion", "people", "Quaternius motion library (models/CREDITS.txt); people/rig.py"),
    (r"models/people/[a-z]+\.glb", "people", "people", "game cast body (src/cast.ts); people pipeline"),
    (r"models/people_(man|woman|elder)\.glb", "people", "people", "tools/art/people.py (pre-pipeline); only preloaded in src/main.ts"),
    (r"models/diver\.glb", "people", "people", "tools/art/diver.py storm diver (src/props.ts), pre-pipeline"),
    (r"models/lifeboat\.glb", "vehicles_water", "build", "tools/art/lifeboat.py (src/props.ts), pre-pipeline"),
    (r"models/camp\.glb", "buildings", "buildings", "tools/art/camp.py Year 0 hide hut + hearth + rack kit (src/valley.ts), pre-pipeline"),
    (r"models/trees\.glb", "plants", "animals_plants", "tools/art/trees.py conifers (src/terrain.ts), pre-pipeline"),
    (r"models/scan/(boulder_b|cliff)\.glb", "terrain", "assets", "Poly Haven scan via tools/art/scans.py (src/scans.ts)"),
    (r"models/scan/(trunk|fern)\.glb", "plants", "assets", "Poly Haven scan via tools/art/scans.py (src/scans.ts)"),
    (r"models/(scatter|trees)/.+_delight\.json", "plants", "assets", "qa/delight.py settings for a scatter model"),
    (r"models/(scatter|trees)/(stone_01|rock_moss_set_0\d)\.glb", "ground_biomes", "assets", "scatter pipeline cover (scatter/assets.json kind=stones)"),
    (r"models/(scatter|trees)/.+\.glb", "plants", "assets", "scatter pipeline cover (scatter/assets*.json)"),
    (r"models/scatter/.+\.(json|png)", "ground_biomes", "assets", "scatter rules / splat for era1_camp"),
    (r"sky/.+", "sky_weather", "assets", "sky pipeline output (sky.json day cycle)"),
    (r"tex/planet/.+", "planet_globe", "assets", "planet pipeline output (public/tex/planet)"),
    (r"tex/pbr/ref/.+\.png", "materials", "assets", "Poly Haven thumbnail saved by materials/fetch.py for materials/qa.sh; the game never loads it"),
    (r"tex/.+", "materials", "assets", "materials pipeline output (Poly Haven scans, tex/CREDITS.txt)"),
]
NOT_ASSETS = [  # files under public/ that are not game assets
    (r"(\.nojekyll|CNAME|icon-\d+\.png|manifest\.webmanifest|og\.jpg|title\.webp)", "site files"),
    (r".*CREDITS\.txt", "licence credits"),
    (r"world/.+\.json", "World Clock state (data, not an asset)"),
]


def file_entries(ref):
    out = git("ls-tree", "-r", "--name-only", ref, "public") if ref else None
    if out is None:
        out = "\n".join(os.path.relpath(os.path.join(d, f), ROOT) for d, _, fs in os.walk(os.path.join(ROOT, "public")) for f in fs)
    groups = {}
    for p in sorted(out.split()):
        rel = p[len("public/"):]
        if any(re.fullmatch(rx, rel) for rx, _ in NOT_ASSETS):
            continue
        # group a texture set or a sky time under one asset
        m = re.fullmatch(r"(tex/pbr/|tex/)([a-z0-9_]+?)_(d|n|arm)(_scan)?\.webp", rel)
        m2 = re.fullmatch(r"sky/(?:env|sky)_([a-z_]+)\.(hdr|webp)", rel)
        key = (m.group(1) + m.group(2)) if m else ("sky/" + m2.group(1)) if m2 else "tex/planet" if rel.startswith("tex/planet/") else rel
        groups.setdefault(key, []).append(p)
    ents = []
    for key, files in groups.items():
        rule = next(((c, o, w) for rx, c, o, w in FILE_RULES if any(re.fullmatch(rx, f[len("public/"):]) for f in files)), None)
        c, o, w = rule or (None, None, "no rule")
        ents.append(dict(id="public/" + key, name=os.path.basename(key), files=files, cat=c, owner=o, why=w))
    return ents


# ---------------------------------------------------------------- register
def load_cat():
    return json.load(open(os.path.join(HERE, "catalog.json")))


def inventory(cat):
    items, unread = [], []
    for pipe, owner, fn in PIPES:
        if owner not in cat["owners"]:
            unread.append(f"{pipe}: owner {owner} not in catalog owners")
            continue
        got = fn(Src(cat, owner))
        if got is None:
            unread.append(f"{pipe}: list not found on {cat['owners'][owner].get('branch')!r} or the working tree")
            continue
        for g in got:
            g["key"] = f"{pipe}/{g['id']}"
            g["pipeline"], g["owner"] = pipe, owner
            items.append(g)
    return items, unread


def load_reg():
    p = os.path.join(HERE, "assets.json")
    return json.load(open(p)) if os.path.exists(p) else {"assets": [], "files": []}


def check(cat, reg, fresh, files):
    errs, warn = [], []
    cats = {c["id"]: c for c in cat["categories"]}
    for e in reg["assets"] + reg["files"]:
        k = e.get("key") or e.get("id")
        if e.get("category") not in cats:
            errs.append(f"{k}: unknown category {e.get('category')}")
            continue
        if e.get("owner") not in cat["owners"]:
            errs.append(f"{k}: unknown owner {e.get('owner')}")
        f = e.get("fills")
        if f is not None:
            c = cats[e["category"]]
            eras = [era for era, v in c["items"].items() if f in v]
            if not eras:
                errs.append(f"{k}: fills '{f}' is not an item line of {e['category']}")
            elif e.get("era") not in eras + [None, "all"]:
                warn.append(f"{k}: its maker says era {e['era']}, but '{f}' is listed under era {', '.join(eras)}")
        if e.get("review"):
            warn.append(f"{k}: proposed by rule, not yet confirmed")
    keys = {e["key"]: e for e in reg["assets"]}
    for g in fresh:
        if g["key"] not in keys:
            warn.append(f"new asset not in assets.json: {g['key']} ({g['name']}) from {g['source']}")
        elif keys[g["key"]]["owner"] != g["owner"]:
            errs.append(f"{g['key']}: owner {keys[g['key']]['owner']} but made by {g['pipeline']} ({g['owner']})")
    fk = {g["key"] for g in fresh}
    read_pipes = {g["pipeline"] for g in fresh}
    for k, e in keys.items():
        if k not in fk and e["pipeline"] in read_pipes:
            warn.append(f"listed asset no longer in its pipeline: {k} ({e.get('source')})")
    fids = {e["id"] for e in reg["files"]}
    for f in files:
        if f["id"] not in fids:
            warn.append(f"shipped file not in assets.json: {f['id']}")
    for e in reg["files"]:
        if e["id"] not in {f["id"] for f in files}:
            warn.append(f"listed file not shipped on this branch: {e['id']}")
    return errs, warn


def entry(g, review=False):
    e = {k: g.get(k) for k in ("key", "id", "name", "pipeline", "owner", "era", "source")}
    e.update(category=g["cat"], fills=None, why=g["why"])
    if review:
        e["review"] = True
    return e


def main(a):
    cat = load_cat()
    reg = load_reg()
    fresh, unread = inventory(cat)
    files = file_entries(None if "--worktree" in a else "HEAD")
    for u in unread:
        print("UNREAD", u)
    if "--gaps" in a:
        filled = {(e["category"], e["fills"]) for e in reg["assets"] + reg["files"] if e.get("fills")}
        for c in cat["categories"]:
            for era, lines in c["items"].items():
                for l in lines:
                    if (c["id"], l) not in filled:
                        print(f"{c['id']:<16} {era:<5} {l}")
        return 0
    if "--by-owner" in a:
        n = {}
        for e in reg["assets"] + reg["files"]:
            n[(e["owner"], e["category"])] = n.get((e["owner"], e["category"]), 0) + 1
        for (o, c), k in sorted(n.items()):
            print(f"{o:<18} {c:<16} {k}")
        return 0
    if "--new" in a or "--add" in a:
        keys = {e["key"] for e in reg["assets"]}
        new = [g for g in fresh if g["key"] not in keys]
        fids = {e["id"] for e in reg["files"]}
        newf = [f for f in files if f["id"] not in fids]
        for g in new:
            print(f"NEW {g['key']:<40} -> {g['cat']:<16} ({g['why']})")
        for f in newf:
            print(f"NEW {f['id']:<40} -> {f['cat']} ({f['why']})")
        if "--add" in a:
            reg["assets"] += [entry(g, review=True) for g in new]
            reg["files"] += [dict(id=f["id"], files=f["files"], category=f["cat"], owner=f["owner"], fills=None, why=f["why"], review=True)
                             for f in newf]
            json.dump(reg, open(os.path.join(HERE, "assets.json"), "w"), indent=1, ensure_ascii=False)
            open(os.path.join(HERE, "assets.json"), "a").write("\n")
        return 0
    errs, warn = check(cat, reg, fresh, files)
    for w in warn:
        print("WARN", w)
    for e in errs:
        print("ERROR", e)
    print(f"{len(reg['assets'])} pipeline assets, {len(reg['files'])} shipped files; {len(errs)} errors, {len(warn)} warnings")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
