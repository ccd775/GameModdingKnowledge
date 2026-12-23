import sys, json
from kkloader import KoikatuCharaData
c = KoikatuCharaData.load(sys.argv[1])
print("blocks:", list(c.blockdata))
cu = c["Custom"].data
p = c["Parameter"].data
print("name:", p.get("lastname"), p.get("firstname"), "nick:", p.get("nickname"))
face, body, hair = cu["face"], cu["body"], cu["hair"]
print("headId:", face.get("headId"), "skinId(face):", face.get("skinId"), "detailId:", face.get("detailId"))
print("eyebrowId:", face.get("eyebrowId"), "noseId:", face.get("noseId"))
print("pupil:", [ (x.get("id"), x.get("gradMaskId")) for x in face.get("pupil", []) ])
print("hair parts:", [ (h.get("id")) for h in hair.get("parts", []) ])
print("body skinId:", body.get("skinId"), "detailId:", body.get("detailId"), "sunburn:", body.get("sunburnId"))
print("height/bust shapeValueBody[:6]:", [round(v,3) for v in body["shapeValueBody"][:6]])
co = c["Coordinate"].data
print("coordinates:", len(co))
for i, cd in enumerate(co[:2]):
    cl = cd["clothes"]["parts"]
    print(f" coord{i} clothes ids:", [x["id"] for x in cl])
    acc = cd["accessory"]["parts"]
    print(f" coord{i} acc:", [(a["type"], a["id"], a.get("parentKey")) for a in acc if a["type"] != 120])
if "KKEx" in c.blockdata:
    kk = c["KKEx"].data
    print("KKEx plugins:", sorted(kk.keys()))
    for k, v in kk.items():
        if "sideloader" in k.lower() or "UAR" in k:
            print(" ", k, str(v)[:1500])
