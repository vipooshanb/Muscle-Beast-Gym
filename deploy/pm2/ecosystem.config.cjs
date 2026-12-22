// PM2 runs the API and the two daily jobs on the server. Start: pm2 start deploy/pm2/ecosystem.config.cjs
// The API reads its secrets from backend/.env.
const path = require('node:path')
const root = path.resolve(__dirname, '../..')
const python = path.join(root, 'backend/.venv/bin/python')
const port = process.env.API_PORT || '8000'

module.exports = {
  apps: [
    {
      name: 'muscle-beast-api',
      cwd: path.join(root, 'backend'),
      script: python,
      // Only Nginx on this server can reach this port, so its visitor addresses can be trusted.
      args: `-m uvicorn app.main:app --host 127.0.0.1 --port ${port} --workers 2 --proxy-headers --forwarded-allow-ips 127.0.0.1`,
      interpreter: 'none',
      max_memory_restart: '700M',
      time: true,
    },
    {
      // Deletes old logins and makes the new invoices. 00:30 UTC is 6.00 am in Sri Lanka.
      name: 'muscle-beast-daily',
      cwd: path.join(root, 'backend'),
      script: python,
      args: '-m app.cli clean-up',
      interpreter: 'none',
      cron_restart: '30 0 * * *',
      autorestart: false,
      time: true,
    },
    {
      // A copy of the database every night. 21:00 UTC is 2.30 am in Sri Lanka.
      name: 'muscle-beast-backup',
      script: path.join(root, 'scripts/backup-server.sh'),
      interpreter: 'bash',
      cron_restart: '0 21 * * *',
      autorestart: false,
      time: true,
    },
  ],
}
