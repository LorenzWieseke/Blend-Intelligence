"""
Main Panel - AI Conductor User Interface
=======================================

Professional UI panel with chat interface, command preview, and controls.
"""

import bpy
from bpy.types import Panel
from bpy.props import StringProperty, CollectionProperty, IntProperty

from ..utils.ui_utils import get_chat_history


class ChatHistoryItem(bpy.types.PropertyGroup):
    """Property group for chat history items"""
    sender: StringProperty(name="Sender", default="")
    message: StringProperty(name="Message", default="")
    timestamp: StringProperty(name="Timestamp", default="")


class AICONDUCTOR_PT_main_panel(Panel):
    """Main AI Conductor panel in 3D Viewport sidebar"""
    bl_label = "AI Conductor"
    bl_idname = "AICONDUCTOR_PT_main"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'AI Conductor'
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        layout = self.layout
        
        # Connection status indicator
        prefs = context.preferences.addons[__package__.split('.')[0]].preferences
        if hasattr(context.scene, 'ai_conductor_mcp_client'):
            client = getattr(context.scene, 'ai_conductor_mcp_client', None)
            if client and hasattr(client, 'is_connected') and client.is_connected():
                layout.label(text="", icon='LINKED')
            else:
                layout.label(text="", icon='UNLINKED')
        else:
            layout.label(text="", icon='UNLINKED')

    def draw(self, context):
        layout = self.layout
        prefs = context.preferences.addons[__package__.split('.')[0]].preferences
        
        # Quick Actions Section
        self._draw_quick_actions(layout, context, prefs)
        
        # Chat Interface Section
        self._draw_chat_interface(layout, context)
        
        # Connection Status Section
        self._draw_connection_status(layout, context, prefs)

    def _draw_quick_actions(self, layout, context, prefs):
        """Draw quick action buttons"""
        box = layout.box()
        box.label(text="Quick Actions", icon='PLAY')
        
        col = box.column(align=True)
        
        # Send message button
        row = col.row(align=True)
        row.operator("aiconductor.send_message", text="Send Message", icon='OUTLINER_DATA_GP_LAYER')
        if prefs.enable_voice_control:
            row.operator("aiconductor.voice_input", text="", icon='REC')
        
        # Template loading
        col.operator("aiconductor.load_template", text="Load Template", icon='FILE_FOLDER')
        
        # Emergency controls
        row = col.row(align=True)
        row.operator("aiconductor.undo_ai_command", text="Undo", icon='LOOP_BACK')
        row.operator("aiconductor.emergency_stop", text="Stop", icon='CANCEL')

    def _draw_chat_interface(self, layout, context):
        """Draw the chat interface"""
        box = layout.box()
        row = box.row()
        row.label(text="AI Chat", icon='CONSOLE')
        row.operator("aiconductor.clear_chat", text="", icon='TRASH')
        row.operator("aiconductor.save_chat", text="", icon='FILE_TEXT')
        
        # Chat history display
        chat_box = box.box()
        chat_box.scale_y = 0.8
        
        # Get chat history
        chat_history = get_chat_history()
        
        if not chat_history:
            chat_box.label(text="No messages yet...", icon='INFO')
        else:
            # Display recent messages (last 10)
            recent_messages = chat_history[-10:] if len(chat_history) > 10 else chat_history
            
            for msg in recent_messages:
                msg_row = chat_box.row()
                msg_row.scale_y = 0.7
                
                # Icon based on sender
                icon = self._get_message_icon(msg.get('sender', 'unknown'))
                sender = msg.get('sender', 'Unknown')
                message = msg.get('message', '')
                
                # Truncate long messages
                if len(message) > 80:
                    message = message[:77] + "..."
                
                msg_row.label(text=f"{sender}: {message}", icon=icon)
        
        # Scroll indicator if there are more messages
        if len(chat_history) > 10:
            box.label(text=f"... and {len(chat_history) - 10} more messages", icon='TRIA_UP')

    def _draw_connection_status(self, layout, context, prefs):
        """Draw connection status and MCP controls"""
        box = layout.box()
        box.label(text="Connection", icon='NETWORK_DRIVE')
        
        col = box.column(align=True)
        
        # AI Provider info
        provider_row = col.row()
        provider_row.label(text=f"Provider: {prefs.ai_provider}")
        
        model_row = col.row()
        model_row.label(text=f"Model: {prefs.model_name}")
        
        # Connection controls
        row = col.row(align=True)
        row.operator("aiconductor.toggle_connection", text="Test Connection", icon='PLUGIN')
        row.operator("aiconductor.mcp_status", text="", icon='INFO')
        
        # MCP Server controls
        mcp_row = col.row(align=True)
        mcp_row.operator("aiconductor.start_mcp_server", text="Start Server", icon='PLAY')
        mcp_row.operator("aiconductor.stop_mcp_server", text="Stop", icon='PAUSE')
        
        # MCP Client controls  
        client_row = col.row(align=True)
        client_row.operator("aiconductor.connect_mcp_client", text="Connect Client", icon='LINKED')
        client_row.operator("aiconductor.disconnect_mcp_client", text="Disconnect", icon='UNLINKED')

    def _get_message_icon(self, sender):
        """Get appropriate icon for message sender"""
        icon_map = {
            'user': 'USER',
            'assistant': 'RNA',
            'system': 'CONSOLE',
            'mcp': 'NETWORK_DRIVE',
            'mcp_response': 'IMPORT',
        }
        return icon_map.get(sender, 'OUTLINER_DATA_GP_LAYER')


