# MorningShow2Grow Studio-Kit

Alles, was das MorningShow2Grow-Produktionsstudio braucht: Vorlagen-Skripte, Logos, Löwen-Intro, freie Porträts, Hashtag-System und Beispielvideos als Stil-Referenz.
Markenname immer **MorningShow2Grow** (Ziffer 2). Slogan: **Independent Media. Wide Awake.**

## Installieren
```bash
git clone --depth 1 -b claude/project-thread-v9rtn9 https://github.com/leoslifecoaching-sudo/MSTG.git /tmp/mstg
bash /tmp/mstg/studio-kit/setup.sh /mnt/project-files     # oder ein anderer Zielordner
```
Einzeldateien gehen auch direkt: `https://raw.githubusercontent.com/leoslifecoaching-sudo/MSTG/claude/project-thread-v9rtn9/studio-kit/<pfad>`

## Inhalt
| Ordner | Was |
|---|---|
| `vorlage-face/` | Face-Cam-Video im News-Layout: `face_video.sh` (+ news_gfx, motion, seg2, stage1, Porträt-Einblendung) |
| `vorlage-sprache/` | Clips ohne Gesicht (mit Leos Stimme oder nur Bild/Text): `sprach_clip.py spec.json out.mp4`, `ANLEITUNG.md`, Beispiel-Specs, abgenommene Standbilder in `entwurf/` |
| `intro/` | Löwen-Intro/Abspann v6 (`intro_gfx4.py` Bild, `intro_audio6.py` Tribal-Ton), Logo-PNGs |
| `portraits/` | Freie Porträts (Wikimedia Commons) mit Lizenz-JSON, `portrait_fetch.py` |
| `hashtags/` | Hashtag-System (freigegeben) |
| `automatik/` | Ablauf der automatischen Abholung |
| `beispiele/` | Stil-Referenzen: Face-Video Pauli v7, Sprachclip Pauli, Bild/Text-Clip Disney, Intro v6 |

Musik und Sounds sind synthetisch erzeugt (rechtefrei). Pauli-Foto CC BY-SA 4.0 (Bettina Katzenstein), Nachweis Pflicht.
