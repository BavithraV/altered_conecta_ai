import asyncpg
import logging
from datetime import datetime
from typing import Optional, List

logger = logging.getLogger(__name__)


class PostgresWriter:
    """Handles all PostgreSQL write operations for ingestion pipeline."""

    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        self._pool: Optional[asyncpg.Pool] = None

    async def _get_pool(self):
        """Create or reuse connection pool safely."""
        if self._pool is None or self._pool._closed:
            self._pool = await asyncpg.create_pool(
                self.connection_string,
                min_size=2,
                max_size=10,
                command_timeout=60,
            )
        return self._pool

    async def insert_file_metadata(
        self,
        upload_id: str,
        user_id: str,
        file_name: str,
        blob_url: str,
        blob_name: str,
        file_size_bytes: int,
        status: str,
        uploaded_at: datetime,
    ):
        """Insert or update initial file metadata record."""
        pool = await self._get_pool()

        async with pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute(
                    """
                    INSERT INTO file_ingestion (
                        upload_id,
                        user_id,
                        file_name,
                        blob_url,
                        blob_name,
                        file_size_bytes,
                        status,
                        uploaded_at
                    )
                    VALUES ($1,$2,$3,$4,$5,$6,$7,$8)
                    ON CONFLICT (upload_id)
                    DO UPDATE SET
                        status = EXCLUDED.status,
                        file_name = EXCLUDED.file_name,
                        blob_url = EXCLUDED.blob_url,
                        blob_name = EXCLUDED.blob_name,
                        file_size_bytes = EXCLUDED.file_size_bytes,
                        uploaded_at = EXCLUDED.uploaded_at,
                        updated_at = NOW()
                    """,
                    upload_id,
                    user_id,
                    file_name,
                    blob_url,
                    blob_name,
                    file_size_bytes,
                    status,
                    uploaded_at,
                )

        logger.info(f"Inserted/Updated file_ingestion for upload_id={upload_id}")

    async def update_ingestion_status(
        self,
        upload_id: str,
        status: str,
        row_count: Optional[int] = None,
        chunk_count: Optional[int] = None,
        column_names: Optional[List[str]] = None,
        domain_tags: Optional[List[str]] = None,
        error_message: Optional[str] = None,
        processing_started_at: Optional[datetime] = None,
        processing_completed_at: Optional[datetime] = None,
    ):
        """Update ingestion status and metadata after processing."""
        pool = await self._get_pool()

        async with pool.acquire() as conn:
            async with conn.transaction():

                # ✅ IMPORTANT: pass arrays directly (NO json.dumps)
                await conn.execute(
                    """
                    UPDATE file_ingestion SET
                        status = $2,
                        row_count = COALESCE($3, row_count),
                        chunk_count = COALESCE($4, chunk_count),
                        column_names = COALESCE($5, column_names),
                        domain_tags = COALESCE($6, domain_tags),
                        error_message = $7,
                        processing_started_at = COALESCE(
                            $8, processing_started_at
                        ),
                        processing_completed_at = $9,
                        updated_at = NOW()
                    WHERE upload_id = $1
                    """,
                    upload_id,
                    status,
                    row_count,
                    chunk_count,
                    column_names,   # ✅ LIST[str] → TEXT[]
                    domain_tags,    # ✅ LIST[str] → TEXT[]
                    error_message,
                    processing_started_at,
                    processing_completed_at,
                )

                # Insert ingestion log
                await conn.execute(
                    """
                    INSERT INTO ingestion_logs (
                        upload_id,
                        status,
                        message,
                        created_at
                    )
                    VALUES ($1, $2, $3, NOW())
                    """,
                    upload_id,
                    status,
                    error_message or f"Status changed to {status}",
                )

        logger.info(
            f"Ingestion status updated: upload_id={upload_id}, status={status}"
        )

    async def close(self):
        """Gracefully close pool."""
        if self._pool:
            await self._pool.close()
            logger.info("PostgreSQL pool closed")

# # functions/shared/postgres_writer.py
# import asyncpg
# import logging
# import json
# from datetime import datetime

# logger = logging.getLogger(__name__)


# class PostgresWriter:
#     """Handles all PostgreSQL write operations for ingestion pipeline."""

#     def __init__(self, connection_string: str):
#         self.connection_string = connection_string
#         self._pool = None

#     async def _get_pool(self):
#         if self._pool is None:
#             self._pool = await asyncpg.create_pool(
#                 self.connection_string, 
#                 min_size=2, 
#                 max_size=10
#             )
#         return self._pool

#     async def insert_file_metadata(
#         self,
#         upload_id: str,
#         user_id: str,
#         file_name: str,
#         blob_url: str,
#         blob_name: str,
#         file_size_bytes: int,
#         status: str,
#         uploaded_at: datetime,
#     ):
#         """Insert initial file metadata record."""
#         pool = await self._get_pool()
#         async with pool.acquire() as conn:
#             await conn.execute(
#                 """
#                 INSERT INTO file_ingestion (
#                     upload_id, user_id, file_name, blob_url, 
#                     blob_name, file_size_bytes, status, uploaded_at
#                 ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
#                 ON CONFLICT (upload_id) DO UPDATE SET
#                     status = EXCLUDED.status,
#                     uploaded_at = EXCLUDED.uploaded_at
#                 """,
#                 upload_id, user_id, file_name, blob_url,
#                 blob_name, file_size_bytes, status, uploaded_at,
#             )
#         logger.info(f"Inserted file_ingestion for upload_id={upload_id}")

#     async def update_ingestion_status(
#         self,
#         upload_id: str,
#         status: str,
#         row_count: int = None,
#         chunk_count: int = None,
#         column_names: list[str] = None,
#         domain_tags: list[str] = None,
#         error_message: str = None,
#         processing_started_at: datetime = None,
#         processing_completed_at: datetime = None,
#     ):
#         """Update ingestion status and metadata after processing."""
#         pool = await self._get_pool()
#         async with pool.acquire() as conn:
#             await conn.execute(
#                 """
#                 UPDATE file_ingestion SET
#                     status = $2,
#                     row_count = COALESCE($3, row_count),
#                     chunk_count = COALESCE($4, chunk_count),
#                     column_names = COALESCE($5, column_names),
#                     domain_tags = COALESCE($6, domain_tags),
#                     error_message = $7,
#                     processing_started_at = COALESCE(
#                         $8, processing_started_at
#                     ),
#                     processing_completed_at = $9,
#                     updated_at = NOW()
#                 WHERE upload_id = $1
#                 """,
#                 upload_id, status, row_count, chunk_count,
#                 json.dumps(column_names) if column_names else None,
#                 json.dumps(domain_tags) if domain_tags else None,
#                 error_message,
#                 processing_started_at, processing_completed_at,
#             )

#             # Insert ingestion log
#             await conn.execute(
#                 """
#                 INSERT INTO ingestion_logs (
#                     upload_id, status, message, created_at
#                 ) VALUES ($1, $2, $3, NOW())
#                 """,
#                 upload_id, status,
#                 error_message or f"Status changed to {status}",
#             )

#         logger.info(
#             f"Updated ingestion status: upload_id={upload_id}, "
#             f"status={status}"
#         )

#     async def close(self):
#         if self._pool:
#             await self._pool.close()