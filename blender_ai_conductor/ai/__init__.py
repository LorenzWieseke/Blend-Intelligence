"""
AI Module - Artificial Intelligence Integration
==============================================

Core AI functionality including providers, command processing, and context management.
"""

from . import providers
from . import commands
from . import context

def register():
    """Register AI components"""
    providers.register()
    commands.register()
    context.register()

def unregister():
    """Unregister AI components"""
    context.unregister()
    commands.unregister()
    providers.unregister()
