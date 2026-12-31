# Klangperle_kobe – Moving-Coil-Vorverstärker (Stereo)

Rauscharmer Vorverstärker für Moving-Coil-Tonabnehmer (Plattenspieler) nach einer Schaltung von Doug Self,
als zweikanalige Platine in KiCad. Ein MC-System liefert nur Bruchteile eines Millivolts; die Schaltung hebt
das Signal um den Faktor 10 bis 200 an, damit es in einen normalen MM-Phono-Eingang passt.

*Wahrscheinlich das letzte Projekt in 2026 – aber nicht ganz sicher.*

![3D-Ansicht der Platine](fertigung/3d/movcol_stereo_schraeg.png)

## Herunterladen

| Was | Datei |
|---|---|
| Alles in einem Paket | [movcol_stereo_komplett.zip](movcol_stereo_komplett.zip) |
| Nur Gerber- und Bohrdaten (für den Leiterplattenfertiger) | [fertigung/movcol_stereo_gerber.zip](fertigung/movcol_stereo_gerber.zip) |
| Schaltplan als PDF | [fertigung/schaltplan/movcol_stereo_schaltplan.pdf](fertigung/schaltplan/movcol_stereo_schaltplan.pdf) |
| Stückliste | [fertigung/schaltplan/movcol_stereo_stueckliste.csv](fertigung/schaltplan/movcol_stereo_stueckliste.csv) |
| 3D-Modell (STEP) | [fertigung/3d/movcol_stereo.step](fertigung/3d/movcol_stereo.step) |
| Simulator (HTML, läuft im Browser) | [fertigung/simulator/movcol_simulator.html](fertigung/simulator/movcol_simulator.html) |
| KiCad-Projekt | `movcol.kicad_pro`, `movcol.kicad_sch`, `movcol.kicad_pcb` |

## Die Schaltung

- **Eingangsstufe:** drei parallel geschaltete PNP-Transistoren 2N4403 (Tr1–Tr3). Die Parallelschaltung senkt
  den wirksamen Basisbahnwiderstand und damit das Rauschen.
- **Emitterwiderstände:** R16–R18 (rechts R116–R118), je 10 Ω zwischen Emitter und gemeinsamem Emitterknoten. Sie
  gleichen die Stromaufteilung der drei Transistoren etwas aus (Abweichung je 1 mV Unterschied in der
  Basis-Emitter-Spannung rund 2,8 % statt 3,9 %) und kosten etwa 0,5 dB Rauschabstand. Verstärkung und Arbeitspunkt
  ändern sich praktisch nicht. Wer das Rauschen des Originals will, bestückt 1 Ω oder Drahtbrücken; der Simulator
  zeigt die Wirkung für 0 bis 22 Ω.
- **Verstärker:** IC1 (NE5532, je Kanal eine Hälfte) schließt die Gegenkopplung über R7 = 3,3 Ω und die
  Widerstandskette R8…R12.
- **Verstärkung per Steckbrücke:** JP1…JP5 wählen ×10, ×20, ×50, ×100 oder ×200. Es wird immer genau eine
  Brücke gesteckt.
- **DC-Servo:** IC2 (TL072, je Kanal eine Hälfte) hält den Ausgang gleichspannungsfrei.
- **Gemeinsam für beide Kanäle:** Siebung der negativen Schiene (R5, C7), Stützkondensator C8,
  Abblockkondensatoren C9…C12 (100 nF je Schiene direkt an den ICs), Verpolschutz D1/D2 (1N5819).

Der linke Kanal trägt die Bauteilnummern des Originals (R1, C1, Tr1 …), der rechte dieselben Nummern plus 100
(R101, C101, Tr101 …). Beide Kanäle sind in der Netzliste identisch.

## Anschlüsse

