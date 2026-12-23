"""Pack a KK zipmod from built asset bundles + list CSVs (stored, not deflated: bundles are already LZ4).

usage: python pack_zipmod.py <out.zipmod> <manifest.xml> <bundle root (contains chara/...)> <list csv>...
Bundles (and body-mask PNGs) go to abdata/<relative path>, CSVs to abdata/list/characustom/<name>. *.manifest files are skipped.
Prints the SHA256 of the result.
"""
import hashlib
import sys
import zipfile
from pathlib import Path


def main():
    out, manifest, broot, csvs = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4:]
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
        z.write(manifest, "manifest.xml")
        for f in sorted(list(broot.rglob("*.unity3d")) + list(broot.rglob("*.png"))):   # png = KK_ChaAlphaMask masks
            z.write(f, "abdata/" + f.relative_to(broot).as_posix())
        for c in csvs:
            z.write(c, "abdata/list/characustom/" + Path(c).name)
    with zipfile.ZipFile(out) as z:
        for i in z.infolist():
            print(f"  {i.file_size:>10}  {i.filename}")
    print(out, out.stat().st_size, hashlib.sha256(out.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
