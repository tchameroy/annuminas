# PostgreSQL

PostgreSQL provides shared relational database services for applications and internal services within Annuminas.

The PostgreSQL host is managed through Ansible, including package installation, service configuration, network access policy, and database provisioning.

## Host

| Host       | Purpose                           |
| ---------- | --------------------------------- |
| `mazarbul` | Shared PostgreSQL database server |

`mazarbul` is an Ubuntu virtual machine managed through the standard Annuminas base configuration.

## Architecture

PostgreSQL is installed directly on the host using the Ubuntu PostgreSQL packages.

The deployment is separated into two Ansible roles:

* `postgres` manages the PostgreSQL server installation and configuration.
* `postgres_db` provides generic database and role provisioning.

Application schemas and migrations are not managed by Annuminas. They remain the responsibility of the applications consuming PostgreSQL.

## PostgreSQL Server

The server is deployed with:

```bash
ansible-playbook postgres.yaml
```

The `postgres` role:

* Installs PostgreSQL and PostgreSQL contrib packages.
* Enables and starts the PostgreSQL service.
* Deploys Annuminas managed PostgreSQL configuration.
* Manages PostgreSQL client authentication policy.
* Allows configuration to be changed through Ansible variables.

PostgreSQL uses the standard Ubuntu configuration hierarchy:

```text
/etc/postgresql/<version>/main/
├── postgresql.conf
├── pg_hba.conf
└── conf.d/
    └── annuminas.conf
```

The package supplied `postgresql.conf` remains managed by Ubuntu/PostgreSQL.

Annuminas places its configuration overrides in:

```text
conf.d/annuminas.conf
```

This avoids replacing the upstream configuration while keeping Annuminas specific settings declarative and version controlled.

The `pg_hba.conf` authentication policy is managed directly by Ansible.

## Network Access

PostgreSQL listens on TCP port `5432`.

Remote database access is restricted through `pg_hba.conf` to explicitly configured networks. The current configuration permits connections over the Annuminas Tailscale network.

Authentication for remote PostgreSQL clients uses:

```text
scram-sha-256
```

Applications should connect to PostgreSQL over Tailscale rather than relying on the physical LAN address of the database server.

## Database Provisioning

Databases and PostgreSQL login roles can be provisioned using the generic `postgres_db` role:

```bash
ansible-playbook postgres_db.yaml
```

Database definitions are supplied separately from the role so the role contains no application specific configuration.

The provisioning role creates:

* PostgreSQL login roles.
* PostgreSQL databases.
* Database ownership relationships.

It does not create application tables, schemas, migrations, or application data.

Those remain owned by the consuming application.

## Secrets

Database credentials must not be stored as plaintext in the repository.

Sensitive PostgreSQL provisioning variables are encrypted using SOPS according to the repository's existing secrets management conventions.

Decrypted database credentials should not be written to the managed PostgreSQL host as configuration files.

Ansible tasks handling database passwords should use `no_log: true` to prevent sensitive values from appearing in playbook output.

## Validation

Check the PostgreSQL service:

```bash
sudo systemctl status postgresql
```

Check PostgreSQL clusters:

```bash
pg_lsclusters
```

A healthy cluster should report a status of:

```text
online
```

Check the configured listener:

```bash
sudo ss -lntp | grep 5432
```

Inspect active PostgreSQL configuration:

```bash
sudo -u postgres psql -c "SHOW config_file;"
sudo -u postgres psql -c "SHOW hba_file;"
sudo -u postgres psql -c "SHOW listen_addresses;"
sudo -u postgres psql -c "SHOW port;"
```

Check for configuration parsing errors:

```bash
sudo -u postgres psql -c "
SELECT sourcefile, sourceline, name, setting, error
FROM pg_file_settings
WHERE error IS NOT NULL;
"
```

A healthy configuration should return zero rows.

## PostgreSQL Administration

Enter the PostgreSQL administrative shell:

```bash
sudo -u postgres psql
```

List PostgreSQL roles:

```text
\du
```

List databases:

```text
\l
```

List databases with additional information:

```text
\l+
```

Exit:

```text
\q
```

## Remote Connectivity

From an authorized Tailscale connected host, basic TCP connectivity can be tested with:

```bash
nc -vz mazarbul 5432
```

Application authentication can be validated with:

```bash
psql -h mazarbul -U <user> -d <database>
```

A successful connection confirms DNS resolution, Tailscale connectivity, PostgreSQL network configuration, `pg_hba.conf` authorization, and PostgreSQL authentication.

## Ownership Boundary

Annuminas owns:

* PostgreSQL package installation.
* PostgreSQL server configuration.
* PostgreSQL service lifecycle.
* Network authentication policy.
* Generic database and role provisioning.
* Host level PostgreSQL operations.

Consuming applications own:

* Application schemas.
* Database migrations.
* Tables and indexes.
* Application specific database configuration.
* Data lifecycle and application behavior.

This separation keeps the shared PostgreSQL infrastructure reusable without coupling Annuminas to the implementation details of individual applications.
