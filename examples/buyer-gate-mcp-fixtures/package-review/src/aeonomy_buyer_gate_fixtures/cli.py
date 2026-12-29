"""Synchronous entry point for the unchanged local stdio fixture server."""
import asyncio
from .sdk_adapter import main

def run():
    asyncio.run(main())