class AICONDUCTOR_PT_settings_panel(Panel):
    """Settings panel for AI Conductor"""
    bl_label = "Settings"
    bl_idname = "AICONDUCTOR_PT_settings"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'AI Conductor'
    bl_parent_id = "AICONDUCTOR_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        prefs = context.preferences.addons[__package__.split('.')[0]].preferences
        
        # Quick settings access
        layout.label(text="Quick Settings", icon='PREFERENCES')
        
        col = layout.column(align=True)
        col.prop(prefs, "auto_execute_commands")
        col.prop(prefs, "debug_mode")
        col.prop(prefs, "enable_voice_control")
        
        layout.separator()
        
        # Link to full preferences
        layout.operator("preferences.addon_show", text="Open Full Preferences", icon='SETTINGS').module = __package__.split('.')[0]


class AICONDUCTOR_PT_scene_context_panel(Panel):
    """Scene context information panel"""
    bl_label = "Scene Context"
    bl_idname = "AICONDUCTOR_PT_scene_context"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'AI Conductor'
    bl_parent_id = "AICONDUCTOR_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        
        # Scene statistics
        box = layout.box()
        box.label(text="Scene Statistics", icon='OUTLINER')
        
        col = box.column(align=True)
        col.label(text=f"Objects: {len(context.scene.objects)}")
        col.label(text=f"Selected: {len(context.selected_objects)}")
        col.label(text=f"Active: {context.active_object.name if context.active_object else 'None'}")
        col.label(text=f"Mode: {context.mode}")
        col.label(text=f"Frame: {context.scene.frame_current}")
        
        # Selection info
        if context.selected_objects:
            sel_box = layout.box()
            sel_box.label(text="Selected Objects", icon='RESTRICT_SELECT_OFF')
            
            for obj in context.selected_objects[:5]:  # Show max 5 objects
                row = sel_box.row()
                row.label(text=obj.name, icon='OBJECT_DATA')
                row.label(text=obj.type)
            
            if len(context.selected_objects) > 5:
                sel_box.label(text=f"... and {len(context.selected_objects) - 5} more")


class AICONDUCTOR_PT_templates_panel(Panel):
    """Scene templates panel"""
    bl_label = "Templates"
    bl_idname = "AICONDUCTOR_PT_templates"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'AI Conductor'
    bl_parent_id = "AICONDUCTOR_PT_main"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        
        # Template categories
        box = layout.box()
        box.label(text="Scene Templates", icon='FILE_FOLDER')
        
        col = box.column(align=True)
        
        # Basic templates
        template_items = [
            ('EMPTY_ROOM', 'Empty Room', 'HOME'),
            ('STUDIO_LIGHTING', 'Studio Lighting', 'LIGHT'),
            ('OUTDOOR_SCENE', 'Outdoor Scene', 'WORLD'),
            ('PRODUCT_SHOWCASE', 'Product Showcase', 'PACKAGE'),
            ('ARCHITECTURAL', 'Architectural', 'MESH_CUBE'),
        ]
        
        for template_id, template_name, icon in template_items:
            op = col.operator("aiconductor.load_template", text=template_name, icon=icon)
            op.template_name = template_id


# Properties to register
def register_properties():
    """Register scene properties"""
    bpy.types.Scene.ai_conductor_chat_history = CollectionProperty(type=ChatHistoryItem)
    bpy.types.Scene.ai_conductor_chat_index = IntProperty(default=0)


def unregister_properties():
    """Unregister scene properties"""
    if hasattr(bpy.types.Scene, 'ai_conductor_chat_history'):
        del bpy.types.Scene.ai_conductor_chat_history
    if hasattr(bpy.types.Scene, 'ai_conductor_chat_index'):
        del bpy.types.Scene.ai_conductor_chat_index


# Register classes
classes = [
    ChatHistoryItem,
    AICONDUCTOR_PT_main_panel,
    AICONDUCTOR_PT_settings_panel,
    AICONDUCTOR_PT_scene_context_panel,
    AICONDUCTOR_PT_templates_panel,
]

def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    register_properties()

def unregister():
    unregister_properties()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
