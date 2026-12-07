from abc import ABC, abstractmethod
from typing import Any


class BaseSkill(ABC):
    """
    Classe de base pour tous les Agent Skills.
    """

    name: str = "base_skill"
    description: str = "Base class for agent skills"

    @abstractmethod
    def execute(self, **kwargs: Any) -> dict[str, Any]:
        """
        Execute the skill and return its result.
        """
        pass
