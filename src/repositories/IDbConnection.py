from abc import abstractmethod, ABC
from typing import Any, Dict, List, Optional


class IDbConnection(ABC):
    """Interface for database connections"""

    @abstractmethod
    async def connect(self) -> None:
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        pass

    @abstractmethod
    async def execute_query(
            self,
            query: str,
            *args: Any
    ) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    async def execute_command(
            self,
            command: str,
            *args: Any
    ) -> int:
        pass

    @abstractmethod
    async def execute_single(
            self,
            query: str,
            *args: Any
    ) -> Optional[Dict[str, Any]]:
        pass

    @property
    @abstractmethod
    def is_connected(self) -> bool:
        pass