# 6. Troubleshooting

**English version** | [Deutsch](06-fehlerbehebung.md)

Common issues and their solutions.

## Installation Issues

### Python not found

**Error**: `python: command not found`

**Solution**:
- Install Python 3.12+ from [python.org](https://www.python.org)
- On Windows, use `py` instead: `py admin.py`
- Verify installation: `python --version`

### Poetry not found

**Error**: `poetry: command not found`

**Solution**:
- Install Poetry: `pip install poetry`
- Or via system package manager
- Verify: `poetry --version`

### Node.js version mismatch

**Error**: `Your Node version is ... (requires 22+)`

**Solution**:
- Install Node.js 22+ from [nodejs.org](https://nodejs.org)
- Use nvm (Node Version Manager) for version management
- Verify: `node --version`

### Docker not running

**Error**: `Docker daemon not running` or `Cannot connect to Docker socket`

**Solution**:
- Start Docker Desktop (macOS/Windows) or Docker daemon (Linux)
- Verify: `docker --version` and `docker ps`
- On Linux, may need: `sudo usermod -aG docker $USER`

---

## Startup Issues

### "Port already in use"

**Error**: `Port 8000 is in use` or similar

**Solutions**:

**Option 1**: Change port in `.env`
```env
PORT=8001
```

**Option 2**: Kill process using the port

Linux/Mac:
```bash
lsof -ti:8000 | xargs kill -9
```

Windows (PowerShell):
```powershell
Get-NetTCPConnection -LocalPort 8000 -State Established | Stop-Process -Force
```

### "Database connection failed"

**Error**: `Could not connect to database` or `Connection refused`

**Solutions**:
1. Check if PostgreSQL container is running: `docker ps`
2. Verify DATABASE_URL in `.env` is correct
3. Check container logs: `docker logs <container_id>`
4. Restart containers:
   ```bash
   python admin.py    # then press 3 (Stop all), then 1 (Start all)
   ```
5. Regenerate .env: `python admin.py setup`

### ".env file missing"

**Error**: `.env not found` or `Configuration error`

**Solution**:
```bash
python admin.py setup
```

This creates `.env` with default values and random passwords.

### "Frontend dependencies missing"

**Error**: `Vite not found` or `Cannot find module`

**Solution**:
```bash
pnpm install
```

### "Python dependencies missing"

**Error**: `ModuleNotFoundError: No module named ...`

**Solution**:
```bash
poetry install
```

---

## Runtime Issues

### Backend crashes immediately

**Error**: Backend starts but exits immediately

**Solutions**:
1. Check backend logs: `python admin.py` → select Backend → View logs
2. Verify `.env` configuration
3. Check database connection: `python admin.py` → select PostgreSQL → View logs
4. Regenerate configuration: `python admin.py setup`

### Frontend won't connect to backend

**Error**: API calls fail with 404 or connection refused

**Solutions**:
1. Verify backend is running: `python admin.py` → check status
2. Check BACKEND_URL environment variable (should be `http://127.0.0.1:8000`)
3. Check firewall/proxy settings
4. Try accessing backend directly: `curl http://127.0.0.1:8000/health`

### Hot reload not working

**Error**: Changes to files don't update in browser

**Solutions**:
1. Verify Vite is running: `python admin.py` → check Frontend status
2. Check browser console for errors (F12)
3. Clear browser cache: Ctrl+Shift+Delete (Chrome) or Cmd+Shift+Delete (Mac)
4. Restart frontend: `python admin.py` → stop Frontend → start Frontend

### Database container unhealthy

**Error**: Container shows "unhealthy" status

**Solutions**:
1. Check container logs: `docker logs <container_name>`
2. Verify disk space: `docker system df`
3. Check database credentials in `.env`
4. Restart container: `python admin.py` → stop container → start container

---

## Login Issues

### "Invalid credentials"

**Error**: Cannot log in with admin username/password

**Solutions**:
1. Check `.env` for ADMIN_USERNAME and ADMIN_PASSWORD
2. Try default credentials: `admin` / password from setup
3. Reset by regenerating: `python admin.py setup`
4. Check database is running and accessible

### "Session expired"

**Error**: Logged out after short time

**Solutions**:
1. Check Redis container is running
2. Check Redis connection in `.env`
3. Increase session timeout in settings (admin only)

---

## Performance Issues

### Slow dashboard loading

**Solutions**:
1. Check network tab in browser DevTools (F12)
2. Check backend CPU/memory: `python admin.py` → System module
3. Check database query performance: check backend logs
4. Clear browser cache and reload
5. Try production mode: `python admin.py` → option 2 (Start all · Production)

### High memory usage

**Solutions**:
1. Check which process uses memory: `python admin.py` → System
2. Restart the application
3. Check for memory leaks in logs
4. Reduce InfluxDB retention: settings → Integrations

### CPU usage high

**Solutions**:
1. Check which component uses CPU: `python admin.py` → System
2. Check slow queries: backend logs
3. Disable unused modules/integrations
4. Check for infinite loops in custom code

---

## Docker Issues

### "Cannot connect to Docker daemon"

**Solutions**:
1. Verify Docker is installed: `docker --version`
2. Start Docker Desktop or daemon
3. On Linux, check Docker socket permissions: `sudo usermod -aG docker $USER`
4. Logout and login again after adding to docker group

### "Image not found"

**Error**: `Docker image not found` when starting container

**Solutions**:
1. Pull images: `docker pull postgres`, `docker pull redis`, etc.
2. Check docker-compose.yml for correct image names
3. Rebuild images: `docker compose build`

### "Out of disk space"

**Error**: `No space left on device`

**Solutions**:
1. Check disk usage: `docker system df`
2. Remove unused images: `docker image prune -a`
3. Remove unused containers: `docker container prune`
4. Check data directory size: `du -sh data/`

---

## Git App Issues

### "Git repository sync failed"

**Error**: Notes, Tasks, Calendar sync error

**Solutions**:
1. Verify Git is installed and in PATH
2. Check repository directory exists in `data/repos/`
3. Check Git credentials and SSH key
4. Manually sync: `git -C data/repos/notes pull`
5. Check settings → Git

### "Cannot push to repository"

**Solutions**:
1. Verify SSH key is set up for GitHub
2. Check repository has write access
3. Check network connection to GitHub
4. Verify credentials in `.env`

---

## Home Assistant Issues

### "Cannot connect to Home Assistant"

**Error**: Home Assistant integration unavailable

**Solutions**:
1. Check HOMEASSISTANT_URL in `.env` (e.g., `http://192.168.1.100:8123`)
2. Verify Home Assistant is running
3. Check HOMEASSISTANT_TOKEN is valid (get from HA interface)
4. Verify network connectivity to Home Assistant
5. Check firewall allows connections

### "Home Assistant integration not loading"

**Solutions**:
1. Enable integration in settings
2. Verify credentials are correct
3. Check Home Assistant logs for errors
4. Restart Home Assistant
5. Restart Modular Admin backend

---

## Smart Home Issues

### "Cannot connect to Philips Hue"

**Solutions**:
1. Verify Hue bridge is on network
2. Update HUE_BRIDGE_IP in `.env`
3. Pair bridge: press link button on Hue bridge, then click pair in settings
4. Check firewall allows local connections

### "SmartThings token invalid"

**Solutions**:
1. Generate new token in SmartThings Developer Workspace
2. Update SMARTTHINGS_TOKEN in `.env`
3. Restart backend

### "Google Nest connection failed"

**Solutions**:
1. Set up Device Access project (see [Smart Home Guide](10-smarthome-en.md))
2. Verify credentials in settings
3. Check network connectivity to Google API

---

## Logs & Debugging

### View logs

```bash
python admin.py              # Menu
# Then select service → View logs
```

Or directly:
```bash
# Backend
tail -f logs/backend.log

# Frontend
tail -f logs/frontend.log

# Docker containers
docker logs -f <container_name>
```

### Enable debug logging

Set in `.env`:
```env
LOG_LEVEL=DEBUG
```

### Check health endpoint

```bash
curl http://127.0.0.1:8000/health
```

Should return:
```json
{
  "status": "ok",
  "components": {
    "database": {"backend": "PostgreSQL", "ok": true},
    "sessions": {"backend": "Redis", "ok": true}
  }
}
```

---

## Getting Help

1. **Check this guide** for your specific issue
2. **Check logs** for error details: `python admin.py` → View logs
3. **Search GitHub issues** for similar problems
4. **Open GitHub issue** with:
   - Error message (from logs)
   - Steps to reproduce
   - System info (OS, Python version, Docker version)
   - `.env` configuration (redact passwords)
5. **Community forum** (if available)

---

**See Also:**
- [Configuration Guide](02-configuration-en.md)
- [Operation Guide](03-operation-en.md)
- [Home Assistant Guide](10-smarthome-en.md)
