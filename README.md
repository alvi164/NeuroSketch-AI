# NeuroSketch AI

A research prototype that records stylus drawing movements (position,
pressure and timing) for three drawing tasks — spiral, square and triangle —
stores each session in a local Spring Boot backend, and computes descriptive
summary features such as low-velocity share, an oscillation-frequency
estimate, and mean stylus pressure.

> **Not a medical device.** NeuroSketch AI is a student/research prototype.
> It has not been clinically validated, it does not diagnose, screen for, or
> monitor any condition, and its numbers must not be used to make health
> decisions about any person. The features it computes only describe the
> recorded drawing. Use pseudonymous participant ids, never real patient
> identifiers.

## Architecture

```mermaid
flowchart LR
    subgraph Desktop["Python desktop (PySide6)"]
        DASH["main_dashboard.py<br/>task launcher + feature log"]
        CAP["neuro_capture.py<br/>stylus capture canvas"]
        ANA["neuro_analytics.py<br/>Butterworth filter + features"]
        VIZ["neuro_visualizer.py<br/>waveform plots"]
    end
    subgraph Backend["Spring Boot backend (Java 17)"]
        API["SessionController<br/>/api/v1/assessment/sessions"]
        DB[("H2 file database<br/>./data/neurodb")]
    end
    DASH -->|"launches per task"| CAP
    CAP -->|"POST session JSON"| API
    DASH -->|"GET sessions"| API
    ANA -->|"GET sessions"| API
    VIZ -->|"GET sessions"| API
    API --> DB
```

| Path | What it is |
|---|---|
| `main_dashboard.py` | PySide6 dashboard; launches the three capture tasks and shows descriptive features and plots. It also tries to start the backend with Maven. |
| `neuro_capture.py` | Capture window for one task (spiral, square or triangle); records x, y, pressure, dt and velocity, then POSTs the session. |
| `neuro_analytics.py` | Second-order Butterworth low-pass filter (12 Hz cutoff) plus descriptive feature extraction. |
| `neuro_visualizer.py` | Pressure and velocity waveform plots for one stored session. |
| `process_patient_logs.py` | Groups stored sessions by participant id and prints a summary report. |
| `neuro-backend/` | Spring Boot 3.5 REST API (Java 17, Spring Data JPA, H2) that stores drawing sessions. |
| `tests/` | Python unit tests using synthetic data only. |

Note on naming: the API and stored data still use the field name
`patientId` for compatibility with existing clients and databases. Treat it
as a pseudonymous participant id.

## Prerequisites

- JDK 17 and Maven 3.9+ on `PATH` (this repository does not ship a Maven
  wrapper yet, so `mvnw` commands will not work).
- Python 3.10+.
- Optional: a graphics tablet with stylus pressure support (developed with a
  Huion HS611). A mouse also works, with a fixed synthetic pressure value.

## Run it

### 1. Backend

```bash
cd neuro-backend
mvn spring-boot:run
```

The API listens on `http://localhost:8080`. Sessions are stored in an H2
file database under `neuro-backend/data/` (created on first run, gitignored).

Configuration is via environment variables, with local-development defaults
in `neuro-backend/src/main/resources/application.properties`:

| Variable | Default | Notes |
|---|---|---|
| `SERVER_PORT` | `8080` | HTTP port. |
| `DB_URL` | `jdbc:h2:file:./data/neurodb;...` | H2 JDBC URL. |
| `DB_USERNAME` | `sa` | Database user. |
| `DB_PASSWORD` | *(empty)* | Set this before storing anything real. Changing it does not change the password of an already-created H2 file. |
| `DDL_AUTO` | `update` | There are no migrations yet, so `update` keeps a fresh run working. Switch to `validate` once migrations exist. |
| `H2_CONSOLE_ENABLED` | `false` | The H2 web console is off by default. Enable only for local debugging. |
| `JPA_SHOW_SQL` | `false` | SQL logging. |

There is no authentication yet: keep the backend on localhost and do not
expose it, or the H2 console, to a network.

### 2. Desktop dashboard

From the repository root, in a second terminal:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python main_dashboard.py
```

Enter a pseudonymous participant id and start the 3-part drawing task set.
The dashboard tries to start the backend itself via Maven; if that fails,
start the backend manually as above and run the dashboard again.

### 3. Standalone analysis scripts

With the backend running:

```bash
python neuro_analytics.py          # descriptive features for all sessions
python process_patient_logs.py     # summary grouped by participant
python neuro_visualizer.py 14      # waveforms for session id 14
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest tests/ -q

cd neuro-backend
mvn test
```

The Python tests use synthetic signals only. The backend tests run against
an in-memory H2 database and cover context startup plus a session
save/list round-trip.

## Limitations

- Research prototype only: no clinical validation, no diagnostic claims,
  and the feature thresholds in the scripts are descriptive cut-offs chosen
  during development, not validated reference ranges.
- No authentication or authorization; localhost use only. CORS is limited
  to local origins.
- H2 file storage with `ddl-auto=update` and no migrations; not suitable
  for shared or production data.
- The `patientId` field name and several internal function names predate
  the participant-id wording and are kept for compatibility.
- Sampling rate is inferred from recorded `dt` values, so feature quality
  depends on the tablet, driver and OS event delivery.
- Mouse input reports a fixed pressure value, so pressure features are
  only meaningful with a real stylus.
- The repository history still contains committed `.idea/` files and a
  `neuro-backend/target/` build directory from before `.gitignore` existed.
  Removing them needs a separate cleanup commit (`git rm -r --cached`).

## License

MIT — see [LICENSE](LICENSE).

Developed by Syad Mehedi Hasan Alvi (`alvi164`).
