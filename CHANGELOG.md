# Changelog

> English version: [CHANGELOG.en.md](CHANGELOG.en.md)

## 1.4.1 - 2026-12-03

### Neu

- **Gerät „Lesekopf“:** Der Button „Verbindung testen“ gehört jetzt zu einem eigenen Gerät je Eintrag.

### Behoben

- **Verbindung:**
  - Nach Fehlern wie „Host nicht erreichbar“, DNS-Fehlern oder einem fehlenden USB-Gerät wird weiter versucht zu verbinden.
  - Beim Neuladen oder Entfernen bleibt keine alte Verbindung oder HTTP-Abfrage mehr zurück.
- **Werte:** Nach einem Ausfall wird der erste neue Wert sofort übernommen.
- **Diagnose-Sensoren:** Für bekannte Zähler sind sie nach einem Neustart auch ohne Telegramm da.
- **Einrichtung:** Ungültige Ports und Gerätenamen werden gemeldet; IPv6-Adressen werden akzeptiert.

## 1.4.0 - 2026-12-03

### Geändert

- **Voraussetzung:** Home Assistant 2026.12 oder neuer.
- **Abhängigkeiten:** `pysml>=0.1.9` passend zu Home Assistant, dazu `bitstring>=5.0`.
- **Installation:** HACS installiert die Integration aus der `edl21.zip` des Releases.

### Behoben

- **Keine Werte seit Home Assistant 2026.12:** Das Parsen der Telegramme brach mit `module 'bitstring' has no attribute 'Reader'` ab, alle Zähler-Sensoren waren nicht verfügbar.

## 1.3.1 - 2026-10-14

Keine funktionalen Änderungen gegenüber 1.3.0.

### Geändert

- **Abhängigkeiten:** `pysml>=0.1.8` statt einer festen Version (Vorgabe von Hassfest); `bitstring` bleibt auf 4.4.0.
- **CI:** Tests, Hassfest und HACS-Prüfung laufen durch. Die Brands-Prüfung entfällt, weil sich die Integration die Domain mit der Core-Integration teilt.

## 1.3.0 - 2026-10-14

Benötigt Home Assistant 2026.10 oder neuer.

### Neu

- **Einrichtung:** USB-/seriellen Anschluss aus einer Liste wählen oder Host und Port eines ser2net-Servers eingeben; die Verbindung lässt sich später neu konfigurieren.
- **Diagnose:** Sensoren für letztes Telegramm, Neuverbindungen und Telegrammrate (standardmäßig deaktiviert).
- **Button „Verbindung testen“:** wartet auf das nächste Telegramm und nennt dessen OBIS-Kennzahlen.
- **OBIS-Kennzahlen:** weitere Werte, darunter Einspeiseleistung (2.7.0), Tarif T3 und Geräte-ID (96.1.1).

### Geändert

- **Sofort aktualisiert:** Kennungen, Versionen und Statuswerte erscheinen unmittelbar bei einer Änderung.

### Behoben

- **Diagnose-Download:** kein blockierender Aufruf mehr.

## 1.2.1 - 2026-10-14

Erste Veröffentlichung der EDL21 Custom Integration. Sie ersetzt die Core-Integration `edl21` (gleiche Domain, siehe README).

### Neu

- **Einrichtung:** Dialog mit Verbindungsprüfung und Neukonfiguration, Optionen für Aktualisierungsintervall und minimale Leistungsänderung.
- **Diagnose:** Sensor für das letzte Telegramm, Verfügbarkeit, Reparaturhinweis bei fehlenden Daten und Diagnose-Download.
- **OBIS-Kennzahlen:** zusätzliche Werte; unbekannte Kennzahlen als deaktivierte Sensoren.
- **Abhängigkeiten:** `pysml` 0.1.8 (Lesen über ser2net/Socket funktioniert wieder), `bitstring` auf 4.4.0 festgelegt.
