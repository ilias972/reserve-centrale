# Install it on your own server

This guide sets up a lasting installation for one organisation, on one Linux server, with Docker. To take a quick look first, use the [demo](../README.md#try-it): it needs no configuration and keeps nothing.

The application is still an experimental release. Read the [limitations](LIMITATIONS.md) before you rely on it.

## What you need

- A Linux server with Git and [Docker](https://docs.docker.com/engine/install/), with a 64-bit x86 or ARM processor. The application uses about 250 MB of memory at rest.
- To reach it from the internet: a domain name that points to the server, with ports 80 and 443 open. The HTTPS certificate is then created and renewed automatically.
- To use it only inside your building: the fixed address of the server on your local network, such as `192.168.1.20`.

## Install

Replace `stock.example.org` with your domain name or the server's address, and `Europe/Paris` with your [time zone](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones).

```sh
git clone https://github.com/ilias972/reserve-centrale.git
cd reserve-centrale
git switch --detach v0.4.0
cd deploy
./setup.sh stock.example.org Europe/Paris
docker compose up -d
```

`setup.sh` creates the file `deploy/.env` with new random secrets. The last command downloads the application and returns when it is ready. Then create the manager account:

```sh
docker compose run --rm tools bootstrap_admin --username manager --display-name "Stock manager" --confirm
```

It shows a temporary password once. Open `https://stock.example.org`, sign in within 24 hours and choose your own password. You can then add departments, items and the other accounts from the menu.

Run every command below from the `deploy` folder.

### On a local network

Without a domain name, the server makes its own certificate and browsers show a warning. To remove it, copy the certificate of the server and install it as a trusted authority on each device:

```sh
docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt .
```

### Behind your own reverse proxy

If another program already uses ports 80 and 443, add these lines to `deploy/.env`, then run `docker compose up -d`:

```dotenv
SITE_SCHEME=http
HTTP_PORT=127.0.0.1:8080
HTTPS_PORT=127.0.0.1:8443
TRUSTED_PROXIES=172.16.0.0/12
```

Point your proxy to `http://127.0.0.1:8080`. It must provide HTTPS and send the `Host`, `X-Forwarded-For` and `X-Forwarded-Proto` headers. `172.16.0.0/12` covers a proxy on the same machine; if yours runs elsewhere, give its address and publish the port where it can reach it.

## Back up

```sh
./backup.sh
```

This saves the database and the photos in `deploy/backups/<date>`, while the application keeps running. Copy that folder and `deploy/.env` to another machine: both contain private data. For a backup every night at 3:00, add this line to the server's crontab, with the right path:

```
0 3 * * * /srv/reserve-centrale/deploy/backup.sh
```

## Restore

```sh
./restore.sh backups/2027-01-31-030000
```

The script checks that the backup is intact, asks for confirmation, puts back the database and the photos, signs everyone out and checks the result. It does not delete the data from before: it keeps that database under the name shown at the end. If the backup is damaged, nothing changes.

To move to a new server, or to recover from a lost one, install the application there first, then restore the backup. Use the version that made the backup, or a newer one.

## Update

Read the [release notes](https://github.com/ilias972/reserve-centrale/releases) and make a backup. Then, with the number of the new version:

```sh
git fetch --tags
git switch --detach v0.5.0
docker compose pull
docker compose up -d
```

The database is updated when the application starts. To go back, switch to the previous version and restore the backup.

About once a month, also run the last two commands without changing the version. They install the security fixes for PostgreSQL, Caddy and Python.

### Use your own build

GitHub builds the image from the code of each release and publishes it as `ghcr.io/ilias972/reserve-centrale`. To build it on your server instead, for example with your own changes, run this command before `docker compose up -d` and leave out `docker compose pull`:

```sh
docker compose build --pull
```

## Everyday commands

| To… | Run |
|---|---|
| See if everything runs | `docker compose ps` |
| Read the latest messages | `docker compose logs --tail 100 web` |
| Check that the stock data is consistent | `docker compose run --rm tools check_consistency` |
| Stop the application and keep the data | `docker compose down` |

`docker compose down --volumes` deletes all the data. Do not use it on a real installation.

If the manager can no longer sign in, replace the account from the server. The old one is deactivated and its history is kept:

```sh
docker compose run --rm tools bootstrap_admin --username manager2 --display-name "Stock manager" \
  --replace manager --reason "Password lost" --confirm
```

## What it does not do

- Email and Web Push stay off. Notifications appear inside the application.
- There is no monitoring and no automatic update.
- It runs on one server and has not been tested under heavy load.
- The security of the server itself remains your responsibility: system updates, firewall, access and copies of the backups.
