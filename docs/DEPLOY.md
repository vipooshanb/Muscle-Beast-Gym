# Put the app on the AWS server

The server: Amazon Linux 2023, user `ec2-user`.

On the server, **Nginx** serves the website and passes `/api` to the API. **PM2** keeps the API running, restarts it after a
crash or a reboot, and runs the daily jobs. **MySQL** is on the same server.

**No domain yet?** Use a free address made from the server's IP: `13.201.22.233` becomes `13-201-22-233.sslip.io`. It points
at your server by itself, nothing to buy or set up, and it can have HTTPS. HTTPS is needed: without it logins do not stay
signed in, and phones do not allow the camera for QR scanning. Later, switch to a real domain (last part).

Do the parts in order. Each code block is one command: run it, wait until it finishes, then run the next.
`Mac` means the Terminal on your MacBook. `Server` means after you have logged in with `ssh`.

## Part 1. Fix the server's address (AWS website)

Do this first: the address changes every time the server stops and starts, and the demo address is made from it.

1. EC2, **Elastic IPs**, **Allocate Elastic IP address**, Allocate.
2. Select it, **Actions**, **Associate Elastic IP address**, choose your instance, Associate.
3. Write down the new address. Below, **IP** means this address, like `13.201.22.233`, and **ADDRESS** means the same with
   dashes and `.sslip.io`, like `13-201-22-233.sslip.io`.

Then open the ports: your instance, **Security** tab, the security group, **Edit inbound rules**:

| Type | Port | Source |
|---|---|---|
| SSH | 22 | My IP |
| HTTP | 80 | Anywhere (0.0.0.0/0) |
| HTTPS | 443 | Anywhere (0.0.0.0/0) |

## Part 2. Put the code on GitHub (Mac)

The project is already a Git repository connected to `github.com/vipooshanb/Muscle-Beast-Gym`.
`.env`, backups and `.pem` files are ignored, so no password goes to GitHub.

```bash
cd ~/Desktop/gym
```

```bash
git add -A
```

```bash
git commit -m "Server setup: PM2, Nginx, backups, demo mode"
```

```bash
git push origin main
```

Keep the repository **private** on GitHub (Settings, General, Danger zone, Change visibility).

## Part 3. Install the programs (Server)

Log in. Use your IP:

```bash
ssh -i ~/.ssh/production-server.pem ec2-user@13.201.22.233
```

```bash
sudo dnf update -y
```

```bash
sudo dnf install -y git nginx rsync python3.12 python3.12-pip augeas-libs
```

MySQL 8.4 from MySQL's own repository:

```bash
sudo rpm --import https://repo.mysql.com/RPM-GPG-KEY-mysql-2023
```

```bash
sudo dnf install -y https://dev.mysql.com/get/mysql84-community-release-el9-1.noarch.rpm
```

```bash
sudo dnf install -y mysql-community-server
```

```bash
sudo systemctl enable --now mysqld nginx
```

Node 22 and PM2:

```bash
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
```

```bash
source ~/.bashrc && nvm install 22
```

```bash
npm install -g pm2
```

Check that everything is there. Each line should print a version:

```bash
python3.12 --version && node --version && pm2 --version && mysql --version && nginx -v
```

## Part 4. Create the database (Server)

MySQL made a temporary password for its `root` user. See it with:

```bash
sudo grep 'temporary password' /var/log/mysqld.log
```

Make two strong passwords, one for `root` and one for the app, and **save both in your password manager**.
MySQL wants a capital letter, a small letter, a number and a sign in each; these have all four, and nothing that breaks
the settings file:

```bash
echo "Mb_$(openssl rand -hex 16)"; echo "Mb_$(openssl rand -hex 16)"
```

Log in with the temporary password:

```bash
mysql -uroot -p
```

Then type these lines inside MySQL. Put your two new passwords in place of `ROOT_PASSWORD` and `APP_PASSWORD`:

```sql
ALTER USER 'root'@'localhost' IDENTIFIED BY 'ROOT_PASSWORD';
CREATE DATABASE muscle_beast CHARACTER SET utf8mb4;
CREATE USER 'gym'@'127.0.0.1' IDENTIFIED BY 'APP_PASSWORD';
GRANT ALL ON muscle_beast.* TO 'gym'@'127.0.0.1';
exit
```

## Part 5. Get the code (Server)

The repository is private, so the server needs its own key to read it.

```bash
ssh-keygen -t ed25519 -N "" -f ~/.ssh/github -C "muscle-beast-server"
```

```bash
cat ~/.ssh/github.pub
```

Copy what it prints. On GitHub: the repository, **Settings**, **Deploy keys**, **Add deploy key**. Paste it, leave
"Allow write access" off, and save. Then:

```bash
printf 'Host github.com\n  IdentityFile ~/.ssh/github\n' >> ~/.ssh/config && chmod 600 ~/.ssh/config
```

```bash
git clone git@github.com:vipooshanb/Muscle-Beast-Gym.git ~/muscle-beast
```

Type `yes` when it asks about github.com.

## Part 6. Set up the backend (Server)

```bash
cd ~/muscle-beast/backend && python3.12 -m venv .venv && .venv/bin/python -m pip install -r requirements.lock
```

Make the settings file. It is in **demo** mode: as safe as the live system, but with sample members and payments, so the gym
owner sees a full system. The command puts two new secret keys in it:

```bash
cat > .env <<EOF
ENVIRONMENT=demo
DEMO_DATA=true
DATABASE_URL=mysql+pymysql://gym:APP_PASSWORD@127.0.0.1:3306/muscle_beast?charset=utf8mb4
SECRET_KEY=$(openssl rand -hex 32)
JWT_SECRET=$(openssl rand -hex 32)
CORS_ORIGINS=
EOF
```

