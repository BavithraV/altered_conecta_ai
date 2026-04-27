from azure.storage.blob.aio import BlobServiceClient
from azure.storage.blob import ContentSettings
from app.config import get_settings
import logging

logger = logging.getLogger(__name__)


class BlobRepository:
    def __init__(self):
        settings = get_settings()

        # ✅ Use connection string
        self.client = BlobServiceClient.from_connection_string(
            settings.BLOB_CONN_STR
        )

    async def upload_blob(
        self,
        container_name: str,
        blob_name: str,
        data: bytes,
        content_type: str = "application/octet-stream",
        metadata: dict | None = None,
    ) -> str:
        try:
            container_client = self.client.get_container_client(
                container_name
            )

            # ✅ Ensure container exists
            try:
                await container_client.get_container_properties()
            except Exception:
                await container_client.create_container()
                logger.info(f"Created container: {container_name}")

            blob_client = container_client.get_blob_client(blob_name)

            await blob_client.upload_blob(
                data,
                overwrite=True,
                content_settings=ContentSettings(
                    content_type=content_type
                ),
                metadata=metadata,
            )

            blob_url = blob_client.url
            logger.info(f"Uploaded blob: {blob_name}")
            return blob_url

        except Exception as e:
            logger.error(f"Blob upload failed: {e}")
            raise

    async def download_blob(self, container_name: str, blob_name: str) -> bytes:
        try:
            container_client = self.client.get_container_client(container_name)
            blob_client = container_client.get_blob_client(blob_name)

            stream = await blob_client.download_blob()
            data = await stream.readall()

            return data
        except Exception as e:
            logger.error(f"Blob download failed: {e}")
            raise

    async def delete_blob(self, container_name: str, blob_name: str):
        try:
            container_client = self.client.get_container_client(container_name)
            blob_client = container_client.get_blob_client(blob_name)

            await blob_client.delete_blob()
        except Exception as e:
            logger.error(f"Blob delete failed: {e}")
            raise

    async def close(self):
        await self.client.close()