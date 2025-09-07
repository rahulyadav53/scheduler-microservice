import asyncpg
import logging
from typing import Optional, Dict, Any, List

from src.repositories.IDbConnection import IDbConnection


class PostgreSQLConnection(IDbConnection):
    """PostgreSQL database connection implementation"""

    def __init__(self, settings):
        self.settings = settings
        self._pool: Optional[asyncpg.Pool] = None
        self.logger = logging.getLogger(__name__)
        self._is_connected = False

    async def connect(self) -> None:
        try:
            if self._is_connected:
                self.logger.warning("Database already connected")
                return
                
            self._pool = await asyncpg.create_pool(
                self.settings.database_url,
                min_size=self.settings.min_pool_size,
                max_size=self.settings.max_pool_size,
                command_timeout=self.settings.command_timeout
            )
            self._is_connected = True
            self.logger.info("Database connection pool created successfully")
            
            await self._test_connection()
            
        except Exception as e:
            self.logger.error(f"Failed to create database connection pool: {e}")
            self._is_connected = False
            raise ConnectionError(f"Database connection failed: {e}")

    async def disconnect(self) -> None:
        try:
            if self._pool:
                await self._pool.close()
                self.logger.info("Database connection pool closed")
            self._is_connected = False
            self._pool = None
        except Exception as e:
            self.logger.error(f"Error closing database connection: {e}")
            raise

    async def execute_query(
            self,
            query: str,
            *args: Any
    ) -> List[Dict[str, Any]]:
        await self._ensure_connected()
        
        if not query.strip().upper().startswith('SELECT'):
            raise ValueError("execute_query should only be used for SELECT statements")

        try:
            async with self._pool.acquire() as connection:
                self.logger.debug(f"Executing query: {query} with args: {args}")
                rows = await connection.fetch(query, *args)
                result = [dict(row) for row in rows]
                self.logger.debug(f"Query returned {len(result)} rows")
                return result
                
        except asyncpg.PostgresError as e:
            self.logger.error(f"PostgreSQL error in query execution: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error in query execution: {e}")
            raise

    async def execute_command(
            self,
            command: str,
            *args: Any
    ) -> int:
        await self._ensure_connected()
        
        command_upper = command.strip().upper()
        if not any(command_upper.startswith(cmd) for cmd in ['INSERT', 'UPDATE', 'DELETE']):
            raise ValueError("execute_command should only be used for INSERT/UPDATE/DELETE statements")

        try:
            async with self._pool.acquire() as connection:
                self.logger.debug(f"Executing command: {command} with args: {args}")
                result = await connection.execute(command, *args)
                
                # Extract number of affected rows from result string
                affected_rows = int(result.split()[-1])
                self.logger.debug(f"Command affected {affected_rows} rows")
                return affected_rows
                
        except asyncpg.PostgresError as e:
            self.logger.error(f"PostgreSQL error in command execution: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error in command execution: {e}")
            raise

    async def execute_single(
            self,
            query: str,
            *args: Any
    ) -> Optional[Dict[str, Any]]:
        await self._ensure_connected()

        try:
            async with self._pool.acquire() as connection:
                self.logger.debug(f"Executing single query: {query} with args: {args}")
                row = await connection.fetchrow(query, *args)
                result = dict(row) if row else None
                self.logger.debug(f"Single query returned: {result is not None}")
                return result
                
        except asyncpg.PostgresError as e:
            self.logger.error(f"PostgreSQL error in single query execution: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error in single query execution: {e}")
            raise

    async def _ensure_connected(self) -> None:
        if not self._is_connected or not self._pool:
            raise ConnectionError("Database not connected. Call connect() first.")

    async def _test_connection(self) -> None:
        try:
            async with self._pool.acquire() as connection:
                await connection.execute("SELECT 1")
                self.logger.info("Database connection test successful")
        except Exception as e:
            self.logger.error(f"Database connection test failed: {e}")
            raise

    @property
    def is_connected(self) -> bool:
        return self._is_connected and self._pool is not None