```bash
chmod 600 .env && nano .env
```

In nano, replace `APP_PASSWORD` with the app password from Part 4. Save with `Ctrl+O`, `Enter`, then leave with `Ctrl+X`.

Make the keys for notifications on phones, and add them to the settings file:

```bash
.venv/bin/python -m app.cli vapid | tail -2 >> .env
```

Never change these two keys later: every phone would stop getting notifications until it turns them on again.

Make the tables, the gym, both branches and the prices, then add the sample members:

```bash
.venv/bin/python -m app.cli migrate && .venv/bin/python -m app.cli seed
```

It should end with `Sample data added.`

## Part 7. Build the website (Server)

```bash
cd ~/muscle-beast/frontend && npm ci && npx vite build
```

```bash
sudo mkdir -p /var/www/musclebeast && sudo rsync -a --delete dist/ /var/www/musclebeast/
```

## Part 8. Start with PM2 (Server)

```bash
cd ~/muscle-beast && pm2 start deploy/pm2/ecosystem.config.cjs
```

```bash
pm2 save
```

```bash
pm2 startup
```

`pm2 startup` prints one command that starts with `sudo env PATH=...`. Copy that line and run it. Now PM2, and the app,
start by themselves after a reboot.

```bash
curl http://127.0.0.1:8000/api/health
```

It should print `{"status":"ok"}`.

## Part 9. Connect Nginx with your demo address (Server)

Put your ADDRESS in the first command, then run them one by one:

```bash
ADDRESS=13-201-22-233.sslip.io
```

```bash
sed "s/musclebeastgym.lk www.musclebeastgym.lk/$ADDRESS/" ~/muscle-beast/deploy/nginx/musclebeast.conf | sudo tee /etc/nginx/conf.d/musclebeast.conf > /dev/null
```

```bash
sudo nginx -t && sudo systemctl reload nginx
```

`http://13-201-22-233.sslip.io` (your ADDRESS) now shows the website.

## Part 10. HTTPS (Server)

```bash
sudo python3.12 -m venv /opt/certbot && sudo /opt/certbot/bin/pip install certbot certbot-nginx
```

```bash
sudo ln -sf /opt/certbot/bin/certbot /usr/bin/certbot
```

```bash
sudo certbot --nginx -d $ADDRESS
```

If you logged out since Part 9, run the `ADDRESS=...` line again first. Certbot asks for your email and to accept its terms.
Choose to redirect HTTP to HTTPS. Then let it renew by itself:

```bash
echo "0 3 * * * root /opt/certbot/bin/certbot renew -q --deploy-hook 'systemctl reload nginx'" | sudo tee /etc/cron.d/certbot
```

## Part 11. Show the demo

Open `https://13-201-22-233.sslip.io` (your ADDRESS). The password for all sample logins is `gym-demo-2026`:

| Who | Log in with | Opens |
|---|---|---|
| Owner | `owner@musclebeast.test` | Admin portal |
| Reception | `reception@musclebeast.test` | Reception portal |
| Member | `070 000 0001` | Member portal (best on a phone) |

**Install it on a phone:** on Android in Chrome, the member portal shows **Install**. On an iPhone in Safari, tap Share,
then **Add to Home Screen**, and open it from the icon. Then tap **Turn on** under Notifications, and **Send a test**.
On iPhones notifications work only in the installed app (iOS 16.4 or newer).

Good things to show: the website on a phone, **Register now**, the member's QR code, scanning it in **QR Access**, taking a
payment and watching the QR code change, and **Settings, Portal access** to turn parts on and off.

These logins are in the code, so anyone who knows them can open the demo. Only sample data is there, never real members.

## From demo to real use

When the gym says yes, start clean: the sample members must not mix with real ones.

1. Buy the domain, and add two **A records**, `@` and `www`, with your Elastic IP.
2. On the server, in `~/muscle-beast/backend/.env`, set `ENVIRONMENT=production` and `DEMO_DATA=false`.
3. Empty the database and set it up again, then create the owner's real login:

```bash
mysql -uroot -p -e "DROP DATABASE muscle_beast; CREATE DATABASE muscle_beast CHARACTER SET utf8mb4;"
```

```bash
cd ~/muscle-beast/backend && .venv/bin/python -m app.cli migrate
```

```bash
.venv/bin/python -m app.cli create-owner owner@musclebeastgym.lk "Owner Name"
```

4. Run Part 9 and Part 10 again with the domain:

```bash
sudo cp ~/muscle-beast/deploy/nginx/musclebeast.conf /etc/nginx/conf.d/musclebeast.conf && sudo nginx -t && sudo systemctl reload nginx
```

```bash
sudo certbot --nginx -d musclebeastgym.lk -d www.musclebeastgym.lk
```

```bash
pm2 reload all --update-env
```

## Every update after that

On your Mac, commit and push. Then on the server:

```bash
~/muscle-beast/scripts/deploy.sh
```

It pulls the code, installs what changed, updates the tables, builds the website and restarts the API.

## Useful commands (Server)

| What | Command |
|---|---|
| Is everything running? | `pm2 status` |
| Live log of the API | `pm2 logs muscle-beast-api` |
| Restart the API | `pm2 reload muscle-beast-api` |
| Make a backup now | `~/muscle-beast/scripts/backup-server.sh` |
| See the backups | `ls -lh ~/backups` |
| Nginx errors | `sudo tail -50 /var/log/nginx/error.log` |

Backups stay on the server for 14 days. Copy them to your Mac now and then, from the Mac (use your IP):

```bash
scp -i ~/.ssh/production-server.pem "ec2-user@13.201.22.233:backups/*.sql.gz" ~/Desktop/
```
