"""
MCP Operators - Model Context Protocol Integration
=================================================

Operators for managing MCP connections and protocol handling.
"""

import bpy
from bpy.types import Operator
from bpy.props import StringProperty, IntProperty, BoolProperty
import json
import asyncio
import threading

from ..mcp.client import MCPClient
from ..mcp.server import MCPServer
from ..utils.ui_utils import update_chat_history


class AICONDUCTOR_OT_start_mcp_server(Operator):
    """Start the MCP server for AI communication"""
    bl_idname = "aiconductor.start_mcp_server"
    bl_label = "Start MCP Server"
    bl_description = "Start the Model Context Protocol server"
    bl_options = {'REGISTER'}

    port: IntProperty(
        name="Port",
        description="Port to run MCP server on",
        default=3000,
        min=1024,
        max=65535,
    )

    def execute(self, context):
        try:
            prefs = context.preferences.addons[__package__.split('.')[0]].preferences
            port = prefs.mcp_port
            
            # Start MCP server in background thread
            server = MCPServer(port=port)
            
            def start_server():
                try:
                    server.start()
                    update_chat_history("system", f"MCP Server started on port {port}")
                except Exception as e:
                    update_chat_history("system", f"MCP Server failed to start: {e}")
            
            thread = threading.Thread(target=start_server)
            thread.daemon = True
            thread.start()
            
            # Store server reference
            context.scene.ai_conductor_mcp_server = server
            
            self.report({'INFO'}, f"Starting MCP server on port {port}")
            return {'FINISHED'}
            
        except Exception as e:
            self.report({'ERROR'}, f"Failed to start MCP server: {e}")
            return {'CANCELLED'}


class AICONDUCTOR_OT_stop_mcp_server(Operator):
    """Stop the MCP server"""
    bl_idname = "aiconductor.stop_mcp_server"
    bl_label = "Stop MCP Server"
    bl_description = "Stop the Model Context Protocol server"
    bl_options = {'REGISTER'}

    def execute(self, context):
        try:
            if hasattr(context.scene, 'ai_conductor_mcp_server'):
                server = context.scene.ai_conductor_mcp_server
                if server:
                    server.stop()
                    delattr(context.scene, 'ai_conductor_mcp_server')
                    update_chat_history("system", "MCP Server stopped")
                    self.report({'INFO'}, "MCP server stopped")
                else:
                    self.report({'WARNING'}, "No MCP server running")
            else:
                self.report({'WARNING'}, "No MCP server found")
                
            return {'FINISHED'}
            
        except Exception as e:
            self.report({'ERROR'}, f"Failed to stop MCP server: {e}")
            return {'CANCELLED'}


class AICONDUCTOR_OT_connect_mcp_client(Operator):
    """Connect MCP client to external AI service"""
    bl_idname = "aiconductor.connect_mcp_client"
    bl_label = "Connect MCP Client"
    bl_description = "Connect to external AI service via MCP"
    bl_options = {'REGISTER'}

    endpoint: StringProperty(
        name="Endpoint",
        description="MCP endpoint to connect to",
        default="ws://localhost:3000",
    )

    def execute(self, context):
        try:
            client = MCPClient(self.endpoint)
            
            def connect_client():
                try:
                    if client.connect():
                        update_chat_history("system", f"Connected to MCP endpoint: {self.endpoint}")
                        context.scene.ai_conductor_mcp_client = client
                    else:
                        update_chat_history("system", f"Failed to connect to MCP endpoint: {self.endpoint}")
                except Exception as e:
                    update_chat_history("system", f"MCP connection error: {e}")
            
            thread = threading.Thread(target=connect_client)
            thread.daemon = True
            thread.start()
            
            self.report({'INFO'}, f"Connecting to MCP endpoint: {self.endpoint}")
            return {'FINISHED'}
            
        except Exception as e:
            self.report({'ERROR'}, f"MCP connection failed: {e}")
            return {'CANCELLED'}

    def invoke(self, context, event):
        wm = context.window_manager
        return wm.invoke_props_dialog(self)


class AICONDUCTOR_OT_disconnect_mcp_client(Operator):
    """Disconnect MCP client"""
    bl_idname = "aiconductor.disconnect_mcp_client"
    bl_label = "Disconnect MCP Client"
    bl_description = "Disconnect from MCP endpoint"
    bl_options = {'REGISTER'}

    def execute(self, context):
        try:
            if hasattr(context.scene, 'ai_conductor_mcp_client'):
                client = context.scene.ai_conductor_mcp_client
                if client:
                    client.disconnect()
                    delattr(context.scene, 'ai_conductor_mcp_client')
                    update_chat_history("system", "MCP Client disconnected")
                    self.report({'INFO'}, "MCP client disconnected")
                else:
                    self.report({'WARNING'}, "No MCP client connected")
            else:
                self.report({'WARNING'}, "No MCP client found")
                
            return {'FINISHED'}
            
        except Exception as e:
            self.report({'ERROR'}, f"Failed to disconnect MCP client: {e}")
            return {'CANCELLED'}