| Klemme | Belegung |
|---|---|
| J1 (links oben) | Eingang links: Signal, Masse |
| J101 (links unten) | Eingang rechts: Signal, Masse |
| J2 (rechts oben) | Ausgang links: Masse, Signal |
| J102 (rechts unten) | Ausgang rechts: Masse, Signal |
| J3 (rechts Mitte) | Versorgung −15 V, Masse, +15 V |

Alle Klemmen sind auf der Platine beschriftet.

**Versorgung:** symmetrisch ±15 V, sauber geregelt, am besten aus einem linearen Netzteil. Nach den
Schutzdioden liegen etwa ±14,7 V an der Schaltung. Der Strombedarf wurde nicht gemessen; grob geschätzt
sind es 25–30 mA je Schiene.

**Ausgang:** geht in einen normalen MM-Phono-Eingang (typisch 47 kΩ).

## Die Platine

- 130 × 80 mm, zweilagig, Masseflächen auf beiden Seiten, vier Befestigungslöcher M3
- nur bedrahtete Bauteile, von Hand lötbar
- IC1 und IC2 sitzen auf DIP-8-Sockeln und lassen sich tauschen. Für IC2 passen pingleiche FET-OPVs wie
  OPA2134 oder LF412; ein bipolarer Typ passt dort wegen der 2,2 MΩ im Servo nicht.
- Leiterbahnen 0,5 mm, Mindestabstand 0,2 mm, kleinste Bohrung 0,4 mm

## Variante v2: 100 × 60 mm

Dieselbe Schaltung auf kleinerer Fläche. Die Widerstände stehen (Rastermaß 5,08 mm), die Dioden liegen im
Rastermaß 7,62 mm; alle übrigen Bauteile, die Klemmenbelegung und die Steckbrücken sind gleich. Die große Platine
bleibt als v1 erhalten.

![3D-Ansicht der Platine v2](fertigung/v2_100x60/3d/movcol_v2_schraeg.png)

| Was | Datei |
|---|---|
| Gerber- und Bohrdaten v2 | [fertigung/v2_100x60/movcol_v2_gerber.zip](fertigung/v2_100x60/movcol_v2_gerber.zip) |
| Schaltplan v2 als PDF | [fertigung/v2_100x60/schaltplan/movcol_v2_schaltplan.pdf](fertigung/v2_100x60/schaltplan/movcol_v2_schaltplan.pdf) |
| Stückliste v2 | [fertigung/v2_100x60/schaltplan/movcol_v2_stueckliste.csv](fertigung/v2_100x60/schaltplan/movcol_v2_stueckliste.csv) |
| 3D-Modell v2 (STEP) | [fertigung/v2_100x60/3d/movcol_v2.step](fertigung/v2_100x60/3d/movcol_v2.step) |
| KiCad-Dateien v2 | [v2/](v2/) |

Zu beachten: Die Bezeichner der stehenden Widerstände liegen unter dem Bauteil und sind nach dem Bestücken verdeckt –
vor dem Löten nach Aufdruck und Stückliste bestücken. Leiterbahnbreite 0,4 mm (v1: 0,5 mm). Erzeugt wird die v2 mit
`tools/gen_pcb_v2.py`.

## Variante v3: SMD, 66 × 44 mm

Die kleinste Fassung, gedacht für die Bestückung beim Fertiger. Widerstände und Kondensatoren in 0805/1206,
Transistoren MMBT4403 (SOT-23), Dioden B5819W (SOD-123), Elkos als SMD-Becher. Die beiden ICs bleiben im
DIP-8-Sockel und sind tauschbar; Klemmen (Rastermaß 3,5 mm) und Steckbrücken sind bedrahtet. Alle SMD-Bauteile
sitzen auf der Oberseite.

![3D-Ansicht der Platine v3](fertigung/v3_smd_66x44/3d/movcol_v3_schraeg.png)

