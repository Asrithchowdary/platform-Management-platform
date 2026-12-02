# Deployment guide (VPS + Docker Compose)

Production topology:

```
Internet -> Caddy (HTTPS) -> frontend (nginx) -> backend (FastAPI) -> MySQL
```

Only Caddy publishes ports (80/443). The database and API stay on the private
Docker network and are never exposed to the internet.

## Prerequisites

- Ubuntu 22.04 or 24.04 VPS (2 GB RAM / 2 vCPU is enough)
- A domain name, or a free `nip.io` hostname such as `203.0.113.10.nip.io`
- Ports 80 and 443 open in the firewall / cloud security group

## 1. Push the repository (from your PC)

```powershell
cd C:\Users\asrit\project-management-platform
git branch -M main
git remote add origin https://github.com/<you>/<repo>.git
git push -u origin main
```

## 2. Install Docker (on the server)

```bash
sudo apt update
sudo apt install -y docker.io docker-compose-plugin git
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"
# log out and back in so the group change applies
```

## 3. Clone and configure

```bash
git clone https://github.com/<you>/<repo>.git planner
cd planner
cp .env.example .env
openssl rand -hex 32          # paste the output into SECRET_KEY
nano .env
```

`.env` must contain strong values:

```env
DOMAIN=planner.example.com
MYSQL_ROOT_PASSWORD=<long-random-password>
MYSQL_DATABASE=pm_platform
MYSQL_USER=pm_user
MYSQL_PASSWORD=<long-random-password>
SECRET_KEY=<64-char-random-hex>
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

Point an `A` record for `DOMAIN` at the server IP. Caddy obtains and renews
the TLS certificate automatically.

## 4. Start the stack

```bash
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
```

The backend container runs `alembic upgrade head` on startup, so the schema is
created automatically.

## 5. Create your login

The database starts empty. Create the submission account:

```bash
docker compose -f docker-compose.prod.yml exec backend python -m scripts.create_admin
```

Defaults: `asrith@gmail.com` / `asrith@11` (username `admin`). Override them
with environment variables:

```bash
docker compose -f docker-compose.prod.yml exec \
  -e ADMIN_EMAIL=you@example.com \
  -e ADMIN_PASSWORD='a-strong-password' \
  backend python -m scripts.create_admin
```

Optional demo data (alice / bob / carol, password `Password123!`):

```bash
docker compose -f docker-compose.prod.yml exec backend python -m scripts.seed
```

## 6. Verify

```bash
curl -fsS "https://$DOMAIN/health"
curl -fsS "https://$DOMAIN/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"asrith@gmail.com","password":"asrith@11"}'
```

Then open `https://$DOMAIN` and log in.

## 7. Common operations

```bash
# status / logs
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs -f backend

# restart one service
docker compose -f docker-compose.prod.yml restart backend

# stop (keeps data)
docker compose -f docker-compose.prod.yml down

# deploy an update
git pull
docker compose -f docker-compose.prod.yml up -d --build

# stop and DELETE the database (destructive)
docker compose -f docker-compose.prod.yml down -v
```

Back up the database:

```bash
docker compose -f docker-compose.prod.yml exec -T db \
  sh -c 'mysqldump -u root -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"' \
  > "backup-$(date +%F).sql"
```

## Security checklist

- [ ] `SECRET_KEY` is a fresh random value (never the example)
- [ ] MySQL root and user passwords are strong and unique
- [ ] Database port 3306 is **not** published (the prod compose already does this)
- [ ] HTTPS is active (Caddy redirects HTTP to HTTPS)
- [ ] Firewall allows only 22, 80 and 443:

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80,443/tcp
sudo ufw enable
```

- [ ] Rotate the submission password before sharing the URL widely
