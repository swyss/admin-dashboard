# 1. Installation

**English version coming soon** | [Deutsch](01-installation.md)

This guide covers the installation of Modular Admin.

## Prerequisites

- Python 3.12 or later (from [python.org](https://www.python.org))
- Poetry (Python dependency manager)
- Node.js 22+ with pnpm 12
- Docker & Docker Compose
- Git

## Installation

### Step 1: Clone Repository

```bash
git clone https://github.com/swyss/admin-dashboard.git
cd admin-dashboard
```

### Step 2: Install Python Dependencies

```bash
poetry install
```

This creates a virtual environment `.venv` in the project directory.

### Step 3: Install Frontend Dependencies

```bash
pnpm install
```

### Step 4: Setup Configuration

```bash
python admin.py setup
```

This creates a `.env` file with randomly generated passwords.

### Step 5: Start the Application

```bash
python admin.py
```

Select option `1` from the menu to start everything (databases, backend, frontend).

## First Login

- **URL**: http://localhost:5173
- **Port**: 5173 (Vite dev server)
- **Backend API**: http://localhost:8000
- **Login credentials**: See `.env` file (or printed during setup)

## Updating

To update the project:

```bash
git pull
poetry install
pnpm install
```

Then restart with `python admin.py`.

## Uninstalling

To completely remove the installation:

```bash
# Stop all services
python admin.py    # then press 3 (Stop all)

# Remove virtual environment
rm -rf .venv

# Remove node_modules
rm -rf node_modules

# Remove databases (optional)
docker system prune -a

# Remove Git clones (notes, tasks, etc.)
rm -rf data/repos/
```

## Windows Notes

- Use `py` instead of `python` if `python` is not in PATH
- PowerShell may require execution policy adjustment
- Windows Terminal recommended for better CLI experience

## Linux/Mac Notes

- Ensure Docker daemon is running
- May need `sudo` for Docker commands (or add user to docker group)
- Use `/usr/bin/python3.12` if python command not available

## Troubleshooting

If installation fails:

1. Check [Prerequisites](#prerequisites) are installed
2. Run `poetry lock --no-update` to fix dependency issues
3. See [Troubleshooting Guide](06-troubleshooting-en.md) for detailed help
4. Check Docker with `docker --version` and `docker-compose --version`

---

**Next**: [Configuration Guide](02-configuration-en.md)
