# 2. Configuration

**English version coming soon** | [Deutsch](02-konfiguration.md)

This guide covers all configuration options for Modular Admin.

## Configuration File

All configuration is stored in the `.env` file in the project root.

### Generate Configuration

Create a new `.env` file with random passwords:

```bash
python admin.py setup
```

### Edit Configuration

Edit `.env` manually with any text editor:

```env
# Server ports
PORT=8000                      # Backend API port
FRONTEND_PORT=5173             # Vite dev server port

# Database credentials
DATABASE_URL=...               # PostgreSQL connection string
REDIS_URL=...                  # Redis connection string
INFLUXDB_URL=...               # InfluxDB connection string

# Admin user
ADMIN_USERNAME=admin           # Admin username
ADMIN_PASSWORD=...             # Admin password (generated)

# API credentials
SECRET_KEY=...                 # API secret for JWT tokens

# Optional integrations
HOMEASSISTANT_URL=             # Home Assistant URL
HOMEASSISTANT_TOKEN=           # Home Assistant API token
```

## Environment Variables

### Core Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT` | 8000 | Backend API port |
| `FRONTEND_PORT` | 5173 | Frontend dev server port |
| `HOST` | 127.0.0.1 | Bind address |
| `ENVIRONMENT` | development | `development` or `production` |

### Database

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL connection string |
| `REDIS_URL` | Redis connection string |
| `INFLUXDB_URL` | InfluxDB URL |
| `INFLUXDB_BUCKET` | Bucket name for time-series data |

### Security

| Variable | Description |
|----------|-------------|
| `ADMIN_USERNAME` | Admin account username |
| `ADMIN_PASSWORD` | Admin account password |
| `SECRET_KEY` | Secret key for JWT token signing |

### Integrations

| Variable | Description |
|----------|-------------|
| `HOMEASSISTANT_URL` | Home Assistant instance URL |
| `HOMEASSISTANT_TOKEN` | Home Assistant API token |
| `HUE_BRIDGE_IP` | Philips Hue bridge IP |
| `SMARTTHINGS_TOKEN` | Samsung SmartThings API token |

## Port Configuration

To use different ports, modify `.env`:

```env
PORT=8001                      # Backend on 8001
FRONTEND_PORT=5174             # Frontend on 5174
```

Then restart with `python admin.py`.

## Home Assistant Integration

To enable Home Assistant features:

1. Get your Home Assistant URL and token
2. Add to `.env`:

```env
HOMEASSISTANT_URL=http://your-ha-ip:8123
HOMEASSISTANT_TOKEN=eyJ0eXAiOiJKV1QiLCJhbGc...
```

3. Restart the application

## Production Deployment

For production, set:

```env
ENVIRONMENT=production
HOST=0.0.0.0                   # Listen on all interfaces
PORT=8000
FRONTEND_PORT=NONE             # Backend serves frontend
```

Then start with:

```bash
python admin.py                # Select "2 - Start all · Production"
```

## Configuration Hierarchy

Settings are applied in this order (later overrides earlier):

1. Defaults in backend code
2. `.env` file values
3. Settings page (admin only)

Changes in the Settings page take effect immediately without restart.

## Troubleshooting

### "Port already in use"

```bash
# Change port in .env
PORT=8001

# Or kill the process using the port (Linux/Mac)
lsof -ti:8000 | xargs kill -9
```

### "Database connection failed"

- Verify PostgreSQL container is running: `docker ps`
- Check `DATABASE_URL` in `.env`
- Restart containers: `python admin.py` → option 3 → option 1

### ".env file missing"

```bash
python admin.py setup
```

---

**Next**: [Operation Guide](03-operation-en.md)
