# Example: docker

A pyinfra port of the [`geerlingguy.docker`](https://github.com/geerlingguy/ansible-role-docker)
Ansible role, the most-downloaded role on Ansible Galaxy. It installs Docker CE,
configures the daemon, manages the service, and adds users to the `docker` group.

It looks like:

+ `inventories/docker.py` - inventory pointing at the Docker test container
+ `deploy.py` - entrypoint that creates a user and calls `install_docker(...)`
+ `tasks/docker.py` - the reusable `install_docker(...)` deploy

## Usage

`install_docker(...)` is a reusable `@deploy`. Import it and call it with the
options you need:

```python
from tasks.docker import install_docker

install_docker(
    users=["deploy"],
    daemon_options={"log-driver": "json-file"},
)
```

## Options

Keyword arguments map to the Ansible role variables:

| argument | default | role variable |
|----------|---------|---------------|
| `edition` | `"ce"` | `docker_edition` |
| `packages` | default set (below) | `docker_packages` |
| `package_state` | `"present"` | `docker_packages_state` |
| `remove_obsolete` | `True` | uninstall-old-versions step |
| `add_repo` | `True` | `docker_add_repo` |
| `apt_release_channel` | `"stable"` | `docker_apt_release_channel` |
| `install_compose_plugin` | `True` | `docker_install_compose_plugin` |
| `daemon_options` | `None` | `docker_daemon_options` |
| `users` | `()` | `docker_users` |
| `service_manage` | `True` | `docker_service_manage` |
| `service_state` | `"started"` | `docker_service_state` |
| `service_enabled` | `True` | `docker_service_enabled` |

`package_state` accepts `"present"`, `"latest"`, or `"absent"`. The default
package set is `docker-<edition>`, `docker-<edition>-cli`, `containerd.io`,
`docker-buildx-plugin`, plus `docker-compose-plugin` when `install_compose_plugin`
is `True`. Setting `daemon_options` writes `/etc/docker/daemon.json` and restarts
Docker when it changes.

## Platform support

+ Debian / Ubuntu (apt) - covered by CI.
+ RHEL family: Fedora, CentOS, Rocky, AlmaLinux, RHEL (dnf) - best effort, not
  covered by CI.

Not ported (the role supports them, this example keeps it focused): the
standalone `docker-compose` binary download (the `docker compose` plugin replaces
it), Enterprise Edition repo auth, openSUSE, and rootless mode.

## Run the test deploy

```sh
# Start the Docker test container
./docker-start.sh

# Run pyinfra against it
uv run pyinfra inventories/docker.py deploy.py

# Delete the Docker container and network
./docker-stop.sh
```
