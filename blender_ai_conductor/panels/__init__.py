"""
Panels Module - AI Conductor Add-on
==================================

Contains all UI panels for the AI Conductor interface.
"""

from . import main_panel

def register():
    """Register all panels"""
    main_panel.register()

def unregister():
    """Unregister all panels"""
    main_panel.unregister()
