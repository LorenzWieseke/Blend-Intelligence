"""
UI Operators - User Interface Interaction Operators
==================================================

Operators for UI interactions, chat management, and user input handling.
"""

import bpy
from bpy.types import Operator
from bpy.props import StringProperty, BoolProperty
import json
import asyncio
import threading

from ..ai.providers import get_ai_provider
from ..mcp.client import MCPClient
from ..utils.ui_utils import update_chat_history, get_chat_history


class AICONDUCTOR_OT_send_message(Operator):
    """Send a message to the AI and process the response"""
    bl_idname = "aiconductor.send_message"
    bl_label = "Send Message to AI"
    bl_description = "Send a natural language command to the AI"
    bl_options = {'REGISTER'}

    message: StringProperty(
        name="Message",
        description="Message to send to AI",
        default="",
    )
    
    use_voice: BoolProperty(
        name="Use Voice Input",
        description="Use speech-to-text for input",
        default=False,
    )

    def execute(self, context):
        if not self.message.strip():
            self.report({'ERROR'}, "Please enter a message")
            return {'CANCELLED'}
        
        # Add user message to chat history
        update_chat_history("user", self.message)
        
        # Process message in background thread
        thread = threading.Thread(target=self._process_message_async, args=(context,))
        thread.daemon = True
        thread.start()
        
        self.report({'INFO'}, "Message sent to AI...")
        return {'FINISHED'}

    def _process_message_async(self, context):
        """Process AI message in background thread"""
        try:
            prefs = context.preferences.addons[__package__.split('.')[0]].preferences
            
            # Get AI provider
            ai_provider = get_ai_provider(prefs)
            if not ai_provider:
                update_chat_history("system", "Error: No AI provider configured")
                return
            
            # Get current scene context
            from ..ai.context import SceneContext
            scene_context = SceneContext(context)
            context_info = scene_context.get_full_context()
            
            # Prepare prompt with context
            system_prompt = """You are an expert Blender assistant that controls Blender through structured commands.
            
Current Scene Context:
""" + json.dumps(context_info, indent=2) + """

You can perform the following types of operations:
- create_object: Create new objects (mesh, light, camera, etc.)
- modify_object: Modify existing objects (transform, properties, etc.)
- create_material: Create and assign materials
- setup_lighting: Configure lighting and HDRI
- create_animation: Set up animations and keyframes
- batch_operations: Multiple related operations
- scene_template: Apply pre-built scene templates

Always respond with valid JSON commands in this format:
{
    "action": "action_name",
    "description": "human readable description",
    "parameters": {
        "param1": "value1",
        "param2": "value2"
    }
}

For multiple operations, return an array of command objects.
"""
            
            # Send to AI
            response = ai_provider.generate_response(
                message=self.message,
                system_prompt=system_prompt,
                max_tokens=prefs.max_tokens
            )
            
            if not response:
                update_chat_history("system", "Error: No response from AI")
                return
            
            # Add AI response to chat
            update_chat_history("assistant", response)
            
            # Try to extract and execute commands
            self._extract_and_execute_commands(context, response)
            
        except Exception as e:
            error_msg = f"AI processing error: {str(e)}"
            update_chat_history("system", error_msg)
            print(f"AI Conductor: {error_msg}")

    def _extract_and_execute_commands(self, context, ai_response):
        """Extract commands from AI response and execute them"""
        try:
            # Try to find JSON in the response
            import re
            json_pattern = r'\{.*?\}|\[.*?\]'
            json_matches = re.findall(json_pattern, ai_response, re.DOTALL)
            
            for json_str in json_matches:
                try:
                    command = json.loads(json_str)
                    
                    # Execute command
                    if isinstance(command, list):
                        # Batch execution
                        bpy.ops.aiconductor.batch_execute(
                            commands_data=json_str,
                            stop_on_error=True
                        )
                    else:
                        # Single command
                        bpy.ops.aiconductor.execute_command(
                            command_data=json_str,
                            preview_mode=not bpy.context.preferences.addons[__package__.split('.')[0]].preferences.auto_execute_commands
                        )
                    break  # Execute first valid command found
                    
                except json.JSONDecodeError:
                    continue
                    
        except Exception as e:
            error_msg = f"Command extraction error: {str(e)}"
            update_chat_history("system", error_msg)

    def invoke(self, context, event):
        wm = context.window_manager
        return wm.invoke_props_dialog(self, width=400)

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "message", text="")
        
        prefs = context.preferences.addons[__package__.split('.')[0]].preferences
        if prefs.enable_voice_control:
            layout.prop(self, "use_voice")


