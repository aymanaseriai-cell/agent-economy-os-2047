"""Start fixed official SDK stdio wrapper."""
import asyncio
from .sdk_adapter import main

asyncio.run(main())
