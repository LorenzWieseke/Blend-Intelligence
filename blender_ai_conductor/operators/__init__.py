"""
Operators Module - AI Conductor Add-on
=====================================

Contains all Blender operators for AI command execution and UI interaction.
"""

from . import ai_operators
from . import ui_operators  
from . import mcp_operators

def register():
    """Register all operators"""
    ai_operators.register()
    ui_operators.register()
    mcp_operators.register()

def unregister():
    """Unregister all operators"""
    mcp_operators.unregister()
    ui_operators.unregister()
    ai_operators.unregister()
