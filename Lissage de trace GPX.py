import xml.etree.ElementTree as ET

NS = "http://www.topografix.com/GPX/1/1"
ET.register_namespace("", NS)

tree = ET.parse("trace_originale.gpx")
root = tree.getroot()
trkseg = root.find(f".//{{{NS}}}trkseg")
pts = list(trkseg.findall(f"{{{NS}}}trkpt"))

# 1. Garder jusqu'à l'altitude max (montée / aller)
eles = [float(p.find(f"{{{NS}}}ele").text) for p in pts]
max_idx = eles.index(max(eles))
uphill_pts = pts[: max_idx + 1]

# 2. Lisser lat, lon, ele (fenêtre impaire)
win = 5
half = win // 2
coords = [
    (
        float(p.attrib["lat"]),
        float(p.attrib["lon"]),
        float(p.find(f"{{{NS}}}ele").text),
    )
    for p in uphill_pts
]

for i, p in enumerate(uphill_pts):
    s = max(0, i - half)
    e = min(len(coords), i + half + 1)
    chunk = coords[s:e]
    lat_avg = sum(c[0] for c in chunk) / len(chunk)
    lon_avg = sum(c[1] for c in chunk) / len(chunk)
    ele_avg = sum(c[2] for c in chunk) / len(chunk)
    p.attrib["lat"] = f"{lat_avg:.6f}"
    p.attrib["lon"] = f"{lon_avg:.6f}"
    p.find(f"{{{NS}}}ele").text = f"{ele_avg:.1f}"

# 3. Remplacer les points du segment
for p in pts:
    trkseg.remove(p)
for p in uphill_pts:
    trkseg.append(p)

tree.write("montee_lissee.gpx", encoding="utf-8", xml_declaration=True)
