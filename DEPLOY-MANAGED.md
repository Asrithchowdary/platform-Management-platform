# Managed deployment: Vercel (frontend) + Railway (backend + MySQL)

No Ubuntu, VPS or local `.env` needed. Vercel hosts the React app; Railway
runs the FastAPI backend and a managed MySQL database.

> **Do NOT deploy the `backend` folder on Vercel.** Vercel cannot run this
> FastAPI + MySQL + Alembic service. Only the `frontend` goes to Vercel.

## Part 1 - Railway (backend + database)

1. Sign in at https://railway.app with GitHub.
2. **New Project -> Empty Project**.
3. **+ New -> GitHub Repo** -> select this repository.
   - Rename the service to `backend`.
   - **Settings -> Source -> Root Directory**: `backend`.
4. **+ New -> Database -> MySQL**. Wait until it is running.
5. Open the `backend` service -> **Variables -> Raw Editor** and paste:

   ```env
   DATABASE_URL=mysql+pymysql://${{MySQL.MYSQLUSER}}:${{MySQL.MYSQLPASSWORD}}@${{MySQL.MYSQLHOST}}:${{MySQL.MYSQLPORT}}/${{MySQL.MYSQLDATABASE}}
   SECRET_KEY=<64-char-random-hex>
   CORS_ORIGINS=["https://<your-vercel-domain>"]
   ENVIRONMENT=production
   PORT=8000
   ```

6. **Settings -> Networking -> Generate Domain**. Copy the backend URL.
7. Open `<backend-url>/health`; expect `{"status":"ok","version":"1.0.0"}`.
   The container runs `alembic upgrade head` automatically on startup.

## Part 2 - Vercel (frontend only)

1. In Vercel, choose the `frontend` project (not `backend`).
2. Settings:
   - Root Directory: `frontend`
   - Framework Preset: Vite
   - Build Command: `npm run build`
   - Output Directory: `dist`
3. Environment Variable:
   - `VITE_API_URL` = `https://<backend-url>/api/v1`
4. Deploy. Copy the Vercel production URL.

## Part 3 - Allow the frontend origin

In Railway -> `backend` -> Variables, set:

```env
CORS_ORIGINS=["https://<your-vercel-domain>"]
```

Railway redeploys automatically.

## Part 4 - First login

Open the Vercel URL -> **Register**:

- Email: `asrith@gmail.com`
- Password: `asrith@11`

There is no admin role; this is a normal account that can create projects.

## Optional demo data

In the Railway `backend` service shell:

```bash
python -m scripts.seed
```

## Troubleshooting

| Symptom | Fix |
|---|---|
| "Unable to reach the server" | `VITE_API_URL` must be the Railway URL ending in `/api/v1`; redeploy Vercel after changing it |
| CORS error | `CORS_ORIGINS` must contain the exact Vercel URL (no trailing slash) |
| Backend build fails | Root Directory must be `backend` |
| Frontend build fails | Root Directory must be `frontend`, build `npm run build`, output `dist` |
| 500 on login | Check Railway logs; `DATABASE_URL` must start with `mysql+pymysql://` |
