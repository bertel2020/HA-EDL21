<h1 align="center">EDL21 – Smart-Meter-Lesekopf für Home Assistant</h1>

<p align="center">
  Stromzähler mit SML-Schnittstelle (EDL21) lokal auslesen, auch über ser2net.
</p>

<p align="center">
  <a href="https://github.com/hacs/integration"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS Custom"></a>
  <a href="https://www.home-assistant.io/"><img src="https://img.shields.io/badge/Home%20Assistant-Custom%20Integration-18BCF2.svg?logo=home-assistant&logoColor=white" alt="Home Assistant"></a>
  <a href="https://github.com/bertel2020/HA-EDL21/releases"><img src="https://img.shields.io/github/v/release/bertel2020/HA-EDL21?sort=semver&include_prereleases" alt="Release"></a>
  <a href="https://github.com/bertel2020/HA-EDL21/actions/workflows/validate.yml"><img src="https://github.com/bertel2020/HA-EDL21/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/bertel2020/HA-EDL21" alt="License"></a>
</p>

<p align="center">
  <a href="https://buymeacoffee.com/bertel2020"><img src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-support-FFDD00?logo=buy-me-a-coffee&logoColor=black" alt="Buy Me a Coffee"></a>
  <a href="https://ko-fi.com/bertel2020"><img src="https://img.shields.io/badge/Ko--fi-support-FF5E5B?logo=ko-fi&logoColor=white" alt="Ko-fi"></a>
  <a href="https://paypal.me/RobertoMartins"><img src="https://img.shields.io/badge/PayPal-donate-00457C?logo=paypal&logoColor=white" alt="PayPal"></a>
</p>

<p align="center"><em><a href="https://github.com/bertel2020/HA-EDL21/blob/main/README.md">English version</a></em></p>

Custom Integration für Stromzähler mit SML-Schnittstelle (EDL21), z. B. über einen
optischen Lesekopf. Der Zähler kann direkt per USB oder über **ser2net**
(`socket://host:port`) angebunden werden. Basiert auf der Core-Integration
`edl21`, ergänzt um:

- Einrichtung mit USB-Geräteauswahl oder ser2net-Host/Port, Verbindungsprüfung, Verbindung nachträglich änderbar (**Neu konfigurieren**)
- einstellbares **Aktualisierungsintervall** und optionale **Mindeständerung** für Leistungssensoren
- Diagnosesensoren **Letztes Telegramm**, **Neuverbindungen** und **Telegrammrate** (standardmäßig deaktiviert); Sensoren werden *nicht verfügbar*, wenn der Lesekopf schweigt
- Button **Verbindung testen**: wartet auf das nächste Telegramm und meldet dessen OBIS-Kennzahlen
- **Reparaturhinweis**, wenn länger als 10 Minuten keine Daten ankommen
- mehr OBIS-Kennzahlen als Core (Einspeiseleistung `2.7.0`, Tarif T3, Geräte-ID `96.1.1`); unbekannte Kennzahlen als standardmäßig deaktivierte Sensoren
- Kennungen, Versionen und Statuswerte werden bei Änderung sofort geschrieben, Messwerte folgen dem Aktualisierungsintervall
- Diagnose-Download (ohne Host, Port und Zähler-ID)
- sauberes Entfernen von Eintrag und Gerät

## Hinweis: ersetzt die Core-Integration

Diese Integration verwendet bewusst dieselbe Domain `edl21` wie die in Home
Assistant mitgelieferte Core-Integration und **ersetzt** sie, solange sie unter
`custom_components` installiert ist. Bestehende Einträge, Sensoren und
Historie bleiben erhalten. Home Assistant zeigt dazu beim Start eine Warnung
zu einer Custom-Integration an. Zum Zurückwechseln `custom_components/edl21`
entfernen (bzw. in HACS deinstallieren) und neu starten.

## Hinweis: Abhängigkeiten

Wie Home Assistant 2026.12 verwendet diese Integration `pysml` ab 0.1.9, das
`bitstring` ab 5.0 braucht. Mit einem älteren `bitstring` schlägt das Parsen der
Telegramme fehl (`module 'bitstring' has no attribute 'Reader'`), die Verbindung
wird dann ständig neu aufgebaut. Ein Fehler mit diesem Text bedeutet, dass eine
andere Integration eine ältere Version erzwingt.

## Voraussetzungen

Home Assistant 2026.12 oder neuer. Die Integration
`usb` wird automatisch als Abhängigkeit geladen.

