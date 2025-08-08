"""
UI Utils - User Interface Helper Functions
=========================================

Utilities for chat management, UI updates, and user interaction helpers.
"""

import bpy
import json
from typing import List, Dict, Any, Optional
from datetime import datetime


def update_chat_history(sender: str, message: str):
    """Add message to chat history"""
    try:
        scene = bpy.context.scene
        
        # Ensure chat history exists
        if not hasattr(scene, 'ai_conductor_chat_history'):
            return
        
        # Create new chat item
        new_item = scene.ai_conductor_chat_history.add()
        new_item.sender = sender
        new_item.message = message
        new_item.timestamp = datetime.now().strftime("%H:%M:%S")
        
        # Limit chat history size
        max_history = 100
        if len(scene.ai_conductor_chat_history) > max_history:
            # Remove oldest items
            for i in range(len(scene.ai_conductor_chat_history) - max_history):
                scene.ai_conductor_chat_history.remove(0)
        
        # Update UI
        update_ui()
        
    except Exception as e:
        print(f"AI Conductor: Failed to update chat history: {e}")


def get_chat_history() -> List[Dict[str, str]]:
    """Get chat history as list of dictionaries"""
    try:
        scene = bpy.context.scene
        
        if not hasattr(scene, 'ai_conductor_chat_history'):
            return []
        
        history = []
        for item in scene.ai_conductor_chat_history:
            history.append({
                'sender': item.sender,
                'message': item.message,
                'timestamp': item.timestamp
            })
        
        return history
        
    except Exception as e:
        print(f"AI Conductor: Failed to get chat history: {e}")
        return []


def clear_chat_history():
    """Clear all chat history"""
    try:
        scene = bpy.context.scene
        
        if hasattr(scene, 'ai_conductor_chat_history'):
            scene.ai_conductor_chat_history.clear()
        
        update_ui()
        
    except Exception as e:
        print(f"AI Conductor: Failed to clear chat history: {e}")


def update_ui():
    """Force UI update"""
    try:
        # Redraw all areas
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                area.tag_redraw()
    except:
        pass


def show_message_box(message: str, title: str = "AI Conductor", icon: str = 'INFO'):
    """Show message box to user"""
    def draw(self, context):
        self.layout.label(text=message)

    bpy.context.window_manager.popup_menu(draw, title=title, icon=icon)


def show_progress_indicator(progress: float, status: str = "Processing..."):
    """Show progress indicator in UI"""
    try:
        # This would integrate with Blender's progress system
        # For now, just print status
        print(f"AI Conductor: {status} ({progress*100:.1f}%)")
        
        # Update UI
        update_ui()
        
    except Exception as e:
        print(f"AI Conductor: Progress indicator failed: {e}")


def format_chat_message(sender: str, message: str, max_length: int = 100) -> str:
    """Format chat message for display"""
    # Truncate long messages
    if len(message) > max_length:
        message = message[:max_length-3] + "..."
    
    # Replace newlines with spaces for single-line display
    message = message.replace('\n', ' ').replace('\r', ' ')
    
    return f"{sender}: {message}"


def get_ui_scale_factor() -> float:
    """Get UI scale factor for responsive design"""
    try:
        prefs = bpy.context.preferences
        return prefs.view.ui_scale * prefs.system.dpi / 72.0
    except:
        return 1.0


def create_confirmation_dialog(title: str, message: str, confirm_text: str = "OK", 
                             cancel_text: str = "Cancel") -> bool:
    """Create confirmation dialog (placeholder for modal implementation)"""
    # This would need to be implemented as a proper modal dialog
    # For now, always return True
    show_message_box(message, title, 'QUESTION')
    return True


def draw_command_preview(layout, command: Dict[str, Any]):
    """Draw command preview in UI"""
    try:
        box = layout.box()
        box.label(text="Command Preview", icon='INFO')
        
        # Command action
        row = box.row()
        row.label(text=f"Action: {command.get('action', 'Unknown')}")
        
        # Description
        description = command.get('description', 'No description')
        if len(description) > 50:
            description = description[:47] + "..."
        row = box.row()
        row.label(text=f"Description: {description}")
        
        # Parameters
        params = command.get('parameters', {})
        if params:
            box.label(text="Parameters:")
            for key, value in list(params.items())[:3]:  # Show max 3 params
                row = box.row()
                row.label(text=f"  {key}: {str(value)[:30]}")
                
            if len(params) > 3:
                row = box.row()
                row.label(text=f"  ... and {len(params)-3} more")
        
    except Exception as e:
        print(f"AI Conductor: Command preview failed: {e}")


def draw_connection_status(layout, is_connected: bool, provider: str = ""):
    """Draw connection status indicator"""
    try:
        row = layout.row()
        
        if is_connected:
            row.label(text="Connected", icon='LINKED')
            if provider:
                row.label(text=f"to {provider}")
        else:
            row.label(text="Disconnected", icon='UNLINKED')
            row.label(text="Check settings")
        
    except Exception as e:
        print(f"AI Conductor: Connection status failed: {e}")


def draw_scene_stats(layout, context):
    """Draw scene statistics widget"""
    try:
        box = layout.box()
        box.label(text="Scene Stats", icon='OUTLINER')
        
        col = box.column(align=True)
        col.scale_y = 0.8
        
        # Object counts
        total_objects = len(context.scene.objects)
        selected_objects = len(context.selected_objects)
        col.label(text=f"Objects: {total_objects} ({selected_objects} selected)")
        
        # Active object
        active_obj = context.active_object
        if active_obj:
            col.label(text=f"Active: {active_obj.name} ({active_obj.type})")
        else:
            col.label(text="Active: None")
        
        # Mode and frame
        col.label(text=f"Mode: {context.mode}")
        col.label(text=f"Frame: {context.scene.frame_current}")
        
    except Exception as e:
        print(f"AI Conductor: Scene stats failed: {e}")


