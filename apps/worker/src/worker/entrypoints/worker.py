"""Worker-Entrypoint: entdeckt Workflows und startet den Dauerdienst."""

import asyncio
import logging

import mistralai.workflows as workflows
from mistralai.workflows.client import get_mistral_client
from mistralai.workflows.core.auth import RunAs

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("worker")


async def main() -> None:
    # Verbindungscheck: Deployment-Client muss Modelle listen koennen.
    client = get_mistral_client(run_as=RunAs.DEPLOYMENT)
    await client.models.list_async()
    logger.info("Mistral-Client verbunden (RunAs.DEPLOYMENT)")

    workflow_classes = workflows.discover_all_workflows_in_package(
        "worker.workflows"
    )
    logger.info("Workflows entdeckt: %s", [w.__name__ for w in workflow_classes])
    await workflows.run_worker(workflow_classes)


if __name__ == "__main__":
    asyncio.run(main())