## Installation

### Über HACS (empfohlen)

[![HACS-Repository in My Home Assistant öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=bertel2020&repository=HA-EDL21&category=integration)
[![EDL21 zu My Home Assistant hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=edl21)

1. Über den ersten Button das EDL21-Repository in HACS öffnen.
2. **EDL21** herunterladen und Home Assistant neu starten.
3. Über den zweiten Button die Integration hinzufügen. Alternativ in Home
   Assistant **Einstellungen → Geräte & Dienste → Integration hinzufügen →
   EDL21** öffnen.

Falls der erste Button nicht funktioniert, in HACS unter **Integrationen →
Benutzerdefinierte Repositories** `https://github.com/bertel2020/HA-EDL21` als
Kategorie **Integration** eintragen.

### Manuell

Das Verzeichnis `custom_components/edl21` nach `/config/custom_components/edl21`
kopieren und Home Assistant neu starten.

## Konfiguration

Beim Hinzufügen wählst du, wie der Lesekopf angeschlossen ist:

- **USB- / serielles Gerät:** das Gerät aus der Liste auswählen (bevorzugt den
  stabilen Eintrag `/dev/serial/by-id/…`).
- **Netzwerk (ser2net / TCP):** Host und Port des ser2net-Servers eintragen
  (gespeichert als `socket://host:port`).

Die Verbindung später ändern: Eintrag öffnen → **Neu konfigurieren**.

**Optionen** (Zahnrad am Eintrag):

| Option | Bedeutung |
|---|---|
| Aktualisierungsintervall | Wie oft pro Sensor höchstens ein neuer Wert geschrieben wird (1–3600 s, Standard 15). |
| Mindeständerung Leistung | Leistungssensoren werden nur geschrieben, wenn sich der Wert um mindestens so viele Watt geändert hat (0 = aus). |

Sensoren werden nach 3 Minuten ohne Telegramm *nicht verfügbar*. Nach 10 Minuten
ohne Daten erscheint ein Reparaturhinweis mit dem konfigurierten Port.

## Unterstützte OBIS-Kennzahlen

Energie `1.8.x` / `2.8.x` (gesamt, T1–T3), Leistung `1.7.0`, `2.7.0`, `15.7.0`,
`16.7.0` und je Phase (`36/56/76.7.0`), Spannung und Strom je Phase, Netzfrequenz,
Phasenwinkel, Zähler- und Geräte-IDs, Firmware- und Statuswerte. Unbekannte
Kennzahlen erscheinen als deaktivierte Sensoren namens **OBIS …** und lassen sich
einzeln aktivieren. Dein Zähler sendet meist nur einen Teil davon; die tatsächlich
gesendeten Kennzahlen stehen im Diagnose-Download unter `seen_obis`.

## Energie-Dashboard

Diese Sensoren eintragen (Namen hängen von Sprache und Umbenennungen ab):

| Dashboard-Feld | Sensor (OBIS) |
|---|---|
| Netzbezug | Wirkenergie Bezug gesamt (`1-0:1.8.0`) |
| Einspeisung | Wirkenergie Einspeisung gesamt (`1-0:2.8.0`) |
| Leistung (live) | Summe der momentanen Wirkleistung (`1-0:16.7.0`) |

Beim Ersetzen der Core-Integration die bestehenden Entities behalten: Die
Unique-IDs bleiben gleich, Historie und Dashboard-Konfiguration bleiben erhalten.
Entities, die Home Assistant für alte Entity-IDs angelegt hat (Kosten-/Vergütungs-
Sensoren des Energie-Dashboards), bleiben `unavailable` und können gelöscht werden.

## Unterstützte Geräte

Jeder Stromzähler mit optischer **SML**-Schnittstelle (EDL21 / „intelligentes
Messsystem“), gelesen über einen Lesekopf an USB oder einen ser2net-Server. Für
Zähler von EFR (SGM-C4) und Iskraemeco gibt es eine Sonderbehandlung (herstellerspezifische
Kennzahlen werden ausgeblendet); alle anderen SML-Zähler werden allgemein behandelt.
Das ist keine Liste getesteter Geräte. Zähler, die nur eine D0/IEC-62056-21-ASCII-Schnittstelle
haben, werden nicht unterstützt.

## Datenaktualisierung

Die Integration arbeitet per Push: Der Zähler sendet regelmäßig Telegramme,
die Integration liest nur mit. Sensoren werden höchstens einmal pro
**Aktualisierungsintervall** geschrieben. Kennungen, Versionen und Statuswerte
werden sofort bei Änderung geschrieben. Der erste Wert nach einem Datenausfall wird
immer ungefiltert übernommen.

## Beispiele

Die Entity-IDs unten sind Platzhalter; nimm die aus Deiner Installation.

Benachrichtigen, wenn das Haus 5 Minuten lang mehr als 8 kW bezieht:

```yaml
automation:
  - alias: Hoher Netzbezug
    triggers:
      - trigger: numeric_state
        entity_id: sensor.smart_meter_summe_der_momentanen_wirkleistung
        above: 8000
        for: "00:05:00"
    actions:
      - action: notify.notify
        data:
          message: "Netzbezug liegt über 8 kW"
```

Nur die Einspeisung als positive Zahl anzeigen:

```yaml
template:
  - sensor:
      - name: Einspeiseleistung
        unit_of_measurement: W
        device_class: power
        state_class: measurement
        state: "{{ [0, -(states('sensor.smart_meter_summe_der_momentanen_wirkleistung') | float(0))] | max }}"
```

## Bekannte Einschränkungen

- Nur Lesen: Die Integration schreibt nie in den Zähler.
- Nur SML, mit fester Baudrate 9600 (die übliche Rate von Leseköpfen).
- Keine automatische Erkennung: Ein Lesekopf ist ein allgemeiner USB-Seriell-Adapter und wird deshalb von Hand ausgewählt.
- Jeder Port lässt sich nur einmal einrichten; Telegramme ohne Server-ID werden ignoriert.
- Sensoren folgen dem Aktualisierungsintervall. Kurze Spitzen zwischen zwei Aktualisierungen werden nicht erfasst; für sie ein kleines Intervall wählen.
- Viele Zähler senden aktuelle Leistung oder Detailwerte erst nach Eingabe einer PIN am Zähler. Frage Deinen Messstellenbetreiber.
- Die Werte sind nicht geeicht und dürfen nicht zur Abrechnung dienen (siehe Haftungsausschluss).

## Integration entfernen

1. **Einstellungen → Geräte & Dienste → EDL21** öffnen, im Drei-Punkte-Menü des
   Eintrags **Löschen** wählen. Der Leser stoppt, der Port wird freigegeben und der
   Reparaturhinweis verschwindet.
2. Das Zähler-Gerät löschen, wenn es ebenfalls verschwinden soll. Die aufgezeichnete
   Historie behält Home Assistant, bis Du die Entities entfernst.
3. Bei HACS-Installation **EDL21** in HACS deinstallieren und Home Assistant neu
   starten. Bei manueller Installation `custom_components/edl21` löschen und neu
   starten. Danach wird wieder die Core-Integration `edl21` verwendet.

## Fehlersuche

Den Diagnose-Button **Verbindung testen** drücken: Er wartet bis zu 15 Sekunden auf
ein Telegramm und meldet die empfangenen OBIS-Kennzahlen in einer Benachrichtigung.
Der Sensor **Neuverbindungen** zählt Wiederverbindungen; stetig steigende Werte
deuten auf ein instabiles ser2net, Kabel oder einen defekten Lesekopf hin. Der
**Diagnose-Download** enthält die `pysml`-Version, die Verbindungsart und die
gesehenen OBIS-Kennzahlen, ohne Host, Port oder Zähler-ID.

## Haftungsausschluss

EDL21 ist ein privat entwickeltes, kostenloses Open-Source-Projekt und wird ohne
Gewährleistung oder Garantie bereitgestellt. Die Nutzung erfolgt auf eigene
Verantwortung; insbesondere kann keine Garantie für einen fehlerfreien Betrieb sowie
für die Richtigkeit, Vollständigkeit und Verfügbarkeit der Zählerwerte übernommen
werden. **Die Werte sind keine geeichten Messwerte und dürfen nicht zur Abrechnung
verwendet werden; maßgeblich ist allein der Zähler des Messstellenbetreibers.** Die
Integration liest den Zähler nur aus und schreibt nichts zurück.

## Änderungen

Siehe [CHANGELOG.md](CHANGELOG.md) (englisch: [CHANGELOG.en.md](CHANGELOG.en.md)).

## Lizenz

Dieses Projekt steht unter der [MIT-Lizenz](LICENSE).
Copyright 2026 Roberto / bertel2020.
