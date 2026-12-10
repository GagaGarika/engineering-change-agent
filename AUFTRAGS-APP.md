# Auftragsänderung: lokale Web-App

Doppelklick auf **Auftrags-App-starten.cmd**. Alternativ im Projektordner: `py -3 auftragsserver.py`. Die Browseradresse steht im Terminal (Standard: http://127.0.0.1:8765). Zum Stoppen Strg+C im Serverfenster. Falls Port 8765 belegt ist, `py -3 auftragsserver.py --port 8766 --open`.

Im Beispielfall 4711: Einkauf öffnen, **Als gesehen markieren**, dann **Rückmeldung simulieren**. **Rev. D simulieren** öffnet nur Konstruktion und Fertigung erneut. Nach Browser-Reload oder Server-Neustart bleibt dieser Stand erhalten.

SQLite liegt im Benutzerordner unter `.engineering-change-agent/order-4711.sqlite3`, nicht im Repository. Die Anwendung nutzt nur Python-Standardbibliothek und bleibt auf localhost. Ausführung mit separater Test-Datenbank: `py -3 auftragsserver.py --port 8766 --db order-test.sqlite3` (besser einen Pfad außerhalb des Git-Verzeichnisses wählen).

Mehrere Vorgänge einschließlich eines fiktiven Beispielfalls; keine Benutzerkonten, keine Echtzeitkoordination, kein Dokumentenimport, keine automatische Freigabe und keine ERP- oder KI-Anbindung. Pro Änderung werden Stand und Historie transaktional gespeichert, veraltete Browseraktionen abgelehnt. Die zwei bisherigen HTML-Demos bleiben unverändert.

Integrationstest: `py -3 test_auftragsserver.py`.

## Eigene Änderung erfassen

1. **+ Änderung erfassen** öffnen. **Beispiel einsetzen** füllt den fiktiven Auftrag 4720 als Einstieg. Alternativ die Mail als Text einfügen und die Felder manuell ausfüllen.
2. Auftrag, Los, geltende und angefragte Revision angeben. Einen konkreten Prüfauftrag pro betroffenem Bereich eintragen. Nur ausgefüllte Bereiche erscheinen im Vorgang.
3. **Vorgang speichern**. Der geltende Stand bleibt unverändert. Die Kundenmail bleibt als Quelle einsehbar.
4. Eine Rückmeldung unter dem jeweiligen Bereich hinterlegen. **In Klärung speichern** lässt den Prüfpunkt offen. **Prüfpunkt abschließen** erfordert einen schriftlichen Beleg oder eine Referenz. Beides erscheint im Vorgangsverlauf. Ein Abschluss ist keine Losfreigabe.
5. Oben zwischen Vorgängen wechseln. Auftrag 4711 bleibt ein separater Beispielfall. Beim Neuladen im selben Tab bleibt der zuletzt dort angezeigte Vorgang geöffnet.

Mailtext, Auftrags- und Losdaten, Aufgaben, Rückmeldungen und Verlauf liegen in der bisherigen lokalen SQLite-Datei. Keine Migration oder Zurücksetzung nötig. Es gibt keine Benutzerkonten, Benachrichtigungen, Dateiimporte, KI-Auswertung, ERP-Schreibzugriffe oder automatische Freigabe. Für die Übung nur fiktive oder freigegebene Daten verwenden.

Backend-Tests: `py -3 -B -m unittest -v test_auftragsserver`. Die Tests verwenden temporäre Datenbanken, nicht die eigenen Vorgänge.
