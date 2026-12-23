"""KK card editing for our builds.

  base  <in.png> <out.png> [name]
      Keep body/head/face (incl. MaterialEditor face data and the headmod's UAR entry); empty every outfit
      (clothes id 0, accessories none) and drop the outfit UAR entries and the accessory/clothes-state plugins
      (PushUp, AccStateSync, CharacterAccessory, HairAccessoryCustomizer).
  items <base.png> <out.png> <items.json>
      Put our zipmod items into every outfit. items.json:
        {"guid": "...", "author": "ccd775", "name": "...", "firstname": "...",
         "clothes": [{"kind": 0, "id": 1}],                       # kind = ChaFileClothes part index
         "accessories": [{"slot": 0, "category": 122, "id": 1, "parent": "a_n_headside",
                          "move": [[x,y,z],[rx,ry,rz],[sx,sy,sz]]}],
         "hairColor": {"baseColor": [r,g,b,a], "startColor": [...], "endColor": [...], "outlineColor": [...]}}
        hairColor recolours the card's own KK hair (all parts): it sits under our hair accessory and shows
        where the accessory leaves gaps (KK foreheads are taller than the source model's hairline).
"""
import copy
import json
import sys

import msgpack
from kkloader import KoikatuCharaData

UAR = "com.bepis.sideloader.universalautoresolver"
DROP_EXT = ["com.deathweasel.bepinex.pushup", "madevil.kk.ass", "madevil.kk.ca",
            "com.deathweasel.bepinex.hairaccessorycustomizer"]
# ChaFileClothes part index -> (UAR property name, category number)
CLOTHES = [("ClothesTop", 105), ("ClothesBot", 106), ("ClothesBra", 107), ("ClothesShorts", 108),
           ("ClothesGloves", 109), ("ClothesPants", 110), ("ClothesSocks", 111), ("ClothesShoesInner", 112),
           ("ClothesShoesOuter", 112)]
IDENT_MOVE = [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [1.0, 1.0, 1.0]]


def unpack(b):
    return msgpack.unpackb(b, raw=False, strict_map_key=False)


def uar_info(c):
    return c["KKEx"].data[UAR][1]["info"]


def base(src, dst, name=None):
    c = KoikatuCharaData.load(src)
    for co in c["Coordinate"].data:
        for p in co["clothes"]["parts"]:
            p["id"] = 0
            p["ExtendedSaveData"] = None
        for a in co["accessory"]["parts"]:
            a.update(type=120, id=0, parentKey="", hideCategory=0, noShake=False, ExtendedSaveData=None)
            a["addMove"][2] = copy.deepcopy(IDENT_MOVE) + copy.deepcopy(IDENT_MOVE)
        co["clothes"]["ExtendedSaveData"] = None
    kept = [b for b in uar_info(c) if not unpack(b).get("Property", "").startswith("outfit")]
    dropped = len(uar_info(c)) - len(kept)
    c["KKEx"].data[UAR][1]["info"] = kept
    for k in DROP_EXT:
        c["KKEx"].data.pop(k, None)
    if name:
        c["Parameter"].data["firstname"] = name
    c.save(dst)
    print("base:", dst, "UAR kept", [unpack(b)["Property"] for b in kept], "dropped", dropped)


def items(src, dst, spec_path):
    spec = json.load(open(spec_path, encoding="utf-8"))
    guid, author = spec["guid"], spec.get("author", "ccd775")
    c = KoikatuCharaData.load(src)
    info = [b for b in uar_info(c) if not unpack(b).get("Property", "").startswith("outfit")]
    for oi, co in enumerate(c["Coordinate"].data):
        parts = co["clothes"]["parts"]
        for it in spec.get("clothes", []):
            k = it["kind"]
            parts[k]["id"] = it["id"]
            for ci in parts[k]["colorInfo"]:
                ci["baseColor"] = [1.0, 1.0, 1.0, 1.0]
                ci["pattern"] = 0
            prop, cat = CLOTHES[k]
            info.append(msgpack.packb({"ModID": guid, "Slot": it["id"], "LocalSlot": it["id"],
                                       "Property": f"outfit{oi}.ChaFileClothes.{prop}", "CategoryNo": cat,
                                       "Author": author, "Website": "", "Name": spec.get("name", guid)}))
        acc = co["accessory"]["parts"]
        for it in spec.get("accessories", []):
            s = it["slot"]
            p = acc[s]
            mv = it.get("move", IDENT_MOVE)
            p.update(type=it["category"], id=it["id"], parentKey=it["parent"], hideCategory=0, noShake=False,
                     ExtendedSaveData=None)
            p["addMove"][2] = [list(map(float, mv[0])), list(map(float, mv[1])), list(map(float, mv[2]))] \
                + copy.deepcopy(IDENT_MOVE)
            p["color"] = [[1.0, 1.0, 1.0, 1.0] for _ in p["color"]]
            info.append(msgpack.packb({"ModID": guid, "Slot": it["id"], "LocalSlot": it["id"],
                                       "Property": f"outfit{oi}.accessory{s}.ChaFileAccessory.PartsInfo.id",
                                       "CategoryNo": it["category"], "Author": author, "Website": "",
                                       "Name": spec.get("name", guid)}))
    c["KKEx"].data[UAR][1]["info"] = info
    if spec.get("firstname"):
        c["Parameter"].data["firstname"] = spec["firstname"]
    for part in (c["Custom"]["hair"]["parts"] if spec.get("hairColor") else []):
        for k, v in spec["hairColor"].items():
            part[k] = list(v)
    c.save(dst)
    print("items:", dst, len(info), "UAR entries")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "base":
        base(*sys.argv[2:])
    elif cmd == "items":
        items(*sys.argv[2:5])
    else:
        sys.exit(__doc__)
