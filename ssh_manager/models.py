"""Connection metadata and input validation."""

from dataclasses import asdict, dataclass
from pathlib import Path
import uuid


@dataclass
class Connection:
    identifier: str
    name: str
    hostname: str
    username: str
    port: int = 22
    group: str = "Personal"
    key_path: str = ""
    favorite: bool = False

    @classmethod
    def create(cls) -> "Connection":
        return cls(identifier=str(uuid.uuid4()), name="", hostname="", username="")

    def validate(self) -> None:
        if not self.name.strip():
            raise ValueError("Enter a connection name.")
        if not self.hostname or self.hostname.startswith("-"):
            raise ValueError("Enter a valid hostname or IP address.")
        for character in self.hostname:
            if character.isspace() or character in "/@\\":
                raise ValueError("The address must contain only a hostname or IP, without a username or URL.")
        if not self.username or self.username.startswith("-"):
            raise ValueError("Enter a valid SSH username.")
        for character in self.username:
            if character.isspace() or character in "@/\\":
                raise ValueError("The username cannot contain spaces, @, or slashes.")
        if not 1 <= self.port <= 65535:
            raise ValueError("The port must be between 1 and 65535.")
        if self.key_path and not Path(self.key_path).expanduser().is_file():
            raise ValueError("The selected private key file does not exist.")

    def to_dictionary(self) -> dict:
        return asdict(self)
