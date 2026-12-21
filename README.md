# wildmuc.de

Statische Website für WILDMUC: Postkarten und Poster im Linolschnitt-Look.

## Aufbau

- `site/` enthält die fertige Website. `site/index.html` ist die Startseite.
- `site/motifs/` sind die Postkarten-Motive, `site/posters/` die Poster-Fassungen, `site/originals/` die verschwommenen Hintergrundfotos, `site/fonts/` die Schriften.
- `.github/workflows/deploy.yml` überträgt `site/` bei jedem Push auf `main` per rsync auf den Server.

## Auslieferung

Der Ablauf braucht drei Secrets unter Settings → Secrets and variables → Actions:

| Secret | Inhalt |
|---|---|
| `SSH_HOST` | IP-Adresse oder Hostname des Servers |
| `SSH_USER` | Benutzername auf dem Server |
| `SSH_KEY` | privater SSH-Schlüssel, dessen öffentlicher Teil auf dem Server hinterlegt ist |

Solange eines davon fehlt, überspringt der Ablauf die Übertragung.

Der Schlüssel ist auf dem Server in `authorized_keys` per `rrsync` auf `/var/www/wildmuc.de` beschränkt. Er kann nur Dateien in diesen Ordner übertragen und keine Befehle ausführen. Das Ziel im Ablauf ist deshalb relativ (`./`).

Achtung: Die Übertragung löscht im Zielordner alles, was nicht in `site/` liegt.

## Lokal ansehen

```bash
python3 -m http.server 8000 --directory site
```

Dann http://localhost:8000 öffnen. Ein Doppelklick auf `index.html` reicht nicht, weil die Seite ihre Motive nachlädt.

## Motivbilder

Die Seite zeigt die Motive als vorab gerechnete Bilder aus `site/img/`, nicht mehr als
gefilterte Zeichnungen (iPhones ließen sonst einzelne Motive leer). Nach jeder Änderung
an `site/motifs/` oder `site/posters/` die Bilder neu erzeugen und mit einchecken:

    python3 tools/render-images.py            # alle
    python3 tools/render-images.py campfire   # nur ein Motiv

## Eigene Motive (Werkstatt)

Neue Motive aus Kundenfotos zeichnet Claude im Desktop im Format von `site/posters/*.html`. Daraus die Druckdateien:

    python3 tools/render-print.py motiv.html "WILDMUC Titel" out/   # PNG 2700 x 3600 und PDF 30 x 40 cm

Unter `wildmuc.de/werkstatt/` (intern, nicht verlinkt, noindex) das PNG hochladen: Wandvorschau als JPG für die Kundin und PDF für Gelato.
