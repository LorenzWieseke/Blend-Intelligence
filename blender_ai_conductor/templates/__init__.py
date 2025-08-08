"""
Templates Module - Pre-built Scene Templates
===========================================

Contains pre-built scene templates for common use cases.
"""

from . import scene_templates

def register():
    """Register template components"""
    scene_templates.register()

def unregister():
    """Unregister template components"""
    scene_templates.unregister()