| Was | Datei |
|---|---|
| Gerber- und Bohrdaten v3 | [fertigung/v3_smd_66x44/movcol_v3_gerber.zip](fertigung/v3_smd_66x44/movcol_v3_gerber.zip) |
| Stückliste v3 | [fertigung/v3_smd_66x44/schaltplan/movcol_v3_stueckliste.csv](fertigung/v3_smd_66x44/schaltplan/movcol_v3_stueckliste.csv) |
| Bestückungspositionen (SMD) | [fertigung/v3_smd_66x44/bestueckung/movcol_v3_positionen.csv](fertigung/v3_smd_66x44/bestueckung/movcol_v3_positionen.csv) |
| Bestückungsplan mit Bezeichnern | [fertigung/v3_smd_66x44/bestueckung/movcol_v3_bestueckungsplan.pdf](fertigung/v3_smd_66x44/bestueckung/movcol_v3_bestueckungsplan.pdf) |
| Schaltplan v3 als PDF | [fertigung/v3_smd_66x44/schaltplan/movcol_v3_schaltplan.pdf](fertigung/v3_smd_66x44/schaltplan/movcol_v3_schaltplan.pdf) |
| 3D-Modell v3 (STEP) | [fertigung/v3_smd_66x44/3d/movcol_v3.step](fertigung/v3_smd_66x44/3d/movcol_v3.step) |
| KiCad-Dateien v3 | [v3/](v3/) |

Zu beachten:

- Die Bezeichner der kleinen Bauteile stehen nicht auf der Platine, sondern im Bestückungsplan.
- Die Koppel- und Servokondensatoren (C5 1 µF, C6 100 nF, C8 2,2 µF) sind hier Keramik im 1206-Gehäuse statt Folie.
  Für C6 nach Möglichkeit C0G/NP0 nehmen, für C5 X7R mit 50 V; klanglich ist Folie (v1, v2) die bessere Wahl.
- Der MMBT4403 hat denselben Chip wie der 2N4403, aber eine andere Anschlussfolge; sie ist im Schaltbild v3 berücksichtigt.
- Die Drehwinkel in der Positionsdatei sind die von KiCad. Manche Fertiger zählen anders – vor der Bestellung in der
  Vorschau des Fertigers prüfen. Verfügbarkeit und Preise der Bauteile sind nicht geprüft.
- Leiterbahnbreite 0,3 mm, Durchkontaktierungen 0,7/0,3 mm. Erzeugt wird die v3 mit `tools/gen_pcb_v3.py`.

## Simulator

`fertigung/simulator/movcol_simulator.html` ist eine einzelne HTML-Datei ohne Abhängigkeiten. Sie rechnet für
einen Kanal Verstärkung, Frequenzgang, Arbeitspunkte, Rauschen und Aussteuerung in Abhängigkeit von
Steckbrücke, Tonabnehmer, Last und Versorgung.

Dazu kommen die üblichen Messungen für so einen Verstärker:

- Klirrfaktor der Eingangsstufe (k2, k3) über Pegel und Frequenz sowie das Abschneiden an der Versorgung
- FFT-Spektrum des Ausgangssignals mit Rauschen und angenommenem Netzbrumm, wahlweise mit Kammfilter (50 Hz und Vielfache)
- Rechteckantwort bei 20 Hz bis 10 kHz, gerechnet mit IIR-Filtern
- Rauschabstand unbewertet, A-bewertet und nach RIAA-Entzerrung
- maximale Eingangsspannung, Übersteuerungsreserve, Impedanzen, Brummunterdrückung der negativen Schiene, Einschwingzeit des DC-Servos
- Schaltbild eines Kanals: Die gesteckte Brücke und die Widerstände, die die Verstärkung bestimmen, sind hervorgehoben; Brücken lassen sich anklicken, die Maus über einem Bauteil zeigt Wert und Aufgabe
- Zweikanal-Oszilloskop: Messpunkt im Schaltbild anklicken, Frequenz wählen, wahlweise mit Gleichanteil
- Rechner „Nachrechnen und nachmessen“: Bauteilwerte frei eingeben, zu jedem Wert Formel, eingesetzte Zahlen, Annahmen und Messanleitung

