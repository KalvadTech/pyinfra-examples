import io
import json

from pyinfra import host
from pyinfra.api import deploy
from pyinfra.facts.server import Arch, LinuxDistribution
from pyinfra.operations import apt, dnf, files, server, systemd

# Packages the role removes before installing Docker CE.
# https://docs.docker.com/engine/install/#uninstall-old-versions
OBSOLETE_PACKAGES_DEB = [
    "docker",
    "docker.io",
    "docker-engine",
    "docker-doc",
    "docker-compose",
    "docker-compose-v2",
    "podman-docker",
    "containerd",
    "runc",
]
OBSOLETE_PACKAGES_RPM = [
    "docker",
    "docker-client",
    "docker-client-latest",
    "docker-common",
    "docker-latest",
    "docker-latest-logrotate",
    "docker-logrotate",
    "docker-engine",
]

# `uname -m` -> the architecture name Docker's apt repo expects.
DPKG_ARCH = {
    "x86_64": "amd64",
    "aarch64": "arm64",
    "armv7l": "armhf",
}


def _default_packages(edition, install_compose_plugin):
    packages = [
        f"docker-{edition}",
        f"docker-{edition}-cli",
        "containerd.io",
        "docker-buildx-plugin",
    ]
    if install_compose_plugin:
        packages.append("docker-compose-plugin")
    return packages


@deploy("Install Docker")
def install_docker(
    edition="ce",
    packages=None,
    package_state="present",
    remove_obsolete=True,
    add_repo=True,
    apt_release_channel="stable",
    install_compose_plugin=True,
    daemon_options=None,
    users=(),
    service_manage=True,
    service_state="started",
    service_enabled=True,
):
    """Install and configure Docker, a pyinfra port of the geerlingguy.docker role.

    Supports Debian/Ubuntu (apt) and the RHEL family (dnf). Keyword arguments
    mirror the role's variables, see the README for the full mapping.
    """

    if packages is None:
        packages = _default_packages(edition, install_compose_plugin)

    distro = host.get_fact(LinuxDistribution)
    meta = distro["release_meta"]
    distro_id = (meta.get("ID") or "").lower()
    id_like = (meta.get("ID_LIKE") or "").lower()

    if distro_id in ("debian", "ubuntu") or "debian" in id_like:
        _setup_debian(
            packages=packages,
            package_state=package_state,
            remove_obsolete=remove_obsolete,
            add_repo=add_repo,
            apt_release_channel=apt_release_channel,
            distro_id=distro_id,
            codename=meta.get("VERSION_CODENAME") or meta.get("CODENAME"),
        )
    elif distro_id in ("centos", "rhel", "fedora", "rocky", "almalinux") or any(
        name in id_like for name in ("rhel", "fedora", "centos")
    ):
        _setup_redhat(
            packages=packages,
            package_state=package_state,
            remove_obsolete=remove_obsolete,
            add_repo=add_repo,
            distro_id=distro_id,
        )
    else:
        raise NotImplementedError(
            "This example only supports Debian/Ubuntu and RHEL-family hosts, "
            f"not {distro.get('name')!r}"
        )

    daemon_op = _configure_daemon(daemon_options)

    if service_manage:
        systemd.service(
            name="Ensure the docker service is in the desired state",
            service="docker",
            running=service_state == "started",
            enabled=service_enabled,
            restarted=daemon_op.did_change if daemon_op is not None else False,
        )

    for user in users:
        server.user(
            name=f"Add {user} to the docker group",
            user=user,
            groups=["docker"],
            append=True,
        )


def _setup_debian(
    packages, package_state, remove_obsolete, add_repo, apt_release_channel, distro_id, codename
):
    if remove_obsolete:
        apt.packages(
            name="Remove obsolete Docker packages",
            packages=OBSOLETE_PACKAGES_DEB,
            present=False,
        )

    apt.packages(
        name="Install repository prerequisites",
        packages=["ca-certificates", "curl"],
        update=True,
        cache_time=3600,
    )

    if add_repo:
        # Docker only publishes apt repos for "ubuntu" and "debian".
        repo_distro = "ubuntu" if "ubuntu" in distro_id else "debian"

        files.directory(
            name="Ensure /etc/apt/keyrings exists",
            path="/etc/apt/keyrings",
            mode="0755",
        )
        files.download(
            name="Download the Docker apt GPG key",
            src=f"https://download.docker.com/linux/{repo_distro}/gpg",
            dest="/etc/apt/keyrings/docker.asc",
            mode="0644",
        )

        arch_raw = host.get_fact(Arch)
        arch = DPKG_ARCH.get(arch_raw, arch_raw)
        apt.repo(
            name="Add the Docker apt repository",
            src=(
                f"deb [arch={arch} signed-by=/etc/apt/keyrings/docker.asc] "
                f"https://download.docker.com/linux/{repo_distro} {codename} {apt_release_channel}"
            ),
            filename="docker",
        )

    apt.packages(
        name="Install Docker packages",
        packages=packages,
        present=package_state != "absent",
        latest=package_state == "latest",
        update=True,
    )


def _setup_redhat(packages, package_state, remove_obsolete, add_repo, distro_id):
    if remove_obsolete:
        dnf.packages(
            name="Remove obsolete Docker packages",
            packages=OBSOLETE_PACKAGES_RPM,
            present=False,
        )

    if add_repo:
        if distro_id == "fedora":
            repo_distro = "fedora"
        elif distro_id == "rhel":
            repo_distro = "rhel"
        else:
            repo_distro = "centos"

        files.download(
            name="Download the Docker yum repository",
            src=f"https://download.docker.com/linux/{repo_distro}/docker-ce.repo",
            dest="/etc/yum.repos.d/docker-ce.repo",
            mode="0644",
        )

    dnf.packages(
        name="Install Docker packages",
        packages=packages,
        present=package_state != "absent",
        latest=package_state == "latest",
        update=True,
    )


def _configure_daemon(daemon_options):
    if not daemon_options:
        return None

    files.directory(
        name="Ensure /etc/docker exists",
        path="/etc/docker",
        mode="0755",
    )
    return files.put(
        name="Write Docker daemon.json",
        src=io.StringIO(json.dumps(daemon_options, indent=2, sort_keys=True) + "\n"),
        dest="/etc/docker/daemon.json",
        mode="0644",
    )
