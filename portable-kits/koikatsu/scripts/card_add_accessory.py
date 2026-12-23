"""Copy a KK card and put a sideloader accessory into one slot of one outfit (with its UAR resolver entry).

usage: python card_add_accessory.py <in.png> <out.png> <guid> <list id> <category> <parentKey> <outfit> <slot> [name]
Example: ... Karin_ccd2.png wc_liltest.png ccd775.kk.wc_liltest 1 122 a_n_headtop 0 4
"""
import copy
import sys

import msgpack
from kkloader import KoikatuCharaData


def main():
    src, dst, guid, lid, cat, parent, outfit, slot = sys.argv[1:9]
    name = sys.argv[9] if len(sys.argv) > 9 else guid
    lid, cat, outfit, slot = int(lid), int(cat), int(outfit), int(slot)
    c = KoikatuCharaData.load(src)
    parts = c["Coordinate"].data[outfit]["accessory"]["parts"]
    tmpl = next((p for p in parts if p["type"] != 120), parts[slot])
    p = copy.deepcopy(tmpl)
    p.update(type=cat, id=lid, parentKey=parent, hideCategory=0, noShake=False, ExtendedSaveData=None)
    p["addMove"][2] = [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [1.0, 1.0, 1.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [1.0, 1.0, 1.0]]
    p["color"] = [[1.0, 1.0, 1.0, 1.0] for _ in p["color"]]
    parts[slot] = p
    uar = c["KKEx"].data["com.bepis.sideloader.universalautoresolver"]
    prop = f"outfit{outfit}.accessory{slot}.ChaFileAccessory.PartsInfo.id"
    info = [b for b in uar[1]["info"] if msgpack.unpackb(b, raw=False, strict_map_key=False).get("Property") != prop]
    info.append(msgpack.packb({"ModID": guid, "Slot": lid, "LocalSlot": lid, "Property": prop, "CategoryNo": cat,
                               "Author": "ccd775", "Website": "", "Name": name}))
    uar[1]["info"] = info
    c.save(dst)
    print("wrote", dst, prop, "->", guid, lid)


if __name__ == "__main__":
    main()
