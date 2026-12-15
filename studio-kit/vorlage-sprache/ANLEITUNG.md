# MorningShow2Grow Sprach- und Bild-Clips (ohne Gesicht)

Look von Leo abgenommen am 15.12.2026 (Standbilder in `entwurf/`). Gleiches Design wie die Face-Vorlage:
Rahmen, Bug, Ticker, Wortmarke, Löwen-Abspann. Name immer "MorningShow2Grow".

## Zwei Arten (Leo: je ca. 2 pro Tag)
1. **Mit Stimme**: Leos Audiodatei (Dashboard-Feld `rawAudio`, Upload-Knopf baut die Redaktion). Musik leise darunter (Ducking).
2. **Nur Bild/Text**: keine Stimme, Musik vorne, Text trägt die Geschichte (Untertitel aus `say`).

## Ablauf
1. Dashboard-Item lesen (`core`, `visuals`, `script`, `hook`, `fact`). Inhalte nie ändern.
2. Bilder: nur sicher freie Fotos (PD, CC0, CC BY, CC BY-SA; NICHT nur-US-gemeinfrei, kein NC/ND).
   Personen: `python3 /mnt/project-files/portraits/portrait_fetch.py "Name"`. **Leo-Regel: kein sicher freies Foto -> kein Foto, nur Karten.**
3. Mit Stimme: `python3 transcribe.py <audio> > subs.json` (Whisper, ~15 s), Text gegen das Skript prüfen und
   Hörfehler korrigieren (Zeiten lassen). Szenen mit `"at"` (Startsekunde) auf die Satzanfänge legen, alle 3-5 s ein Wechsel.
4. `spec.json` schreiben (Beispiele: `pauli.json` = mit Stimme, `disney.json` = nur Bild/Text; Felder in `sprach_clip.py` oben).
   - `hook` (erste 2-4 s, 3 kurze Zeilen, `hi` = grün hinterlegte Zeile), `photo`, `line` (Textzeile auf Grün),
     `stat` (große Zahl + Zeile + kleine Quelle), `core` (Kernsatz am Schluss, hell).
   - Nur Bild/Text: `say` ergänzt die Karte, wiederholt sie nicht.
   - Bildnachweis `credit` bei jedem Foto (Pflicht bei CC BY/BY-SA, auch in der Caption).
5. `python3 /mnt/project-files/vorlage-sprache/sprach_clip.py spec.json out.mp4` (~1,5 min für 50 s). Max 90 s inkl. Abspann.
6. Kontaktbogen prüfen (Stills alle paar Sekunden), dann Ablage wie in `automatik/abholung.md`.

Dateien: `sprach_clip.py` (Ablauf), `render.py` (Bild, Bewegung, Untertitel), `clip_gfx.py` (Grafiken),
`clip_audio.py` (rechtefreie Musik + Whoosh, synthetisch), `transcribe.py` (Untertitel). Nutzt `vorlage-face/news_gfx.py`,
`intro_gfx4.py`, `intro_audio6.py`.
