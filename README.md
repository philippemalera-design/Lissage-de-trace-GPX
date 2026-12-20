# Lissage de trace GPX

Script Python permettant d'extraire la partie montée d'une trace GPX et d'en lisser les coordonnées GPS et l'altitude.

## Fonctionnement actuel

Le script `Lissage de trace GPX.py` :
1. Lit le premier segment (`trkseg`) du fichier `trace_originale.gpx` (GPX 1.1).
2. Découpe la trace jusqu'au point d'altitude maximale (`ele`) pour ne conserver que la montée.
3. Applique un lissage par moyenne glissante (fenêtre de 5 points) sur `lat`, `lon` et `ele`.
4. Enregistre la trace lissée dans `montee_lissee.gpx`.

## Prérequis

- Python 3 (utilise uniquement la bibliothèque standard `xml.etree.ElementTree`).

## Utilisation

Placez votre fichier `trace_originale.gpx` dans le dossier du projet, puis exécutez :

```bash
python "Lissage de trace GPX.py"
```