def draw_chat_bubble(layout, sender: str, message: str, timestamp: str = ""):
    """Draw individual chat message bubble"""
    try:
        # Choose icon and color based on sender
        if sender == "user":
            icon = 'USER'
            style = 'user'
        elif sender == "assistant":
            icon = 'RNA'
            style = 'ai'
        elif sender == "system":
            icon = 'CONSOLE'
            style = 'system'
        else:
            icon = 'OUTLINER_DATA_GP_LAYER'
            style = 'default'
        
        # Create message row
        row = layout.row()
        row.scale_y = 0.8
        
        # Sender icon
        row.label(text="", icon=icon)
        
        # Message content
        message_text = format_chat_message(sender, message, 60)
        row.label(text=message_text)
        
        # Timestamp if provided
        if timestamp:
            row.label(text=timestamp)
        
    except Exception as e:
        print(f"AI Conductor: Chat bubble failed: {e}")


def get_operator_search_suggestions(query: str) -> List[str]:
    """Get operator suggestions for search functionality"""
    suggestions = []
    
    try:
        # Common AI Conductor operations
        operations = [
            "aiconductor.send_message",
            "aiconductor.execute_command",
            "aiconductor.load_template",
            "aiconductor.clear_chat",
            "aiconductor.start_mcp_server",
            "aiconductor.toggle_connection"
        ]
        
        # Filter by query
        query_lower = query.lower()
        for op in operations:
            if query_lower in op.lower():
                suggestions.append(op)
        
    except Exception as e:
        print(f"AI Conductor: Search suggestions failed: {e}")
    
    return suggestions[:5]  # Return max 5 suggestions


def create_simple_layout_box(layout, title: str, icon: str = 'NONE') -> Any:
    """Create a simple layout box with title"""
    try:
        box = layout.box()
        if icon != 'NONE':
            box.label(text=title, icon=icon)
        else:
            box.label(text=title)
        return box
    except:
        return layout


def draw_help_text(layout, text: str, icon: str = 'HELP'):
    """Draw help text with icon"""
    try:
        row = layout.row()
        row.scale_y = 0.7
        row.label(text=text, icon=icon)
    except Exception as e:
        print(f"AI Conductor: Help text failed: {e}")


def validate_ui_input(input_value: str, input_type: str) -> tuple[bool, str]:
    """Validate UI input values"""
    try:
        if input_type == "message" and not input_value.strip():
            return False, "Message cannot be empty"
        
        if input_type == "port":
            try:
                port = int(input_value)
                if not (1024 <= port <= 65535):
                    return False, "Port must be between 1024 and 65535"
            except ValueError:
                return False, "Port must be a number"
        
        if input_type == "api_key" and len(input_value.strip()) < 10:
            return False, "API key appears to be too short"
        
        return True, ""
        
    except Exception as e:
        return False, f"Validation error: {e}"


def export_chat_to_json(filepath: str) -> bool:
    """Export chat history to JSON file"""
    try:
        chat_history = get_chat_history()
        
        export_data = {
            "export_timestamp": datetime.now().isoformat(),
            "blender_version": ".".join(map(str, bpy.app.version)),
            "addon_version": "1.0.0",
            "chat_history": chat_history
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        return True
        
    except Exception as e:
        print(f"AI Conductor: Export chat failed: {e}")
        return False


def import_chat_from_json(filepath: str) -> bool:
    """Import chat history from JSON file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        chat_history = data.get('chat_history', [])
        
        # Clear existing history
        clear_chat_history()
        
        # Import messages
        for msg in chat_history:
            update_chat_history(
                msg.get('sender', 'unknown'),
                msg.get('message', ''),
            )
        
        return True
        
    except Exception as e:
        print(f"AI Conductor: Import chat failed: {e}")
        return False


class UINotificationManager:
    """Manages UI notifications and status messages"""
    
    def __init__(self):
        self.notifications = []
        self.max_notifications = 10
    
    def add_notification(self, message: str, type: str = 'INFO', duration: float = 5.0):
        """Add a notification message"""
        notification = {
            'message': message,
            'type': type,
            'timestamp': datetime.now(),
            'duration': duration
        }
        
        self.notifications.append(notification)
        
        # Limit notification count
        if len(self.notifications) > self.max_notifications:
            self.notifications.pop(0)
        
        # Show immediately for important messages
        if type in ['ERROR', 'WARNING']:
            show_message_box(message, "AI Conductor", type)
    
    def get_active_notifications(self) -> List[Dict[str, Any]]:
        """Get currently active notifications"""
        current_time = datetime.now()
        active = []
        
        for notification in self.notifications:
            elapsed = (current_time - notification['timestamp']).total_seconds()
            if elapsed < notification['duration']:
                active.append(notification)
        
        return active
    
    def clear_notifications(self):
        """Clear all notifications"""
        self.notifications.clear()


# Global notification manager
notification_manager = UINotificationManager()


def show_notification(message: str, type: str = 'INFO', duration: float = 5.0):
    """Show a notification to the user"""
    notification_manager.add_notification(message, type, duration)


def get_active_notifications() -> List[Dict[str, Any]]:
    """Get currently active notifications"""
    return notification_manager.get_active_notifications()


# Module registration functions
def register():
    """Register UI utilities"""
    pass

def unregister():
    """Unregister UI utilities"""
    notification_manager.clear_notifications()
