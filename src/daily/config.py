import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path


CONFIG_DIR = os.path.expanduser('~/.daily')
CONFIG_PATH = os.path.join(CONFIG_DIR, 'config.toml')


@dataclass
class Config:
    default_project: str = 'general'
    prompt_limit: int = 5
    status_limit: int = 3
    display_color: bool = False


def load_config() -> Config:
    path = Path(CONFIG_PATH)
    if not path.is_file():
        return Config()
    with open(path, 'rb') as f:
        data = tomllib.load(f)
    return Config(
        default_project=data.get('default_project', 'general'),
        prompt_limit=data.get('prompt_limit', 5),
        status_limit=data.get('status_limit', 3),
        display_color=data.get('display_color', False),
    )