class AICONDUCTOR_OT_clear_chat(Operator):
    """Clear the chat history"""
    bl_idname = "aiconductor.clear_chat"
    bl_label = "Clear Chat"
    bl_description = "Clear the chat history"
    bl_options = {'REGISTER'}

    def execute(self, context):
        # Clear chat history
        if hasattr(bpy.types.Scene, "ai_conductor_chat_history"):
            context.scene.ai_conductor_chat_history.clear()
        
        update_chat_history("system", "Chat history cleared")
        self.report({'INFO'}, "Chat history cleared")
        return {'FINISHED'}


class AICONDUCTOR_OT_save_chat(Operator):
    """Save chat history to file"""
    bl_idname = "aiconductor.save_chat"
    bl_label = "Save Chat"
    bl_description = "Save chat history to a file"
    bl_options = {'REGISTER'}
    
    filepath: StringProperty(
        name="File Path",
        description="Path to save chat history",
        subtype='FILE_PATH',
    )

    def execute(self, context):
        try:
            chat_history = get_chat_history()
            
            with open(self.filepath, 'w', encoding='utf-8') as f:
                json.dump(chat_history, f, indent=2, ensure_ascii=False)
            
            self.report({'INFO'}, f"Chat history saved to {self.filepath}")
            return {'FINISHED'}
            
        except Exception as e:
            self.report({'ERROR'}, f"Failed to save chat: {e}")
            return {'CANCELLED'}

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}


class AICONDUCTOR_OT_load_template(Operator):
    """Load a scene template"""
    bl_idname = "aiconductor.load_template"
    bl_label = "Load Template"
    bl_description = "Load a pre-built scene template"
    bl_options = {'REGISTER', 'UNDO'}

    template_name: bpy.props.EnumProperty(
        name="Template",
        description="Scene template to load",
        items=[
            ('EMPTY_ROOM', 'Empty Room', 'Basic room with walls and floor'),
            ('STUDIO_LIGHTING', 'Studio Lighting', 'Photography studio setup'),
            ('OUTDOOR_SCENE', 'Outdoor Scene', 'Basic outdoor environment'),
            ('PRODUCT_SHOWCASE', 'Product Showcase', 'Product photography setup'),
            ('ARCHITECTURAL', 'Architectural', 'Architectural visualization setup'),
        ],
    )

    def execute(self, context):
        try:
            from ..templates.scene_templates import load_template
            
            result = load_template(self.template_name, context)
            if result:
                self.report({'INFO'}, f"Template '{self.template_name}' loaded successfully")
                return {'FINISHED'}
            else:
                self.report({'ERROR'}, f"Failed to load template '{self.template_name}'")
                return {'CANCELLED'}
                
        except Exception as e:
            self.report({'ERROR'}, f"Template loading error: {e}")
            return {'CANCELLED'}

    def invoke(self, context, event):
        wm = context.window_manager
        return wm.invoke_props_dialog(self)


class AICONDUCTOR_OT_voice_input(Operator):
    """Capture voice input and convert to text"""
    bl_idname = "aiconductor.voice_input"
    bl_label = "Voice Input"
    bl_description = "Use speech-to-text for AI commands"
    bl_options = {'REGISTER'}

    def execute(self, context):
        prefs = context.preferences.addons[__package__.split('.')[0]].preferences
        
        if not prefs.enable_voice_control:
            self.report({'ERROR'}, "Voice control is disabled in preferences")
            return {'CANCELLED'}
        
        try:
            # This would integrate with speech recognition library
            # For now, show a placeholder message
            self.report({'INFO'}, "Voice input feature coming soon...")
            return {'FINISHED'}
            
        except Exception as e:
            self.report({'ERROR'}, f"Voice input error: {e}")
            return {'CANCELLED'}


class AICONDUCTOR_OT_toggle_connection(Operator):
    """Toggle AI connection status"""
    bl_idname = "aiconductor.toggle_connection"
    bl_label = "Toggle Connection"
    bl_description = "Connect/disconnect from AI service"
    bl_options = {'REGISTER'}

    def execute(self, context):
        try:
            prefs = context.preferences.addons[__package__.split('.')[0]].preferences
            ai_provider = get_ai_provider(prefs)
            
            if ai_provider:
                # Test connection
                test_response = ai_provider.test_connection()
                if test_response:
                    self.report({'INFO'}, "AI connection active")
                else:
                    self.report({'WARNING'}, "AI connection failed")
            else:
                self.report({'ERROR'}, "No AI provider configured")
            
            return {'FINISHED'}
            
        except Exception as e:
            self.report({'ERROR'}, f"Connection test error: {e}")
            return {'CANCELLED'}


# Register classes
classes = [
    AICONDUCTOR_OT_send_message,
    AICONDUCTOR_OT_clear_chat,
    AICONDUCTOR_OT_save_chat,
    AICONDUCTOR_OT_load_template,
    AICONDUCTOR_OT_voice_input,
    AICONDUCTOR_OT_toggle_connection,
]

def register():
    for cls in classes:
        bpy.utils.register_class(cls)

def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
