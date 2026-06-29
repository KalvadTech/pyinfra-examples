from pyinfra.operations import server

from tasks.docker import install_docker

# A user to demonstrate docker_users (membership of the docker group).
server.user(
    name="Create the deploy user",
    user="deploy",
)

install_docker(
    users=["deploy"],
    # vfs avoids overlay-on-overlay issues when running inside the test container.
    daemon_options={"log-driver": "json-file", "storage-driver": "vfs"},
)
