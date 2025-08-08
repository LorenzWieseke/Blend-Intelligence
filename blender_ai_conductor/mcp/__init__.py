"""
MCP Module - Model Context Protocol Implementation
================================================

Core MCP (Model Context Protocol) implementation for AI communication.
"""

from . import client
from . import server
from . import protocol

def register():
    """Register MCP components"""
    client.register()
    server.register()
    protocol.register()

def unregister():
    """Unregister MCP components"""
    protocol.unregister()
    server.unregister()
    client.unregister()
