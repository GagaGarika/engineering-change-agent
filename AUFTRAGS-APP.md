# Engineering changes: local web app

Double-click **Auftrags-App-starten.cmd**. Or run `py -3 auftragsserver.py` from the project directory. The terminal prints the address (default: http://127.0.0.1:8765). Press Ctrl+C in the server window to stop. If port 8765 is already in use, run `py -3 auftragsserver.py --port 8766 --open`.

In sample case 4711, open **Purchasing**, select **Mark as seen**, then **Simulate response**. **Simulate Rev. D** reopens only Engineering and Production. The state persists across browser reloads and server restarts.

SQLite stores data at `.engineering-change-agent/order-4711.sqlite3` in your home directory, not in the repository. The app uses only the Python standard library and binds to localhost. To run with a separate test database: `py -3 auftragsserver.py --port 8766 --db order-test.sqlite3`. Prefer a database path outside the Git checkout.

The app manages multiple cases and includes a fictional sample. It has no user accounts, live coordination, document imports, automated releases, ERP integration, or AI. It saves case state and history together and rejects updates based on stale revisions of the case.

## Log a change

1. Select **+ Log a change**. **Fill in example** loads fictional order 4720. Alternatively, paste the email as text and fill in the fields yourself.
2. Enter the order, lot, current revision, and requested revision. Assign a specific review task to each affected team. Blank task fields are ignored.
3. Select **Save case**. The current revision stays unchanged, and the customer email remains available as evidence.
4. Save a response under the relevant team. **Save as under review** leaves the task open. **Complete review** requires written evidence or a reference. Both actions appear in the case history. Completing a review does not release the lot.
5. Switch cases using the selector at the top. Order 4711 remains a separate sample case. Reloading the same tab reopens the case last viewed there.

The app uses the existing local SQLite file. No reset or migration is needed. It has no accounts, notifications, file imports, AI analysis, ERP writes, or automated release. Use only fictional or approved data for this exercise.

Backend tests: `py -3 -B -m unittest -v test_auftragsserver`. They use temporary databases, not your cases.
