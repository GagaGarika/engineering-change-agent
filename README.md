# Engineering Change Agent

Lokaler Übungsprototyp für Änderungen an laufenden Fertigungsaufträgen. Der Name ist ein Arbeitstitel: Diese Version verwendet kein KI-Modell.

## Warum wir das gebaut haben

Der Kunde schickt eine neue Revision, aber der Auftrag läuft bereits. Wir wollten ausprobieren, wie man in einem Vorgang sieht, welche Revision noch gilt, wer die Änderung prüfen muss und wo die Belege liegen. Die Übung zeigt den Ablauf von der Kundenmail bis zur dokumentierten Rückmeldung. Sie entscheidet nicht über die Freigabe.

## Ausprobieren

1. Unter Windows mit installiertem Python 3 **Auftrags-App-starten.cmd** starten. Alternativ: `python auftragsserver.py --open`.
2. **+ Änderung erfassen → Beispiel einsetzen → Vorgang speichern** wählen. Das fiktive Beispiel 4720 zeigt, was für Los L-019 bereits gilt, was der Kunde neu angefragt hat und wer noch prüfen muss.
3. Unter Einkauf eine Rückmeldung mit Beleg eintragen. Im Verlauf nachsehen und die Seite neu laden: Die Rückmeldung bleibt erhalten. Der getrennte Beispielfall 4711 zeigt zusätzlich den simulierten Wechsel von C auf D.

**Was der Prototyp tut:** Kundenmail als Text und Prüfaufträge manuell erfassen; Revisionen, Los, Rückmeldungen, Belege und Verlauf lokal in SQLite speichern. Die Datenbank liegt außerhalb des Repositorys.

**Was er nicht tut:** Keine Mailbox-, KI-, ERP- oder Maschinenanbindung. Keine automatische Freigabe und kein gemeinsamer Teamzugriff. Nur fiktive oder ausdrücklich freigegebene Daten verwenden. Kein Nachweis für Produktreife oder Marktnachfrage.

Details: [Betrieb und Grenzen](AUFTRAGS-APP.md) · [Frühere Demo](DEMO.md).

Tests: `python -B -m unittest -v test_auftragsserver` und `node --test change-core.test.js`. Die Tests verwenden keine persönlichen Auftragsdaten.
