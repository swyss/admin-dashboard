# Modular Admin

🌐 **Language** | [English](README_EN.md) | [Deutsch](README.md)

A modular admin platform with Python backend (FastAPI), Vue-3/Vuetify frontend, and databases in Docker containers. The entire application is started and managed through **a single entry point**:

```text
python admin.py
```

The Control Center is a simple menu in the terminal: enter a number, press Enter. It starts and stops the entire application or individual components: Backend, Frontend, and each database container. It can be closed and reopened at any time without stopping running services.

| Module | Features |
|--------|----------|
| **0 – Dashboard** | Live telemetry (SSE), historical data from InfluxDB, KPIs, energy flow, process diagram, devices, alarms |
| **1 – Component Showcase** | 119 custom components (Basic, Advanced, Operation, Process, Smart Home, Calendar, Home, Weather, Network & System, Relationship, Home Automation, Git & Documents) with props editor, Vue built-ins, all Vuetify components |
| **2 – Home** | Home Assistant dashboard: weather, calendar, tasks, plant care (without Home Assistant: weather from Open-Meteo, rest demo data) |
| **3 – Weather** | Real weather data for Europe from free services without API keys: Open-Meteo, MET Norway, Bright Sky (DWD), MeteoAlarm |
| **4 – Network** | Interfaces, throughput, TCP connections, open ports, reachability of configured targets |
| **5 – System** | CPU per core, memory, disks, processes, status of database containers |
| **6 – Relationship** | Shared days, appointments with countdown, mood, shared expenses, bulletin board, bucket list |
| **7 – Home Automation** | Device management for gateways, controllers, viewers, sensors and actuators; learning; users and roles; protocol |
| **8 – Notes** | Markdown notes in a private Git repository: folders, tags, search, editor with preview, history with compare and restore |
| **9 – Tasks** | Task lists as Markdown checklists in a separate Git repository: priority, due date, tags |
| **10 – Expenses** | Household book as Markdown table per month in a separate Git repository: categories, monthly and yearly overview |
| **11 – Process** | Simulated batch plant: process diagram, controller faceplates, step sequence, interlocks, batch, history |
| **12 – Settings** | Administrators only: status of all integrations, live edit integrations and expert values, component defaults, protocol |
| **13 – Smart Home** | Philips Hue (local), Samsung SmartThings and Google Nest: rooms, devices with light, color, thermostat, lock and blind control, scenes, automations |
| **14 – Calendar** | Appointments (separate Git repository, recurrence, iCalendar export), mark tasks as done and create new ones, Home Assistant calendar; month, week, day, agenda |

## Quick Start

Prerequisites: Python 3.12+ (from python.org), Poetry, Node.js 22+ with pnpm 12, Docker, Git. See [Installation Guide](docs/01-installation-en.md) for details.

```text
poetry install              # Python environment (.venv in project)
pnpm install                # Frontend dependencies
python admin.py setup       # Create .env with random passwords
python admin.py             # Open menu, then 1 (start everything)
```

On Windows you can use `py` instead of `python`.

## Documentation

| Document | Content |
|----------|---------|
| [1 Installation](docs/01-installation-en.md) | Prerequisites, installation, first start, updates, removal |
| [2 Configuration](docs/02-configuration-en.md) | `.env`, all variables, passwords, ports, Home Assistant |
| [3 Operation](docs/03-operation-en.md) | Control Center, commands, start modes, logs, databases, backups, server operation |
| [4 Development](docs/04-development-en.md) | Architecture, new modules and databases, API types, tests, code quality |
| [5 Security](docs/05-security-en.md) | Protection measures in backend, Docker and configuration |
| [6 Troubleshooting](docs/06-troubleshooting-en.md) | Common issues and solutions |
| [7 Dashboards](docs/07-dashboards-en.md) | Weather providers, network, system, relationship, process, home automation, users and roles |
| [8 Git Apps](docs/08-git-apps-en.md) | Notes, tasks, expenses, calendar: set up repositories, file formats, synchronization, conflicts, other apps |
| [9 Settings](docs/09-settings-en.md) | Settings page: what is editable, precedence over `.env`, tokens, live updates, component defaults |
| [10 Smart Home](docs/10-smarthome-en.md) | Pair Hue, SmartThings (token or OAuth), Google Nest (Device Access), permissions, security, limitations |
| [11 Calendar](docs/11-kalender-en.md) | Appointments, recurrence, tasks and Home Assistant in calendar, file format, iCalendar, API |

## Project Structure

```text
modular-admin/
├── admin.py              single entry point (Control Center)
├── pyproject.toml        Python dependencies (Backend + CLI), Poetry
├── package.json          Frontend workspace, pnpm
├── .env.example          configuration template
├── backend/              FastAPI backend
├── cli/                  Control Center (menu and commands)
├── frontend/             Shell, modules, components, API types
├── docker/               one container per database (docker/datastores/)
├── e2e/                  Playwright tests
├── data/repos/           local clones of Git apps (not committed)
└── docs/                 Documentation
```

## Development Standards

### Language
- **Development Language**: English
- **UI Language**: Bilingual (English/German) - toggle in dashboard
- **CLI**: Respects system locale or configured language
- **Documentation**: Available in both languages (`docs/*.md` for German, `docs/en/*.md` for English)

### Code
- All new code should use English for:
  - Variable names
  - Function/class names
  - Comments and docstrings
  - Commit messages

### Git
- Commit messages should be in English
- Code reviews should be in English
- Issue descriptions: English preferred (but German accepted)

## Technical Stack

| Component | Technology |
|-----------|------------|
| **Backend** | FastAPI, Python 3.12+, Uvicorn |
| **Frontend** | Vue 3, TypeScript, Vuetify 3, Vite |
| **Databases** | PostgreSQL, Redis, InfluxDB |
| **CLI** | Rich (Python), bilingual support |
| **Containerization** | Docker, docker-compose |
| **Package Management** | Poetry (Python), pnpm (Node) |
| **Testing** | pytest, Playwright |
| **Linting** | ESLint, Ruff, MyPy |

## Bilingual Support

The dashboard supports language switching:
- **User Interface**: Switch between English and German
- **Backend API**: English only (consistent across all clients)
- **CLI**: Adapts to system locale or configured language
- **Documentation**: Available in both languages

Language preference is saved in browser localStorage and persists across sessions.

## Features Highlight

### Real-time Telemetry
- Live data via Server-Sent Events (SSE)
- Historical data storage in InfluxDB
- Performance metrics and KPIs

### Component Library
- 119 reusable Vue components
- Categorized by functionality
- Interactive component showcase with props editor
- Full Vuetify integration

### Git-based Apps
- Markdown notes with versioning
- Task lists with priority and tags
- Household expenses tracking
- Calendar with recurring events

### Smart Home Integration
- Philips Hue (local control)
- Samsung SmartThings
- Google Nest
- Home Assistant support

### Device Management
- Sensor and actuator management
- Gateway and controller support
- User roles and permissions
- Operation protocol logging

## Getting Help

- Check the [Troubleshooting Guide](docs/06-troubleshooting-en.md)
- Review the [Development Guide](docs/04-development-en.md)
- Read the [Configuration Guide](docs/02-configuration-en.md)
- Open an issue on GitHub

## License

[Add your license here]

---

**Note**: This project is in active development. English documentation is being added alongside the original German documentation. We welcome contributions and translations!
