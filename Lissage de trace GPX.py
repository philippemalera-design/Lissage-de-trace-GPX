import argparse
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def register_namespaces(xml_path: Path) -> None:
    """Enregistre tous les namespaces du document source pour les préserver à l'écriture."""
    seen: set[str] = set()
    for _, elem in ET.iterparse(xml_path, events=["start-ns"]):
        prefix, uri = elem
        if prefix not in seen:
            try:
                ET.register_namespace(prefix, uri)
            except ValueError:
                # Garmin Connect utilise des préfixes de type ns2/ns3 interdits par register_namespace
                ET._namespace_map[uri] = prefix
            seen.add(prefix)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distance 2D en mètres entre deux coordonnées GPS (formule de Haversine)."""
    r = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def compute_stats(coords: list[tuple[float, float, float]]) -> tuple[float, float]:
    """Retourne (distance_km, d_plus_m) pour une liste de triplets (lat, lon, ele)."""
    dist_m = 0.0
    d_plus = 0.0
    for (lat1, lon1, ele1), (lat2, lon2, ele2) in zip(coords, coords[1:]):
        dist_m += haversine_m(lat1, lon1, lat2, lon2)
        if ele2 > ele1:
            d_plus += ele2 - ele1
    return dist_m / 1000.0, d_plus


def smooth_coords(
    coords: list[tuple[float, float, float]], win: int
) -> list[tuple[float, float, float]]:
    """Applique un lissage par moyenne glissante de fenêtre impaire."""
    half = win // 2
    n = len(coords)
    smoothed: list[tuple[float, float, float]] = []
    for i in range(n):
        s = max(0, i - half)
        e = min(n, i + half + 1)
        chunk = coords[s:e]
        k = len(chunk)
        smoothed.append(
            (
                sum(c[0] for c in chunk) / k,
                sum(c[1] for c in chunk) / k,
                sum(c[2] for c in chunk) / k,
            )
        )
    return smoothed


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Lisse une trace GPX (et conserve la montée par défaut)."
    )
    parser.add_argument(
        "input",
        nargs="?",
        default="trace_originale.gpx",
        help="Fichier GPX d'entrée (défaut : trace_originale.gpx).",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="Fichier GPX de sortie (défaut : <entrée>_lissee.gpx).",
    )
    parser.add_argument(
        "-w",
        "--win",
        type=int,
        default=5,
        help="Taille de la fenêtre de moyenne glissante, entier impair >= 1 (défaut : 5).",
    )
    parser.add_argument(
        "--complet",
        action="store_true",
        help="Conserver toute la trace au lieu de couper au sommet (altitude max).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.win < 1 or args.win % 2 == 0:
        print(
            f"Erreur : la fenêtre (--win) doit être un entier impair >= 1 (reçu : {args.win}).",
            file=sys.stderr,
        )
        return 1

    input_path = Path(args.input)
    if not input_path.is_file():
        print(f"Erreur : fichier introuvable : {input_path}", file=sys.stderr)
        return 1

    output_path = (
        Path(args.output)
        if args.output is not None
        else input_path.with_name(f"{input_path.stem}_lissee.gpx")
    )

    register_namespaces(input_path)
    tree = ET.parse(input_path)
    root = tree.getroot()

    ns = root.tag[1:].split("}", 1)[0] if root.tag.startswith("{") else ""

    def tag(name: str) -> str:
        return f"{{{ns}}}{name}" if ns else name

    trkseg = root.find(f".//{tag('trkseg')}")
    if trkseg is None:
        print("Erreur : aucun élément <trkseg> trouvé dans le fichier GPX.", file=sys.stderr)
        return 1

    pts = list(trkseg.findall(tag("trkpt")))
    if not pts:
        print("Erreur : aucun point <trkpt> trouvé dans le segment.", file=sys.stderr)
        return 1

    eles: list[float] = []
    for i, p in enumerate(pts):
        ele_el = p.find(tag("ele"))
        if ele_el is None or ele_el.text is None:
            print(
                f"Erreur : le point <trkpt> #{i + 1} ne contient pas de balise <ele>.",
                file=sys.stderr,
            )
            return 1
        eles.append(float(ele_el.text))

    # 1. Garder jusqu'à l'altitude max (montée / aller) sauf si --complet
    if args.complet:
        selected_pts = pts
        selected_eles = eles
    else:
        max_idx = eles.index(max(eles))
        selected_pts = pts[: max_idx + 1]
        selected_eles = eles[: max_idx + 1]

    coords = [
        (float(p.attrib["lat"]), float(p.attrib["lon"]), ele)
        for p, ele in zip(selected_pts, selected_eles)
    ]

    dist_before_km, dplus_before_m = compute_stats(coords)

    # 2. Lisser lat, lon, ele (fenêtre impaire)
    smoothed = smooth_coords(coords, args.win)
    dist_after_km, dplus_after_m = compute_stats(smoothed)

    for p, (lat_avg, lon_avg, ele_avg) in zip(selected_pts, smoothed):
        p.attrib["lat"] = f"{lat_avg:.6f}"
        p.attrib["lon"] = f"{lon_avg:.6f}"
        p.find(tag("ele")).text = f"{ele_avg:.1f}"

    # 3. Remplacer les points du segment (les balises <time> et <extensions> sont préservées)
    for p in pts:
        trkseg.remove(p)
    for p in selected_pts:
        trkseg.append(p)

    tree.write(output_path, encoding="utf-8", xml_declaration=True)

    mode = "trace complète" if args.complet else "montée jusqu'au sommet"
    min_ele = min(selected_eles)
    max_ele = max(selected_eles)
    print(f"Entrée          : {input_path}")
    print(f"Sortie          : {output_path}")
    print(f"Mode            : {mode}")
    print(f"Fenêtre         : {args.win} points")
    print(f"Points          : {len(pts)} -> {len(selected_pts)}")
    print(f"Altitude        : min {min_ele:.1f} m / max {max_ele:.1f} m")
    print(f"Distance 2D     : {dist_before_km:.2f} km -> {dist_after_km:.2f} km")
    print(f"Dénivelé D+     : {dplus_before_m:.0f} m -> {dplus_after_m:.0f} m")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
