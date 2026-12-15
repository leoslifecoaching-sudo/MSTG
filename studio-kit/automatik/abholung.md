# MorningShow2Grow: Abholung Dashboard -> Produktion -> Video-Ablage

Läuft 3x täglich (8:27, 12:27, 17:27 Uhr Berlin). Markenname immer "MorningShow2Grow" (Ziffer 2).

## 1. Aufträge finden
- Redaktions-Dashboard: Artifact 623d5d85-2606-47d6-899a-aadb4816e5f4, Collection `items`.
- Abholen: alle Items mit `handoff == "ready"` (und nicht schon `producedAt`).
- Inhalte NIE ändern. Nur Status-Felder schreiben (status 3 = Schnitt, 5 = Geplant), dazu `video`, `videoLabel`, `producedAt`, `handoff: "done"`.
- Nichts abzuholen: still beenden, keine Nachricht an Leo.

## 2. Produzieren
- Face-Video (Feld `rawAsset` gesetzt): Rohvideo per read_asset holen, nach /home/claude/work/ kopieren, dann
  `bash /mnt/project-files/vorlage-face/face_video.sh <in> <out> "<TITEL>" "<Untertitel>" "<Ticker>" auto`
  (Skill morningshow2grow-face-video, Memory /schnitt.md). Ruhigen Start prüfen (Stills bei 0,5/1/2 s), kein Hinsetzen/Poltern.
- Sprach-/Bild-Clip ohne Gesicht (Felder core/visuals, ggf. rawAudio): Anleitung /mnt/project-files/vorlage-sprache/ANLEITUNG.md befolgen.
  Dashboard-Item -> spec.json (Szenen hook/photo/line/stat/core; Beispiele pauli.json mit Stimme, disney.json nur Text) ->
  `python3 /mnt/project-files/vorlage-sprache/sprach_clip.py spec.json out.mp4` (~1,5 min).
  Mit Stimme (Feld rawAudio): vorher transcribe.py fuer Untertitel, Hoerfehler gegen das Skript korrigieren. Ohne rawAudio: reiner Bild/Text-Clip.
  Leo-Regel: nur sicher freie Fotos, sonst gar keine (nur Karten).
- Bilder von Personen: nur aus /mnt/project-files/portraits/ (index.csv, mit Lizenz). Bildnachweis in die Caption, wenn die Lizenz es verlangt.
- Fertige Datei nach /mnt/project-files/schnitt/ legen.

## 3. Ablage
- Web-Kopie < 32 MiB: 2-Pass x264 ~2,45 Mbit/s, AAC 160k, +faststart.
- GitHub: Repo leoslifecoaching-sudo/MSTG, Branch `videos`, Datei videos/<datum>-<kurzname>.mp4, commit + push. Öffentliche URL:
  https://raw.githubusercontent.com/leoslifecoaching-sudo/MSTG/videos/videos/<datei> (vorher mit curl auf 200 prüfen).
- Video-Ablage: Artifact 57fe20c4-6965-48cd-b07f-fbb50bb97de5 (öffentlich: shared_live "public", artifact_title "MorningShow2Grow Video-Ablage").
  publish_files (patch) mit videos/<datei>, dann db_write `videos/<id>`: title, date, order (YYYYMMDD + Slot), file, url, caption, ytTitle.
- Caption Englisch, endet mit "Independent Media. Wide Awake." + "Follow MorningShow2Grow for your daily growth.", dann Bildnachweise, dann genau 5 Hashtags nach /mnt/project-files/hashtags/hashtag-system.md.

## 4. Rückmeldung
- Dashboard-Item: status 3, video = GitHub-URL, videoLabel, producedAt, handoff "done".
- Eine kurze Nachricht an Leo im Produktions-Thread: welche Videos fertig in der Ablage liegen (Link https://claude.ai/artifact/BsDFqU7zpzfqkLRViKCqji). Posten macht Leo per Knopf. Nie selbst posten.