Es ist ein vereinfachtes Rechenmodell, keine SPICE-Simulation: Verhalten oberhalb von 100 kHz, 1/f-Rauschen,
Kanaltrennung, Intermodulation und Bauteiltoleranzen sind nicht enthalten. Der Eigenklirr von IC1 ist eine
einstellbare Annahme. Bei Nennpegel liegen die Oberwellen weit unter dem Rauschen, ein Messgerät zeigt dort
praktisch nur das Rauschen an (THD+N rund 0,04 %).

## Stand und Grenzen

- Schaltbild (ERC) und Platine (DRC einschließlich Abgleich mit dem Schaltbild) laufen in KiCad 10 ohne Fehler.
- **Die Platine wurde noch nicht gefertigt, aufgebaut oder gemessen.**
- Die Bauformen der Bauteile (Widerstände im Raster 10,16 mm, Folien- und Scheibenkondensatoren,
  Schraubklemmen im Raster 5,08 mm) stehen in der Stückliste und sollten vor einer Bestellung geprüft werden.
- Die Simulationsquellen V1–V3 im Schaltbild dienen nur der SPICE-Simulation und sind nicht auf der Platine.
  Die dafür nötige Modelldatei `sim/oa.lib` ist nicht Teil dieses Repositorys.

## Aufbau des Repositorys

| Ordner | Inhalt |
|---|---|
| `original/` | einkanaliges Ausgangs-Schaltbild |
| `tools/` | Skripte, die Schaltbild und Platine erzeugen |
| `fertigung/` | Gerber, Bohrdaten, STEP, PDF, Stückliste, Simulator |
| `docs/` | Simulator als Webseite |

Schaltbild und Platine sind nicht von Hand gezeichnet, sondern werden erzeugt:

1. `tools/gen_sch.py` baut aus `original/movcol.kicad_sch` das Stereo-Schaltbild.
2. `tools/gen_pcb.py place` platziert die Bauteile nach der Tabelle im Skript und schreibt eine DSN-Datei.
3. [freerouting](https://github.com/freerouting/freerouting) verlegt die Leiterbahnen.
4. `tools/gen_pcb.py finish` übernimmt die Leiterbahnen und füllt die Masseflächen.

`gen_pcb.py` braucht das Python aus dem KiCad-Paket (Modul `pcbnew`).

## Simulator online

Die Online-Seite zeigt außerdem beide Platinen als drehbares 3D-Modell, umschaltbar zwischen v1, v2 und v3.

Mit aktivierten GitHub Pages läuft der Simulator direkt im Browser: <https://the-kra.github.io/Klangperle_kobe/>

## Quelle

Die Schaltung folgt dem Moving-Coil-Vorverstärker von Douglas Self (Eingangsstufe Tr1–Tr3 nach dem
veröffentlichten Erratum korrigiert).

## Kaffee spendieren

Hat dir das Projekt geholfen? Dann freue ich mich über einen Kaffee – der Betrag ist frei wählbar. Links mit Karte oder Apple Pay, rechts mit PayPal:

<a href="https://donate.stripe.com/dRm4gzfTi3jCdOYdf9dQQ01"><img src="docs/kaffee_qr.png" alt="QR-Code: Kaffee spendieren mit Karte" width="180"></a>
<a href="https://paypal.me/Theokranzlab"><img src="docs/paypal_qr.png" alt="QR-Code: Kaffee spendieren mit PayPal" width="180"></a>

Karte: [https://donate.stripe.com/dRm4gzfTi3jCdOYdf9dQQ01](https://donate.stripe.com/dRm4gzfTi3jCdOYdf9dQQ01)

PayPal: [https://paypal.me/Theokranzlab](https://paypal.me/Theokranzlab)

---

<p align="right"><sub>ein Projekt von</sub><br><img src="docs/kranzlab.png" alt="kranzlab" width="220"></p>
