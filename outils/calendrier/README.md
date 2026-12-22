# Générateur du calendrier

`cal/p1.json` à `p3.json` contiennent le planning jour par jour (une entrée par date). Pour régénérer `calendrier.md` et `calendrier.ics` après une modification :

```bash
python outils/calendrier/build_calendar.py .
```

Le script vérifie qu'il n'y a ni trou ni doublon de date et que chaque lien pointe vers un fichier existant.
