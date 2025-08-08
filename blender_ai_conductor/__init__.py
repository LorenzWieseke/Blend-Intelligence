"""
Blender AI Conductor - Advanced MCP Add-on for AI-Controlled Scene Creation
================================================================

A next-generation Blender add-on that uses Model Context Protocol (MCP) to enable 
AI agents to control Blender through natural language commands.

Author: Blend Intelligence Team
Version: 1.0.0
Blender: 4.2.0+
"""

bl_info = {
    "name": "AI Conductor - Advanced MCP Integration",
    "author": "Blend Intelligence",
    "version": (1, 0, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar > AI Conductor",
    "description": "Advanced MCP integration for AI-controlled scene creation",
    "doc_url": "https://github.com/blend-intelligence/ai-conductor",
    "category": "Interface",
    "support": "COMMUNITY",
}

import bpy
from bpy.props import BoolProperty, StringProperty, EnumProperty
from bpy.types import AddonPreferences

# Import modules
from . import operators
from . import panels
from . import utils
from . import mcp
from . import ai

# Global registry for all classes
classes = []

def register_class(cls):
    """Register a class and add it to the global registry"""
    classes.append(cls)
    bpy.utils.register_class(cls)

def unregister_class(cls):
    """Unregister a class"""
    if cls in classes:
        bpy.utils.unregister_class(cls)

class AIShellPreferences(AddonPreferences):
    """Add-on preferences for AI Conductor"""
    bl_idname = __name__

    # AI Provider Settings
    ai_provider: EnumProperty(
        name="AI Provider",
        description="Choose your AI provider",
        items=[
            ('OPENAI', 'OpenAI GPT', 'Use OpenAI GPT models'),
            ('ANTHROPIC', 'Anthropic Claude', 'Use Anthropic Claude models'),
            ('OLLAMA', 'Ollama (Local)', 'Use local Ollama models'),
            ('CUSTOM', 'Custom Endpoint', 'Use custom API endpoint'),
        ],
        default='ANTHROPIC',
    )

    # API Configuration
    openai_api_key: StringProperty(
        name="OpenAI API Key",
        description="Your OpenAI API key",
        subtype='PASSWORD',
        default="",
    )
    
    anthropic_api_key: StringProperty(
        name="Anthropic API Key", 
        description="Your Anthropic API key",
        subtype='PASSWORD',
        default="",
    )
    
    ollama_endpoint: StringProperty(
        name="Ollama Endpoint",
        description="Ollama server endpoint",
        default="http://localhost:11434",
    )
    
    custom_endpoint: StringProperty(
        name="Custom API Endpoint",
        description="Custom API endpoint URL",
        default="",
    )

    # Model Settings
    model_name: StringProperty(
        name="Model Name",
        description="Specific model to use (e.g., gpt-4, claude-3-sonnet, llama2)",
        default="claude-3-sonnet-20240229",
    )
    
    max_tokens: bpy.props.IntProperty(
        name="Max Tokens",
        description="Maximum tokens in AI response",
        default=4000,
        min=100,
        max=8192,
    )

    # MCP Settings
    mcp_port: bpy.props.IntProperty(
        name="MCP Port",
        description="Port for MCP server communication",
        default=3000,
        min=1024,
        max=65535,
    )
    
    enable_voice_control: BoolProperty(
        name="Enable Voice Control",
        description="Enable speech-to-text input",
        default=False,
    )
    
    auto_execute_commands: BoolProperty(
        name="Auto Execute Commands",
        description="Automatically execute AI commands without preview",
        default=False,
    )
    
    debug_mode: BoolProperty(
        name="Debug Mode",
        description="Enable detailed logging and command inspection",
        default=False,
    )

    def draw(self, context):
        layout = self.layout
        
        # AI Provider Section
        box = layout.box()
        box.label(text="AI Provider Configuration", icon='NETWORK_DRIVE')
        
        col = box.column(align=True)
        col.prop(self, "ai_provider")
        col.prop(self, "model_name")
        col.prop(self, "max_tokens")
        
        # API Keys Section
        if self.ai_provider == 'OPENAI':
            col.prop(self, "openai_api_key")
        elif self.ai_provider == 'ANTHROPIC':
            col.prop(self, "anthropic_api_key")
        elif self.ai_provider == 'OLLAMA':
            col.prop(self, "ollama_endpoint")
        elif self.ai_provider == 'CUSTOM':
            col.prop(self, "custom_endpoint")
        
        # MCP Settings Section
        box = layout.box()
        box.label(text="MCP Configuration", icon='PREFERENCES')
        
        col = box.column(align=True)
        col.prop(self, "mcp_port")
        
        # Feature Settings
        box = layout.box()
        box.label(text="Features", icon='SETTINGS')
        
        col = box.column(align=True)
        col.prop(self, "enable_voice_control")
        col.prop(self, "auto_execute_commands")
        col.prop(self, "debug_mode")


def register():
    """Register all add-on classes and properties"""
    try:
        # Register preferences first
        register_class(AIShellPreferences)
        
        # Register all modules
        operators.register()
        panels.register()
        utils.register()
        mcp.register()
        ai.register()
        
        print("AI Conductor: Successfully registered all components")
        
    except Exception as e:
        print(f"AI Conductor: Registration failed - {e}")
        raise


def unregister():
    """Unregister all add-on classes and properties"""
    try:
        # Unregister in reverse order
        ai.unregister()
        mcp.unregister()
        utils.unregister()
        panels.unregister()
        operators.unregister()
        
        # Unregister all classes in reverse order
        for cls in reversed(classes):
            try:
                bpy.utils.unregister_class(cls)
            except:
                pass
        
        classes.clear()
        
        print("AI Conductor: Successfully unregistered all components")
        
    except Exception as e:
        print(f"AI Conductor: Unregistration failed - {e}")


if __name__ == "__main__":
    register()