class AICONDUCTOR_OT_send_mcp_message(Operator):
    """Send a message via MCP protocol"""
    bl_idname = "aiconductor.send_mcp_message"
    bl_label = "Send MCP Message"
    bl_description = "Send a message using MCP protocol"
    bl_options = {'REGISTER'}

    message: StringProperty(
        name="Message",
        description="Message to send via MCP",
        default="",
    )
    
    message_type: bpy.props.EnumProperty(
        name="Message Type",
        items=[
            ('COMMAND', 'Command', 'AI command message'),
            ('QUERY', 'Query', 'Scene query message'),
            ('STATUS', 'Status', 'Status update message'),
        ],
        default='COMMAND',
    )

    def execute(self, context):
        try:
            if not hasattr(context.scene, 'ai_conductor_mcp_client'):
                self.report({'ERROR'}, "No MCP client connected")
                return {'CANCELLED'}
            
            client = context.scene.ai_conductor_mcp_client
            if not client or not client.is_connected():
                self.report({'ERROR'}, "MCP client not connected")
                return {'CANCELLED'}
            
            # Prepare message
            mcp_message = {
                "type": self.message_type.lower(),
                "content": self.message,
                "timestamp": bpy.context.scene.frame_current,
                "scene_context": self._get_scene_context(context)
            }
            
            # Send message
            def send_message():
                try:
                    response = client.send_message(json.dumps(mcp_message))
                    if response:
                        update_chat_history("mcp", f"Sent: {self.message}")
                        update_chat_history("mcp_response", response)
                    else:
                        update_chat_history("system", "No MCP response received")
                except Exception as e:
                    update_chat_history("system", f"MCP send error: {e}")
            
            thread = threading.Thread(target=send_message)
            thread.daemon = True
            thread.start()
            
            self.report({'INFO'}, "MCP message sent")
            return {'FINISHED'}
            
        except Exception as e:
            self.report({'ERROR'}, f"MCP message failed: {e}")
            return {'CANCELLED'}

    def _get_scene_context(self, context):
        """Get basic scene context for MCP message"""
        return {
            "objects_count": len(context.scene.objects),
            "selected_objects": [obj.name for obj in context.selected_objects],
            "active_object": context.active_object.name if context.active_object else None,
            "mode": context.mode,
            "frame": context.scene.frame_current,
        }

    def invoke(self, context, event):
        wm = context.window_manager
        return wm.invoke_props_dialog(self, width=400)

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "message", text="Message")
        layout.prop(self, "message_type")


class AICONDUCTOR_OT_mcp_status(Operator):
    """Check MCP connection status"""
    bl_idname = "aiconductor.mcp_status"
    bl_label = "MCP Status"
    bl_description = "Check MCP server and client status"
    bl_options = {'REGISTER'}

    def execute(self, context):
        try:
            status_info = []
            
            # Check server status
            if hasattr(context.scene, 'ai_conductor_mcp_server'):
                server = context.scene.ai_conductor_mcp_server
                if server and server.is_running():
                    status_info.append(f"✓ MCP Server running on port {server.port}")
                else:
                    status_info.append("✗ MCP Server not running")
            else:
                status_info.append("✗ No MCP Server found")
            
            # Check client status
            if hasattr(context.scene, 'ai_conductor_mcp_client'):
                client = context.scene.ai_conductor_mcp_client
                if client and client.is_connected():
                    status_info.append(f"✓ MCP Client connected to {client.endpoint}")
                else:
                    status_info.append("✗ MCP Client not connected")
            else:
                status_info.append("✗ No MCP Client found")
            
            # Report status
            status_message = "\n".join(status_info)
            update_chat_history("system", f"MCP Status:\n{status_message}")
            self.report({'INFO'}, "MCP status updated in chat")
            
            return {'FINISHED'}
            
        except Exception as e:
            self.report({'ERROR'}, f"MCP status check failed: {e}")
            return {'CANCELLED'}


# Register classes
classes = [
    AICONDUCTOR_OT_start_mcp_server,
    AICONDUCTOR_OT_stop_mcp_server,
    AICONDUCTOR_OT_connect_mcp_client,
    AICONDUCTOR_OT_disconnect_mcp_client,
    AICONDUCTOR_OT_send_mcp_message,
    AICONDUCTOR_OT_mcp_status,
]

def register():
    for cls in classes:
        bpy.utils.register_class(cls)

def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
