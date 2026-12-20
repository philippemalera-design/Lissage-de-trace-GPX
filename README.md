# Lissage de trace GPX

Script Python permettant d'extraire la partie montée d'une trace GPX (ou la trace complète) et d'en lisser les coordonnées GPS et l'altitude tout en préservant les namespaces et extensions (ex. Garmin Connect).

## Fonctionnement

Le script `Lissage de trace GPX.py` :
1. Enregistre les namespaces XML du fichier source (`gpx`, `ns2`, `ns3`, `xsi`, etc.) afin de les préserver dans le fichier de sortie.
2. Lit le premier segment (`trkseg`) du fichier GPX.
3. Par défaut, découpe la trace jusqu'au point d'altitude maximale (`ele`) pour ne conserver que la montée (sauf avec `--complet`).
4. Applique un lissage par moyenne glissante (fenêtre impaire, 5 points par défaut) sur `lat`, `lon` et `ele`, en conservant `<time>` et `<extensions>`.
5. Enregistre la trace lissée et affiche un résumé statistique avant/après (points, altitude, distance 2D, D+).

## Prérequis

- Python 3 (bibliothèque standard uniquement : `argparse`, `math`, `pathlib`, `sys`, `xml.etree.ElementTree`).

## Utilisation

```bash
python "Lissage de trace GPX.py" <fichier.gpx> [-o sortie.gpx] [-w 5] [--complet]
```

Options :
- `fichier.gpx` : fichier GPX d'entrée (défaut : `trace_originale.gpx`).
- `-o`, `--output` : chemin du fichier de sortie (défaut : `<entrée>_lissee.gpx`).
- `-w`, `--win` : taille de la fenêtre de moyenne glissante, entier impair >= 1 (défaut : `5`).
- `--complet` : conserve toute la trace au lieu de couper au sommet.

Exemples :

```bash
# Lisser la montée avec la fenêtre par défaut (5 points)
python "Lissage de trace GPX.py" "ma_trace.gpx"

# Lisser toute la trace avec une fenêtre de 9 points
python "Lissage de trace GPX.py" "ma_trace.gpx" -o "ma_trace_w9.gpx" -w 9 --complet
```
