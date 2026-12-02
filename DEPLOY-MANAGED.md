# Managed deployment (single platform): Railway

Everything runs in **one Railway project**: MySQL + FastAPI backend + React
frontend. No Ubuntu, VPS, local `.env`, or second platform needed.

> Vercel is **not** required. If you already opened Vercel, you can ignore it.

## 1. Create the project

1. Sign in at https://railway.app with GitHub.
2. **New Project -> Empty Project**.
3. **+ New -> Database -> MySQL**. Wait until it says it is running.

Keep the MySQL service name as **MySQL** (the variable references below use it).

## 2. Add the backend

1. **+ New -> GitHub Repo** -> select this repository.
2. Rename the service to **backend**.
3. **Settings -> Source -> Root Directory**: `backend`.
4. **Variables -> Raw Editor** and paste:

   ```env
   DATABASE_URL=mysql+pymysql://${{MySQL.MYSQLUSER}}:${{MySQL.MYSQLPASSWORD}}@${{MySQL.MYSQLHOST}}:${{MySQL.MYSQLPORT}}/${{MySQL.MYSQLDATABASE}}
   SECRET_KEY=<64-char-random-hex>
   CORS_ORIGINS=["https://<frontend-domain>"]
   ENVIRONMENT=production
   PORT=8000
   ```

5. **Settings -> Networking -> Generate Domain**. Copy the backend URL.
6. Wait for the deploy, then open `<backend-url>/health`:
   `{"status":"ok","version":"1.0.0"}`. The container runs
   `alembic upgrade head` automatically.

## 3. Add the frontend

1. **+ New -> GitHub Repo** -> select this repository again.
2. Rename the service to **frontend**.
3. **Settings -> Source -> Root Directory**: `frontend`.
4. **Variables**:

   ```env
   BACKEND_HOST=backend.railway.internal
   BACKEND_PORT=8000
   PORT=8000
   ```

5. **Settings -> Networking -> Generate Domain**. This is your public app URL.
6. Open it. The nginx frontend proxies `/api` to the backend over Railway's
   private network.

## 4. Create your login

Open the frontend URL -> **Register**:

- Email: `asrith@gmail.com`
- Password: `asrith@11`

There is no admin role; this is a normal account that can create projects.

## 5. Optional demo data

In the **backend** service shell (Railway -> backend -> command/shell):

```bash
python -m scripts.seed
```

## How the pieces connect

```
Browser -> Railway public URL -> frontend (nginx)
                                      |  /api/* proxied privately
                                      v
                               backend:8000 -> MySQL
```

## Troubleshooting

| Symptom | Fix |
|---|---|
| Backend build fails | Root Directory must be `backend` |
| Frontend build fails | Root Directory must be `frontend` |
| Frontend shows "Unable to reach the server" | Check the backend `/health` and Railway logs; confirm `BACKEND_HOST=backend.railway.internal` and `BACKEND_PORT=8000` |
| 502 from the frontend | Backend not ready yet; redeploy/restart the frontend once the backend is healthy |
| 500 on login | `DATABASE_URL` must start with `mysql+pymysql://`; check MySQL variables |
| CORS error | `CORS_ORIGINS` must contain the exact frontend URL (no trailing slash) |

## If Railway asks for payment

Railway gives a small free trial, then requires a paid plan. If you need a
completely free option, a Cloudflare quick tunnel from your PC gives a public
HTTPS URL in about two minutes:

```powershell
winget install Cloudflare.cloudflared
cloudflared tunnel --url http://localhost:3000
```
